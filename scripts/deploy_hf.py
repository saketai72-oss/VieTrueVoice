"""Automate VieTrueVoice deployment to Private HF Model Hub and Public HF Spaces (Docker SDK)."""

from __future__ import annotations

import argparse
import os
from pathlib import Path
import shutil
import sys
import tempfile

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from scripts.run_vps import DEFAULT_CHECKPOINT_SHA256, _sha256_file  # noqa: E402

DEFAULT_CHECKPOINT_LOCAL = ROOT / "out" / "v095_expanded" / "B_ce" / "best_model.pt"
DEFAULT_SAMPLES_DIR = ROOT / "src" / "app" / "static" / "samples"
EXCLUDED_DIR_NAMES = {"__pycache__", ".git", ".pytest_cache", ".mypy_cache"}
EXCLUDED_FILE_SUFFIXES = (".pyc", ".pyo", ".pt", ".pth", ".ckpt", ".wav", ".mp3", ".m4a", ".ogg", ".opus")
EXCLUDED_FILE_NAMES = {".DS_Store", "Thumbs.db"}


def render_space_readme(title: str = "VieTrueVoice API") -> str:
    """Render HF Space YAML frontmatter and brief deployment documentation."""
    return (
        "---\n"
        f"title: {title}\n"
        "emoji: 🛡️\n"
        "colorFrom: emerald\n"
        "colorTo: zinc\n"
        "sdk: docker\n"
        "app_port: 7860\n"
        "short_description: Vietnamese Telephony Voice Anti-Spoofing API & Telegram Bot\n"
        "---\n\n"
        "# VieTrueVoice Inference API (Public Lockdown Mode)\n\n"
        "- Model weights (`best_model.pt`) and demo audio clips are pulled at boot from a Private HF Model Hub repository.\n"
        "- Live voice cloning (`VTV_ENABLE_LIVE_CLONE=false`) is strictly disabled in public mode.\n"
        "- Health check: `GET /health` | Verification endpoint: `POST /api/v1/predict`.\n"
    )


def render_model_card(model_repo: str) -> str:
    """Render concise Model Card for the Private HF Model Hub repository."""
    return (
        "---\n"
        "language:\n"
        "- vi\n"
        "license: other\n"
        "tags:\n"
        "- audio-classification\n"
        "- anti-spoofing\n"
        "- deepfake-detection\n"
        "- ssl-aasist\n"
        "---\n\n"
        f"# {model_repo} (Private)\n\n"
        "Official `VieTrueVoice v1.0.0` (`B_ce`) SSL-AASIST checkpoint for Vietnamese telephony anti-spoofing.\n\n"
        f"- Expected SHA-256 (`best_model.pt`): `{DEFAULT_CHECKPOINT_SHA256}`\n"
    )


def stage_space_bundle(dest_dir: Path, root: Path = ROOT) -> list[str]:
    """Copy minimal clean runtime code for HF Spaces Docker without weights, audio, cache, or secrets."""
    dest = Path(dest_dir)
    if dest.exists():
        shutil.rmtree(dest)
    dest.mkdir(parents=True, exist_ok=True)

    (dest / "README.md").write_text(render_space_readme(), encoding="utf-8")
    shutil.copy2(root / "Dockerfile.hf", dest / "Dockerfile")
    shutil.copy2(root / "requirements-deploy.txt", dest / "requirements-deploy.txt")

    scripts_dest = dest / "scripts"
    scripts_dest.mkdir(parents=True, exist_ok=True)
    shutil.copy2(root / "scripts" / "run_vps.py", scripts_dest / "run_vps.py")

    src_root = root / "src"
    src_dest = dest / "src"
    for dirpath, dirnames, filenames in os.walk(src_root):
        dirnames[:] = sorted(d for d in dirnames if d not in EXCLUDED_DIR_NAMES)
        rel_dir = Path(dirpath).relative_to(src_root)
        target_dir = src_dest / rel_dir
        target_dir.mkdir(parents=True, exist_ok=True)
        for fname in sorted(filenames):
            low = fname.lower()
            if fname in EXCLUDED_FILE_NAMES or low.endswith(EXCLUDED_FILE_SUFFIXES):
                continue
            shutil.copy2(Path(dirpath) / fname, target_dir / fname)

    return sorted(p.relative_to(dest).as_posix() for p in dest.rglob("*") if p.is_file())


def verify_local_checkpoint(
    ckpt_path: Path = DEFAULT_CHECKPOINT_LOCAL,
    expected_sha256: str = DEFAULT_CHECKPOINT_SHA256,
) -> tuple[str, int]:
    """Verify local checkpoint existence and exact SHA-256 integrity."""
    if not ckpt_path.is_file():
        raise FileNotFoundError(f"Checkpoint not found: {ckpt_path}")
    actual_sha = _sha256_file(ckpt_path)
    if expected_sha256 and actual_sha != expected_sha256.lower():
        raise ValueError(f"SHA-256 mismatch for {ckpt_path}: expected {expected_sha256}, got {actual_sha}")
    return actual_sha, ckpt_path.stat().st_size


def _read_dotenv_key(key: str, root: Path = ROOT) -> str:
    env_val = os.environ.get(key, "").strip()
    if env_val:
        return env_val
    dotenv_path = root / ".env"
    if not dotenv_path.is_file():
        return ""
    try:
        from dotenv import dotenv_values

        return str(dotenv_values(dotenv_path).get(key) or "").strip()
    except Exception:
        return ""


def _resolve_hf_user(explicit_user: str, api: Any) -> str:
    if explicit_user.strip():
        return explicit_user.strip()
    info = api.whoami()
    name = str(info.get("name", "")).strip()
    if not name:
        raise RuntimeError("Unable to detect Hugging Face username from active token.")
    return name


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Stage and deploy VieTrueVoice to Private HF Hub + HF Spaces Docker.")
    parser.add_argument("--hf-user", default="", help="Hugging Face username (auto-detected via whoami if omitted)")
    parser.add_argument("--model-repo", default="", help="Private model repo ID (default: <hf-user>/vietruevoice-v1.0.0)")
    parser.add_argument("--space-repo", default="", help="Public Space repo ID (default: <hf-user>/vietruevoice-api)")
    parser.add_argument("--cors-origins", default="*", help="Comma-separated VTV_CORS_ORIGINS for the HF Space")
    parser.add_argument("--upload-model", action="store_true", help="Upload best_model.pt (+ demo samples) to Private Model Hub")
    parser.add_argument("--skip-demo-samples", action="store_true", help="Do not upload src/app/static/samples/*.wav to Private Model Hub")
    parser.add_argument("--deploy-space", action="store_true", help="Create/push Docker Space bundle and Space variables")
    parser.add_argument("--set-telegram-secret", action="store_true", help="Push TELEGRAM_BOT_TOKEN from env/.env to HF Space Secrets")
    parser.add_argument("--space-read-token", default="", help="HF read token stored in Space secret HF_TOKEN for private model pull")
    parser.add_argument("--dry-run", action="store_true", help="Verify checkpoint SHA-256 and stage Space bundle locally without network calls")
    args = parser.parse_args(argv)

    if args.dry_run:
        hf_user = args.hf_user.strip() or "demo"
        model_repo = args.model_repo.strip() or f"{hf_user}/vietruevoice-v1.0.0"
        space_repo = args.space_repo.strip() or f"{hf_user}/vietruevoice-api"

        if DEFAULT_CHECKPOINT_LOCAL.is_file():
            sha, size_bytes = verify_local_checkpoint(DEFAULT_CHECKPOINT_LOCAL)
            print(f"[dry-run] checkpoint verified: {DEFAULT_CHECKPOINT_LOCAL} ({size_bytes} bytes, sha256={sha})")
        else:
            print(f"[dry-run] warning: local checkpoint missing at {DEFAULT_CHECKPOINT_LOCAL}")

        wav_count = len(list(DEFAULT_SAMPLES_DIR.glob("*.wav"))) if DEFAULT_SAMPLES_DIR.is_dir() else 0
        print(f"[dry-run] model repo (private=True): {model_repo} | local demo wavs: {wav_count}")
        print(f"[dry-run] space repo (docker, private=False): {space_repo} | VTV_CORS_ORIGINS={args.cors_origins}")

        with tempfile.TemporaryDirectory() as tmp_dir:
            staged_files = stage_space_bundle(Path(tmp_dir) / "space_bundle")
            print(f"[dry-run] staged {len(staged_files)} clean files for HF Space:")
            for rel in staged_files:
                print(f"  - {rel}")
        return 0

    if not (args.upload_model or args.deploy_space or args.set_telegram_secret):
        parser.error("Specify at least one action: --upload-model, --deploy-space, --set-telegram-secret, or --dry-run")

    from huggingface_hub import HfApi

    api = HfApi()
    hf_user = _resolve_hf_user(args.hf_user, api)
    model_repo = args.model_repo.strip() or f"{hf_user}/vietruevoice-v1.0.0"
    space_repo = args.space_repo.strip() or f"{hf_user}/vietruevoice-api"

    if args.upload_model:
        sha, size_bytes = verify_local_checkpoint(DEFAULT_CHECKPOINT_LOCAL)
        print(f"[hf] Verified checkpoint SHA-256={sha} ({size_bytes} bytes)")
        api.create_repo(repo_id=model_repo, repo_type="model", private=True, exist_ok=True)
        with tempfile.TemporaryDirectory() as tmp_dir:
            card_path = Path(tmp_dir) / "README.md"
            card_path.write_text(render_model_card(model_repo), encoding="utf-8")
            api.upload_file(
                path_or_fileobj=str(card_path),
                path_in_repo="README.md",
                repo_id=model_repo,
                repo_type="model",
                commit_message="[AI] docs: add private model card for v1.0.0 (B_ce)",
            )
        api.upload_file(
            path_or_fileobj=str(DEFAULT_CHECKPOINT_LOCAL),
            path_in_repo="best_model.pt",
            repo_id=model_repo,
            repo_type="model",
            commit_message="[AI] release: upload VieTrueVoice v1.0.0 (B_ce) best_model.pt",
        )
        if not args.skip_demo_samples and DEFAULT_SAMPLES_DIR.is_dir():
            for wav_path in sorted(DEFAULT_SAMPLES_DIR.glob("*.wav")):
                api.upload_file(
                    path_or_fileobj=str(wav_path),
                    path_in_repo=f"samples/{wav_path.name}",
                    repo_id=model_repo,
                    repo_type="model",
                    commit_message=f"[AI] data: upload private demo clip {wav_path.name}",
                )
        print(f"[hf] Uploaded private model repo: https://huggingface.co/{model_repo}")

    if args.deploy_space:
        api.create_repo(repo_id=space_repo, repo_type="space", space_sdk="docker", private=False, exist_ok=True)
        with tempfile.TemporaryDirectory() as tmp_dir:
            bundle_dir = Path(tmp_dir) / "space_bundle"
            staged_files = stage_space_bundle(bundle_dir)
            print(f"[hf] Uploading {len(staged_files)} clean runtime files to Space {space_repo}...")
            api.upload_folder(
                folder_path=str(bundle_dir),
                repo_id=space_repo,
                repo_type="space",
                commit_message="[AI] deploy: sync Docker runtime bundle for VieTrueVoice v1.0.0",
                delete_patterns="*",
            )

        space_vars = {
            "VTV_HF_REPO_ID": model_repo,
            "VTV_HF_FILENAME": "best_model.pt",
            "VTV_CHECKPOINT_SHA256": DEFAULT_CHECKPOINT_SHA256,
            "VTV_ENABLE_LIVE_CLONE": "false",
            "VTV_CORS_ORIGINS": args.cors_origins.strip() or "*",
        }
        for key, value in space_vars.items():
            api.add_space_variable(repo_id=space_repo, key=key, value=value)

        read_token = args.space_read_token.strip() or os.environ.get("HF_TOKEN", "").strip()
        if read_token:
            api.add_space_secret(repo_id=space_repo, key="HF_TOKEN", value=read_token)
        else:
            print("[hf] Warning: HF_TOKEN secret not set on Space; set a Read token manually if model repo is private.")

        space_slug = space_repo.replace("/", "-").replace("_", "-").lower()
        print(f"[hf] Space deployed: https://huggingface.co/spaces/{space_repo}")
        print(f"[hf] Expected direct API URL: https://{space_slug}.hf.space")

    if args.set_telegram_secret:
        tg_token = _read_dotenv_key("TELEGRAM_BOT_TOKEN")
        if not tg_token:
            raise RuntimeError("TELEGRAM_BOT_TOKEN not found in environment or .env")
        api.add_space_secret(repo_id=space_repo, key="TELEGRAM_BOT_TOKEN", value=tg_token)
        print(f"[hf] TELEGRAM_BOT_TOKEN secret configured on Space {space_repo}")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
