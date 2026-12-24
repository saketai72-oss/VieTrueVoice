"""TDD integrity tests for VieTrueVoice v0.9.5 manifest builder and AM-Softmax class weights."""

from __future__ import annotations

import pandas as pd
import torch

from scripts.build_v095_manifests import (
    EXPECTED_5_CODECS,
    cap_speaker_by_source_group,
)
from src.training.losses import AMSoftmaxLoss, loss_weights_from_counts


def _make_spoof_df(n_f5: int = 10, n_omni: int = 8) -> pd.DataFrame:
    rows = []
    for tts, n in (("F5-TTS", n_f5), ("OmniVoice_CFM", n_omni)):
        for i in range(n):
            for c in sorted(EXPECTED_5_CODECS):
                rows.append({
                    "speaker_id": "CV_BIG",
                    "tts_generator": tts,
                    "base_utt": f"u_{i:03d}",
                    "codec": c,
                    "label": "spoof",
                })
    # Add an uncapped speaker
    for c in sorted(EXPECTED_5_CODECS):
        rows.append({
            "speaker_id": "VIVOSSPK01",
            "tts_generator": "F5-TTS",
            "base_utt": "v_001",
            "codec": c,
            "label": "spoof",
        })
    return pd.DataFrame(rows)


def test_cap_speaker_groups_all_5_codecs_and_is_deterministic():
    df = _make_spoof_df(n_f5=10, n_omni=8)
    c1 = cap_speaker_by_source_group(df, "CV_BIG", max_per_tts=4, seed=42, rotation_epoch=0)
    c2 = cap_speaker_by_source_group(df, "CV_BIG", max_per_tts=4, seed=42, rotation_epoch=0)
    assert set(c1["base_utt"]) == set(c2["base_utt"])

    cv = c1[c1["speaker_id"] == "CV_BIG"]
    for tts in ("F5-TTS", "OmniVoice_CFM"):
        sub = cv[cv["tts_generator"] == tts]
        assert sub["base_utt"].nunique() == 4
        assert len(sub) == 4 * 5
        g_counts = sub.groupby("base_utt")["codec"].nunique()
        assert (g_counts == 5).all()

    # Non-capped speaker untouched
    assert len(c1[c1["speaker_id"] == "VIVOSSPK01"]) == 5


def test_cap_speaker_rotation_epoch_selects_surplus_utterances():
    df = _make_spoof_df(n_f5=10, n_omni=8)
    e0 = cap_speaker_by_source_group(df, "CV_BIG", max_per_tts=5, seed=42, rotation_epoch=0)
    e1 = cap_speaker_by_source_group(df, "CV_BIG", max_per_tts=5, seed=42, rotation_epoch=1)
    u0 = set(e0[(e0["speaker_id"] == "CV_BIG") & (e0["tts_generator"] == "F5-TTS")]["base_utt"])
    u1 = set(e1[(e1["speaker_id"] == "CV_BIG") & (e1["tts_generator"] == "F5-TTS")]["base_utt"])
    assert len(u0) == 5 and len(u1) == 5
    assert u0.isdisjoint(u1)


def test_am_softmax_actually_applies_class_weights():
    torch.manual_seed(0)
    feats = torch.randn(4, 16)
    W = torch.randn(2, 16)
    targets = torch.tensor([0, 0, 1, 1], dtype=torch.long)

    loss_even = AMSoftmaxLoss(16, 2, s=30.0, m=0.35, weight=torch.tensor([0.5, 0.5]))
    loss_skew = AMSoftmaxLoss(16, 2, s=30.0, m=0.35, weight=torch.tensor([0.9, 0.1]))
    l_even = loss_even(feats, targets, weight_matrix=W)
    l_skew = loss_skew(feats, targets, weight_matrix=W)
    assert not torch.isclose(l_even, l_skew, atol=1e-4)

    # Dynamic weights check matches N / (2 * Nc) normalized to sum=1
    w = loss_weights_from_counts(52230, 46800)
    assert abs(sum(w) - 1.0) < 1e-9
    assert w[0] < w[1]
