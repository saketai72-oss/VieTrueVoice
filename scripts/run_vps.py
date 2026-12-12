"""Unified single-process 24/7 Free VPS runner sharing 1 SSL-AASIST model across FastAPI & Telegram Bot."""

from __future__ import annotations

import argparse
import asyncio
import gc
import hashlib
import logging
import os
from pathlib import Path
import shutil
import sys
from typing import Any, Callable

# Tune glibc arena fragmentation before importing heavy numeric libraries
os.environ.setdefault("VTV_ENABLE_LIVE_CLONE", "false")
os.environ.setdefault("MALLOC_ARENA_MAX", "2")
os.environ.setdefault("TOKENIZERS_PARALLELISM", "false")

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

try:
    from dotenv import load_dotenv

    load_dotenv(ROOT / ".env")
except Exception:
    pass

import torch

from src.app.bot import build_bot_app
from src.app.server import (
    DEFAULT_CHECKPOINT,
    DEFAULT_DEVICE,
    STATIC_DIR,
    _SAMPLE_CATALOG,
    _default_model_loader,
    create_app,
)

LOGGER = logging.getLogger("vietruevoice.vps")
DEFAULT_CHECKPOINT_SHA256 = "30a383256458740ee8220d5cc242e2d91b98ae0d69d0f7f858ec49ee511b29dc"


def _sha256_file(path: Path) -> str:
    """Compute SHA-256 digest of a file using 1 MiB streaming chunks."""
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def ensure_checkpoint_file(
    checkpoint_path: Path | str,
    *,
    hf_repo_id: str | None = None,
    hf_filename: str | None = None,
    hf_token: str | None = None,
    expected_sha256: str | None = None,
    downloader: Callable[..., str] | None = None,
) -> Path:
    """Ensure model checkpoint exists locally (fetching from private HF Hub if configured) and verify SHA-256."""
    ckpt_path = Path(checkpoint_path)
    downloaded_now = False

    if not ckpt_path.is_file():
        repo_id = (hf_repo_id if hf_repo_id is not None else os.environ.get("VTV_HF_REPO_ID", "")).strip()
        if repo_id:
            filename = (
                hf_filename if hf_filename is not None else os.environ.get("VTV_HF_FILENAME", "best_model.pt")
            ).strip() or "best_model.pt"
            token = (
                hf_token
                if hf_token is not None
                else (os.environ.get("HF_TOKEN") or os.environ.get("VTV_HF_TOKEN") or "")
            ).strip() or None
            ckpt_path.parent.mkdir(parents=True, exist_ok=True)
            dl_fn = downloader
            if dl_fn is None:
                from huggingface_hub import hf_hub_download

                dl_fn = hf_hub_download
            downloaded = Path(
                dl_fn(
                    repo_id=repo_id,
                    filename=filename,
                    token=token,
                    local_dir=str(ckpt_path.parent),
                )
            )
            if downloaded.is_file():
                ckpt_path = downloaded
                downloaded_now = True

    sha_target = (expected_sha256 if expected_sha256 is not None else os.environ.get("VTV_CHECKPOINT_SHA256", "")).strip().lower()
    if sha_target and ckpt_path.is_file():
        actual_sha = _sha256_file(ckpt_path)
        if actual_sha != sha_target:
            if downloaded_now:
                try:
                    ckpt_path.unlink(missing_ok=True)
                except Exception:
                    pass
            raise ValueError(f"Checkpoint SHA-256 mismatch: expected {sha_target}, got {actual_sha}")

    return ckpt_path


def ensure_demo_samples(
    samples_dir: Path | None = None,
    *,
    hf_repo_id: str | None = None,
    hf_token: str | None = None,
    downloader: Callable[..., str] | None = None,
) -> int:
    """Fetch missing demo WAV clips from the private HF Model Hub without polluting STATIC_DIR with .cache."""
    repo_id = (hf_repo_id if hf_repo_id is not None else os.environ.get("VTV_HF_REPO_ID", "")).strip()
    if not repo_id:
        return 0

    target_dir = Path(samples_dir) if samples_dir is not None else (STATIC_DIR / "samples")
    token = (
        hf_token
        if hf_token is not None
        else (os.environ.get("HF_TOKEN") or os.environ.get("VTV_HF_TOKEN") or "")
    ).strip() or None
    target_dir.mkdir(parents=True, exist_ok=True)

    dl_fn = downloader
    if dl_fn is None:
        from huggingface_hub import hf_hub_download

        dl_fn = hf_hub_download

    downloaded_count = 0
    for item in _SAMPLE_CATALOG:
        fname = item["filename"]
        dest = target_dir / fname
        if dest.is_file():
            continue
        try:
            cached = dl_fn(repo_id=repo_id, filename=f"samples/{fname}", token=token)
            shutil.copy2(cached, dest)
            downloaded_count += 1
        except Exception as exc:
            LOGGER.warning("Skipping demo sample %s (%s)", fname, exc)
    return downloaded_count


def _configure_torch_threads() -> None:
    raw = os.environ.get("TORCH_NUM_THREADS", "").strip()
    if raw:
        try:
            threads = max(1, int(raw))
            torch.set_num_threads(threads)
        except Exception:
            pass


def build_vps_services(
    checkpoint_path: Path | str | None = None,
    device: str | None = None,
    threshold: float = 0.0,
    telegram_token: str | None = None,
    latency_log_path: Path | str | None = None,
    model_loader: Callable[[Path | str, str], Any] | None = None,
    enable_live_clone: bool | None = None,
) -> dict[str, Any]:
    """Load the SSL-AASIST checkpoint once and wire both FastAPI and Telegram Bot to the same model."""
    _configure_torch_threads()
    ckpt_path = (
        Path(checkpoint_path)
        if checkpoint_path is not None
        else Path(os.environ.get("VTV_CHECKPOINT", str(DEFAULT_CHECKPOINT)))
    )
    resolved_log_path = (
        Path(latency_log_path)
        if latency_log_path is not None
        else Path(os.environ.get("VTV_LATENCY_LOG", "benchmarks/latency_log.json"))
    )
    target_device = device or os.environ.get("VTV_DEVICE", DEFAULT_DEVICE)

    ckpt_path = ensure_checkpoint_file(ckpt_path)
    ensure_demo_samples()

    loader = model_loader or _default_model_loader
    shared_model = loader(ckpt_path, target_device)
    gc.collect()

    api_app = create_app(
        checkpoint_path=ckpt_path,
        device=target_device,
        threshold=threshold,
        latency_log_path=resolved_log_path,
        model_loader=lambda _ckpt, _dev: shared_model,
        enable_live_clone=enable_live_clone,
    )

    token = (
        telegram_token
        if telegram_token is not None
        else os.environ.get("TELEGRAM_BOT_TOKEN", "")
    ).strip()

    bot_app = None
    if token and shared_model is not None:
        bot_app = build_bot_app(
            token=token,
            model=shared_model,
            device=target_device,
            threshold=threshold,
            latency_log_path=resolved_log_path,
        )

    api_app.state.telegram_bot_enabled = bool(bot_app is not None)

    return {
        "model": shared_model,
        "api_app": api_app,
        "bot_app": bot_app,
    }


async def run_unified_vps(
    checkpoint_path: Path | str | None = None,
    device: str | None = None,
    host: str = "0.0.0.0",
    port: int = 8000,
    threshold: float = 0.0,
    telegram_token: str | None = None,
) -> None:
    """Serve FastAPI WebGL UI + REST endpoints alongside Telegram Bot in one event loop."""
    import uvicorn

    runtime = build_vps_services(
        checkpoint_path=checkpoint_path,
        device=device,
        threshold=threshold,
        telegram_token=telegram_token,
    )
    api_app = runtime["api_app"]
    bot_app = runtime["bot_app"]

    config = uvicorn.Config(
        api_app,
        host=host,
        port=port,
        workers=1,
        log_level=os.environ.get("LOG_LEVEL", "info"),
    )
    server = uvicorn.Server(config)

    if bot_app is None:
        LOGGER.info("Telegram Bot disabled (missing TELEGRAM_BOT_TOKEN); running FastAPI only.")
        await server.serve()
        return

    try:
        async with bot_app:
            await bot_app.start()
            if bot_app.updater is not None:
                await bot_app.updater.start_polling(drop_pending_updates=True)
            LOGGER.info("Telegram Bot polling started cleanly alongside FastAPI on %s:%s", host, port)
            try:
                await server.serve()
            finally:
                if bot_app.updater is not None and bot_app.updater.running:
                    await bot_app.updater.stop()
                await bot_app.stop()
    except Exception as exc:
        LOGGER.warning("Telegram Bot failed (%s); keeping FastAPI service online.", exc)
        await server.serve()


def main() -> None:
    logging.basicConfig(
        level=os.environ.get("LOG_LEVEL", "INFO").upper(),
        format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    )
    parser = argparse.ArgumentParser(description="Run unified VieTrueVoice 24/7 VPS runtime")
    parser.add_argument("--host", default=os.environ.get("HOST", "0.0.0.0"))
    parser.add_argument("--port", type=int, default=int(os.environ.get("PORT", "8000")))
    parser.add_argument("--checkpoint", default=os.environ.get("VTV_CHECKPOINT", str(DEFAULT_CHECKPOINT)))
    parser.add_argument("--device", default=os.environ.get("VTV_DEVICE", DEFAULT_DEVICE))
    parser.add_argument("--threshold", type=float, default=float(os.environ.get("VTV_THRESHOLD", "0.0")))
    args = parser.parse_args()

    asyncio.run(
        run_unified_vps(
            checkpoint_path=args.checkpoint,
            device=args.device,
            host=args.host,
            port=args.port,
            threshold=args.threshold,
        )
    )


if __name__ == "__main__":
    main()
