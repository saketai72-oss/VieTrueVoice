"""Modal Serverless deployment for VieTrueVoice v1.0.0 B_ce (FastAPI + Telegram Webhook)."""

from __future__ import annotations

import os
from pathlib import Path
import shutil
import sys

import modal

ROOT = Path(__file__).resolve().parent.parent
APP_NAME = "vietruevoice-api"
MODEL_REPO_DEFAULT = "taihugging/vietruevoice-v1.0.0"
CHECKPOINT_SHA256 = "1768bc6b73e7da03ad5af8cc45ee87ee1d29ccb1d29a742b8c4e74d7f439df1e"
DEV_LOCKED_THRESHOLD = -11.535655  # B_ce operating point locked on dev_v095 (EER 5.32%)

app = modal.App(APP_NAME)
volume = modal.Volume.from_name("vietruevoice-model-cache", create_if_missing=True)
secret = modal.Secret.from_name("vietruevoice-secrets")

image = (
    modal.Image.debian_slim(python_version="3.12")
    .apt_install("ffmpeg", "libsndfile1", "ca-certificates")
    .pip_install_from_requirements(str(ROOT / "requirements-deploy.txt"))
    .env({"PYTHONPATH": "/app", "PYTHONUNBUFFERED": "1"})
    .add_local_dir(
        str(ROOT / "src"),
        remote_path="/app/src",
        copy=True,
        ignore=[
            "**/__pycache__",
            "**/*.pyc",
            "**/*.pyo",
            "**/*.wav",
            "**/*.mp3",
            "**/*.m4a",
            "**/*.ogg",
            "**/*.opus",
            "**/*.pt",
            "**/*.pth",
            "**/*.ckpt",
            "**/.DS_Store",
        ],
    )
    .add_local_file(
        str(ROOT / "scripts" / "run_vps.py"),
        remote_path="/app/scripts/run_vps.py",
        copy=True,
    )
)


@app.function(
    image=image,
    cpu=2.0,
    memory=3072,
    volumes={"/vol": volume},
    secrets=[secret],
    scaledown_window=120,
    min_containers=0,
    max_containers=2,
)
@modal.concurrent(max_inputs=8)
@modal.asgi_app()
def fastapi_app():
    """Serve FastAPI anti-spoofing API + Telegram Webhook sharing 1 SSL-AASIST instance."""
    if "/app" not in sys.path:
        sys.path.insert(0, "/app")

    os.environ["VTV_ENABLE_LIVE_CLONE"] = "false"
    os.environ["VTV_TELEGRAM_WEBHOOK"] = "true"
    os.environ["VTV_HF_REPO_ID"] = MODEL_REPO_DEFAULT
    os.environ["VTV_CHECKPOINT_SHA256"] = CHECKPOINT_SHA256
    os.environ.setdefault("HF_HOME", "/vol/hf_cache")
    os.environ.setdefault("MALLOC_ARENA_MAX", "2")
    os.environ.setdefault("TORCH_NUM_THREADS", "2")

    from scripts.run_vps import _sha256_file, ensure_checkpoint_file, ensure_demo_samples
    from src.app.server import STATIC_DIR, create_app

    volume.reload()

    vol_model_path = Path("/vol/model/best_model.pt")
    if vol_model_path.is_file() and _sha256_file(vol_model_path) != CHECKPOINT_SHA256:
        vol_model_path.unlink(missing_ok=True)
    ckpt_existed = vol_model_path.is_file()
    resolved_ckpt = ensure_checkpoint_file(vol_model_path)

    vol_samples_dir = Path("/vol/samples")
    samples_downloaded = ensure_demo_samples(samples_dir=vol_samples_dir)
    if not ckpt_existed or samples_downloaded > 0:
        volume.commit()

    static_samples_dir = STATIC_DIR / "samples"
    static_samples_dir.mkdir(parents=True, exist_ok=True)
    if vol_samples_dir.is_dir():
        for wav_file in sorted(vol_samples_dir.glob("*.wav")):
            shutil.copy2(wav_file, static_samples_dir / wav_file.name)

    return create_app(
        checkpoint_path=resolved_ckpt,
        device="cpu",
        threshold=float(os.environ.get("VTV_THRESHOLD", str(DEV_LOCKED_THRESHOLD))),
        latency_log_path="/tmp/latency_log.json",
        enable_live_clone=False,
        enable_telegram_webhook=True,
    )
