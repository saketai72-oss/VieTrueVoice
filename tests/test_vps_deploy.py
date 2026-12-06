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
