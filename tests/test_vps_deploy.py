"""TDD tests for Free 24/7 VPS deployment optimization and single-process sharing."""

from __future__ import annotations

from pathlib import Path
from unittest.mock import MagicMock

import pytest
import torch
from transformers import Wav2Vec2Config, Wav2Vec2Model

ROOT = Path(__file__).resolve().parent.parent


def test_wav2vec2_vn_config_json_present_and_valid():
    """Bundled 2KB Wav2Vec2 Vietnamese config enables offline model instantiation without 1.4GB download."""
    cfg_path = ROOT / "src" / "models" / "wav2vec2_vn_config.json"
    assert cfg_path.is_file(), "Missing bundled Wav2Vec2 Vietnamese config JSON"
    assert cfg_path.stat().st_size < 10_000, "Config JSON should remain lightweight (<10 KB)"

    cfg = Wav2Vec2Config.from_json_file(str(cfg_path))
    assert cfg.hidden_size == 768
    assert cfg.num_hidden_layers == 12
    assert cfg.num_attention_heads == 12


def test_load_sslaasist_checkpoint_offline_and_strips_state_dict(tmp_path, monkeypatch):
    """load_sslaasist_checkpoint loads weights cleanly without calling HF from_pretrained and frees state dict."""
    from src.models.ssl_aasist import SSLAASIST, load_sslaasist_checkpoint

    tiny_cfg = Wav2Vec2Config(
        hidden_size=64,
        num_hidden_layers=2,
        num_attention_heads=2,
        intermediate_size=128,
        conv_dim=(16,) * 7,
        num_conv_pos_embeddings=16,
        num_conv_pos_embedding_groups=4,
        apply_spec_augment=False,
        layerdrop=0.0,
    )
    torch.manual_seed(7)
    ref_model = SSLAASIST(ssl_config=tiny_cfg, ssl_dim=32, conv_channels=(8, 16), d_graph=32, n_hs=1)
    ref_model.eval()
    x = torch.randn(1, 8000)
    with torch.inference_mode():
        expected = ref_model.score(x)

    ckpt_path = tmp_path / "tiny_ckpt.pt"
    torch.save(
        {
            "model": ref_model.state_dict(),
            "model_kwargs": {**ref_model.model_kwargs, "ssl_config": tiny_cfg.to_dict()},
            "epoch": 3,
            "dev_eer": 0.04,
        },
        ckpt_path,
    )

    monkeypatch.setattr(
        Wav2Vec2Model,
        "from_pretrained",
        staticmethod(lambda *a, **kw: (_ for _ in ()).throw(AssertionError("Must not download from HF Hub"))),
    )

    loaded_model, meta = load_sslaasist_checkpoint(ckpt_path, device="cpu")
    assert "model" not in meta, "Returned metadata must strip heavy state_dict tensors"
    assert meta["epoch"] == 3
    with torch.inference_mode():
        actual = loaded_model.score(x)
    torch.testing.assert_close(actual, expected, atol=1e-5, rtol=1e-5)


def test_models_package_supports_lazy_gmm_import():
    """Importing SSLAASIST does not eagerly fail even if sklearn is excluded in minimal deploy."""
    import src.models as models_pkg
    from src.models.ssl_aasist import SSLAASIST

    assert SSLAASIST is models_pkg.SSLAASIST
    assert hasattr(models_pkg, "LFCCGMMBaseline")
    assert hasattr(models_pkg, "extract_lfcc")


def test_run_vps_shares_single_model_between_api_and_bot(tmp_path):
    """Single-process VPS runner must load the model once and share it across FastAPI & Telegram Bot."""
    from scripts.run_vps import build_vps_services

    fake_model = MagicMock()
    calls = []

    def counting_loader(ckpt_path, device):
        calls.append((str(ckpt_path), device))
        return fake_model

    runtime = build_vps_services(
        checkpoint_path=tmp_path / "ckpt.pt",
        device="cpu",
        telegram_token="123456:TEST_TOKEN",
        latency_log_path=tmp_path / "latency.json",
        model_loader=counting_loader,
    )

    assert len(calls) == 1, "Model loader must be called strictly ONCE for both API and Bot"
    assert runtime["model"] is fake_model
    assert runtime["api_app"].state.model is fake_model
    assert runtime["bot_app"] is not None


def test_vps_deploy_artifacts_exist_and_lock_live_clone():
    """Deployment configs for 24/7 Free VPS use CPU PyTorch, single process, and VTV_ENABLE_LIVE_CLONE=false."""
    req_deploy = ROOT / "requirements-deploy.txt"
    df_deploy = ROOT / "Dockerfile.deploy"
    dc_deploy = ROOT / "docker-compose.deploy.yml"

    assert req_deploy.is_file()
    assert df_deploy.is_file()
    assert dc_deploy.is_file()

    req_txt = req_deploy.read_text(encoding="utf-8").lower()
    assert "whl/cpu" in req_txt
    for excluded in ("pydub", "pytest", "kaggle", "accelerate", "jiwer"):
        assert excluded not in req_txt

    df_txt = df_deploy.read_text(encoding="utf-8")
    assert "requirements-deploy.txt" in df_txt
    assert "VTV_ENABLE_LIVE_CLONE=false" in df_txt
    assert "MALLOC_ARENA_MAX=2" in df_txt
    assert "scripts/run_vps.py" in df_txt

    assert "huggingface_hub" in req_txt


def test_ensure_checkpoint_file_skips_download_when_local_valid(tmp_path):
    """ensure_checkpoint_file skips network download if local file exists and passes SHA-256."""
    import hashlib
    from scripts.run_vps import ensure_checkpoint_file

    ckpt = tmp_path / "best_model.pt"
    payload = b"valid-model-weights"
    ckpt.write_bytes(payload)
    expected_sha = hashlib.sha256(payload).hexdigest()

    calls = []

    def fail_if_called(**_kwargs):
        calls.append(_kwargs)
        raise AssertionError("Should not download when local file is valid")

    resolved = ensure_checkpoint_file(
        ckpt,
        hf_repo_id="demo/vietruevoice-v0.9.4",
        expected_sha256=expected_sha,
        downloader=fail_if_called,
    )
    assert resolved == ckpt
    assert calls == []


def test_ensure_checkpoint_file_downloads_from_hf_and_verifies_sha(tmp_path):
    """ensure_checkpoint_file downloads from private HF repo when absent locally and validates SHA-256."""
    import hashlib
    from scripts.run_vps import ensure_checkpoint_file

    ckpt = tmp_path / "model" / "best_model.pt"
    payload = b"hf-downloaded-weights"
    expected_sha = hashlib.sha256(payload).hexdigest()
    recorded = []

    def fake_downloader(*, repo_id, filename, token, local_dir):
        recorded.append((repo_id, filename, token, local_dir))
        out = Path(local_dir) / filename
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_bytes(payload)
        return str(out)

    resolved = ensure_checkpoint_file(
        ckpt,
        hf_repo_id="demo/vietruevoice-v0.9.4",
        hf_filename="best_model.pt",
        hf_token="hf_secret_read",
        expected_sha256=expected_sha,
        downloader=fake_downloader,
    )
    assert resolved == ckpt
    assert ckpt.is_file()
    assert recorded == [("demo/vietruevoice-v0.9.4", "best_model.pt", "hf_secret_read", str(ckpt.parent))]


def test_ensure_checkpoint_file_deletes_corrupt_download_on_sha_mismatch(tmp_path):
    """Corrupted downloaded checkpoints are deleted immediately and raise ValueError."""
    from scripts.run_vps import ensure_checkpoint_file

    ckpt = tmp_path / "model" / "best_model.pt"

    def bad_downloader(*, repo_id, filename, token, local_dir):
        out = Path(local_dir) / filename
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_bytes(b"corrupted-bytes")
        return str(out)

    with pytest.raises(ValueError, match="SHA-256 mismatch"):
        ensure_checkpoint_file(
            ckpt,
            hf_repo_id="demo/vietruevoice-v0.9.4",
            hf_filename="best_model.pt",
            expected_sha256="0" * 64,
            downloader=bad_downloader,
        )

    assert not ckpt.exists(), "Corrupted downloaded file must be unlinked on SHA-256 mismatch"


def test_ensure_demo_samples_skips_without_repo_and_downloads_cleanly(tmp_path, monkeypatch):
    """ensure_demo_samples does nothing without repo_id, downloads cleanly without .cache/, and tolerates single errors."""
    from scripts.run_vps import ensure_demo_samples
    from src.app.server import _SAMPLE_CATALOG

    samples_dir = tmp_path / "samples"
    monkeypatch.delenv("VTV_HF_REPO_ID", raising=False)
    assert ensure_demo_samples(samples_dir=samples_dir) == 0

    hub_cache = tmp_path / "hub_cache"
    hub_cache.mkdir()

    def selective_downloader(*, repo_id, filename, token):
        assert repo_id == "demo/vietruevoice-v0.9.4"
        assert token == "hf_read"
        if filename.endswith("sample_spoof_f5tts.wav"):
            raise RuntimeError("Transient 404")
        cached = hub_cache / Path(filename).name
        cached.write_bytes(b"RIFFdemo")
        return str(cached)

    downloaded = ensure_demo_samples(
        samples_dir=samples_dir,
        hf_repo_id="demo/vietruevoice-v0.9.4",
        hf_token="hf_read",
        downloader=selective_downloader,
    )
    assert downloaded == len(_SAMPLE_CATALOG) - 1
    assert (samples_dir / "sample_bonafide_vivos.wav").is_file()
    assert not (samples_dir / "sample_spoof_f5tts.wav").exists()
    assert not (samples_dir / ".cache").exists()


def test_hf_spaces_dockerfile_and_stage_bundle(tmp_path):
    """Dockerfile.hf targets UID 1000 & port 7860, and stage_space_bundle excludes weights, audio, cache & secrets."""
    from scripts.deploy_hf import stage_space_bundle

    df_hf = ROOT / "Dockerfile.hf"
    assert df_hf.is_file()
    df_txt = df_hf.read_text(encoding="utf-8")
    assert "useradd -m -u 1000 user" in df_txt
    assert "PORT=7860" in df_txt
    assert "VTV_ENABLE_LIVE_CLONE=false" in df_txt
    assert "VTV_CHECKPOINT_SHA256=" in df_txt
    assert "scripts/run_vps.py" in df_txt

    staged = tmp_path / "hf_space_stage"
    staged_files = stage_space_bundle(staged)
    assert "README.md" in staged_files
    assert "Dockerfile" in staged_files
    assert "requirements-deploy.txt" in staged_files
    assert "scripts/run_vps.py" in staged_files
    assert "src/app/server.py" in staged_files

    readme_txt = (staged / "README.md").read_text(encoding="utf-8")
    assert "sdk: docker" in readme_txt
    assert "app_port: 7860" in readme_txt

    for rel in staged_files:
        low = rel.lower()
        assert not low.endswith((".pt", ".pth", ".ckpt", ".wav", ".pyc", ".pyo")), f"Forbidden staged file: {rel}"
        assert "__pycache__" not in low
        assert not low.startswith(("data/", "out/", ".env"))


def test_modal_deploy_and_telegram_webhook_artifacts():
    """deploy/modal_app.py syntax and config match requirements, and webhook payload rejects non-HTTPS URLs."""
    import ast
    from scripts.setup_telegram_webhook import build_webhook_payload

    modal_path = ROOT / "deploy" / "modal_app.py"
    assert modal_path.is_file()
    modal_txt = modal_path.read_text(encoding="utf-8")
    ast.parse(modal_txt)

    for required in (
        "taihugging/vietruevoice-v1.0.0",
        "VTV_ENABLE_LIVE_CLONE",
        "VTV_TELEGRAM_WEBHOOK",
        "modal.Volume",
        "modal.Secret",
        "scaledown_window",
        "memory=3072",
        "**/*.wav",
        "**/*.pt",
    ):
        assert required in modal_txt, f"Missing {required!r} in deploy/modal_app.py"

    payload = build_webhook_payload(
        "https://demo--vietruevoice-api-fastapi-app.modal.run/api/v1/telegram/webhook",
        secret_token="sec_123",
    )
    assert payload["url"].startswith("https://")
    assert payload["secret_token"] == "sec_123"
    assert payload["allowed_updates"] == ["message"]
    assert payload["drop_pending_updates"] is True

    with pytest.raises(ValueError, match="https://"):
        build_webhook_payload("http://insecure.example/webhook")
