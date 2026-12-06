"""Unified single-process 24/7 Free VPS runner sharing 1 SSL-AASIST model across FastAPI & Telegram Bot."""

from __future__ import annotations

import argparse
import asyncio
import gc
import logging
import os
from pathlib import Path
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
    _default_model_loader,
    create_app,
)

LOGGER = logging.getLogger("vietruevoice.vps")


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
    latency_log_path: Path | str = Path("benchmarks/latency_log.json"),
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
    target_device = device or os.environ.get("VTV_DEVICE", DEFAULT_DEVICE)

    loader = model_loader or _default_model_loader
    shared_model = loader(ckpt_path, target_device)
    gc.collect()

    api_app = create_app(
        checkpoint_path=ckpt_path,
        device=target_device,
        threshold=threshold,
        latency_log_path=latency_log_path,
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
            latency_log_path=latency_log_path,
        )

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
