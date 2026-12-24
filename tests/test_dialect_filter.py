import numpy as np
import pytest
from src.vitruevoice.dialect_evaluator import (
    compute_pitch_dynamics,
    evaluate_prosodic_consistency,
    evaluate_dialect_consistency,
)
from src.vitruevoice.base import QualityMetrics


def test_compute_pitch_dynamics():
    """Verify pitch extraction returns non-negative mean and variance for voiced signals."""
    sr = 16000
    t = np.linspace(0, 1.0, int(1.0 * sr), endpoint=False)
    # Synthetic pitch signal ~150Hz
    sig = (0.5 * np.sin(2 * np.pi * 150 * t)).astype(np.float32)
    stats = compute_pitch_dynamics(sig, sr=sr)
    
    assert "mean_f0" in stats
    assert "std_f0" in stats
    assert "cv_f0" in stats
    assert "pitch_jump_rate" in stats
    assert 130 <= stats["mean_f0"] <= 170
    assert stats["cv_f0"] >= 0.0


def test_evaluate_prosodic_consistency_match():
    """Consistent voice dynamics with matching reference should pass Gate 4."""
    sr = 16000
    t = np.linspace(0, 2.0, int(2.0 * sr), endpoint=False)
    # Smooth prosody ~140Hz
    freq = np.linspace(135, 145, len(t))
    sig = (0.4 * np.sin(2 * np.pi * freq * t)).astype(np.float32)
    
    score, match, drift = evaluate_prosodic_consistency(
        audio=sig,
        sr=sr,
        ref_audio=sig,
        ref_sr=sr,
        engine_name="VieNeu-TTS-v3Turbo"
    )
    
    assert match is True
    assert drift is False
    assert score >= 0.70


def test_evaluate_prosodic_consistency_drift_detected():
    """Wild pitch excursion or pitch jump anomalies should trigger drift (Label-Free)."""
    sr = 16000
    t = np.linspace(0, 2.0, int(2.0 * sr), endpoint=False)
    # Severe pitch shift (250Hz synthetic vs 140Hz reference)
    sig_drift = (0.4 * np.sin(2 * np.pi * 250 * t)).astype(np.float32)
    
    # Smooth natural reference ~140Hz
    freq_ref = np.linspace(135, 145, len(t))
    sig_ref = (0.4 * np.sin(2 * np.pi * freq_ref * t)).astype(np.float32)

    
    score, match, drift = evaluate_prosodic_consistency(
        audio=sig_drift,
        sr=sr,
        ref_audio=sig_ref,
        ref_sr=sr,
        engine_name="AnyEngine"
    )
    
    assert match is False
    assert drift is True
    assert score < 0.65


def test_label_free_agnostic_to_engine():
    """Gate 4 evaluates acoustic signal directly without engine-name prejudice."""
    sr = 16000
    t = np.linspace(0, 1.5, int(1.5 * sr), endpoint=False)
    sig = (0.35 * np.sin(2 * np.pi * 150 * t)).astype(np.float32)
    
    # Test F5-TTS
    s_f5, m_f5, d_f5 = evaluate_prosodic_consistency(
        audio=sig, sr=sr, ref_audio=sig, ref_sr=sr, engine_name="F5-TTS-Vietnamese"
    )
    # Test VieNeu-TTS
    s_vn, m_vn, d_vn = evaluate_prosodic_consistency(
        audio=sig, sr=sr, ref_audio=sig, ref_sr=sr, engine_name="VieNeu-TTS-v3Turbo"
    )
    
    assert m_f5 is True and m_vn is True
    assert d_f5 is False and d_vn is False
    assert abs(s_f5 - s_vn) < 1e-4


def test_quality_metrics_gate4_integration():
    """QualityMetrics dataclass must support Gate 4 prosody fields and dict subscripting."""
    qm = QualityMetrics(
        clean_wer=0.05,
        clean_cer=0.02,
        speaker_sim=0.75,
        band_2_4k_pct=0.29,
        band_4_8k_pct=0.02,
        is_catastrophic=False,
        gate1_pass=True,
        gate2_pass=True,
        gate3_pass=True,
        overall_pass=True,
        composite_score=0.85,
        dialect_score=0.55,
        dialect_match=False,
        gate4_pass=False,
        dialect_drift=True
    )
    
    assert qm["gate4_pass"] is False
    assert qm["dialect_drift"] is True
    assert qm.get("dialect_score") == 0.55


def test_evaluate_prosodic_consistency_rejects_missing_ref_in_strict_mode():
    """Strict Gate 4 must never silently pass when reference audio is missing or unvoiced."""
    sr = 16000
    t = np.linspace(0, 1.5, int(1.5 * sr), endpoint=False)
    sig = (0.35 * np.sin(2 * np.pi * 150 * t)).astype(np.float32)

    score, match, drift = evaluate_prosodic_consistency(
        audio=sig,
        sr=sr,
        ref_audio=None,
        ref_sr=sr,
        strict=True,
    )
    assert match is False
    assert drift is True
    assert score == 0.0


def test_evaluate_prosodic_consistency_rejects_excessive_pitch_jumps():
    """Gate 4 must fail when pitch jump rate > 0.18 even if mean F0 matches reference."""
    sr = 16000
    t = np.linspace(0, 2.0, int(2.0 * sr), endpoint=False)
    ref = (0.35 * np.sin(2 * np.pi * 150 * t)).astype(np.float32)

    # Alternate abruptly between 110 Hz and 190 Hz every 50 ms -> huge jump rate, ~150 Hz mean
    seg_freqs = np.where(((t * 20).astype(int) % 2) == 0, 110.0, 190.0)
    phase = 2 * np.pi * np.cumsum(seg_freqs) / sr
    jumpy = (0.35 * np.sin(phase)).astype(np.float32)

    score, match, drift = evaluate_prosodic_consistency(
        audio=jumpy,
        sr=sr,
        ref_audio=ref,
        ref_sr=sr,
        strict=True,
    )
    assert match is False
    assert drift is True
    assert score <= 1.0


def test_evaluate_prosodic_consistency_allows_matching_high_ref_jumps(monkeypatch):
    """Strict Gate 4 allows synth_jumps > 0.18 when jump_excess <= 0.18, and rejects jump_excess > 0.18."""
    dummy = np.zeros(16000, dtype=np.float32)

    # Case 1: Naturally dynamic speaker (ref_jumps=0.22, synth_jumps=0.25 -> jump_excess=0.03 <= 0.18) -> PASS
    seq_pass = iter([
        {"mean_f0": 150.0, "std_f0": 45.0, "cv_f0": 0.30, "pitch_jump_rate": 0.25},  # synth
        {"mean_f0": 148.0, "std_f0": 42.0, "cv_f0": 0.28, "pitch_jump_rate": 0.22},  # ref
    ])
    monkeypatch.setattr(
        "src.vitruevoice.dialect_evaluator.compute_pitch_dynamics",
        lambda audio, sr=16000: next(seq_pass),
    )
    score, match, drift = evaluate_prosodic_consistency(
        audio=dummy, sr=16000, ref_audio=dummy, ref_sr=16000, strict=True
    )
    assert match is True
    assert drift is False
    assert score >= 0.90

    # Case 2: Excessive relative pitch jumps (ref_jumps=0.10, synth_jumps=0.35 -> jump_excess=0.25 > 0.18) -> FAIL
    seq_fail = iter([
        {"mean_f0": 150.0, "std_f0": 30.0, "cv_f0": 0.20, "pitch_jump_rate": 0.35},  # synth
        {"mean_f0": 150.0, "std_f0": 30.0, "cv_f0": 0.20, "pitch_jump_rate": 0.10},  # ref
    ])
    monkeypatch.setattr(
        "src.vitruevoice.dialect_evaluator.compute_pitch_dynamics",
        lambda audio, sr=16000: next(seq_fail),
    )
    score_f, match_f, drift_f = evaluate_prosodic_consistency(
        audio=dummy, sr=16000, ref_audio=dummy, ref_sr=16000, strict=True
    )
    assert match_f is False
    assert drift_f is True
    assert score_f >= 0.65


def test_multigate_strict_cer_duration_and_default_gate4():
    """MultiGateEvaluator enforces CER<=0.08, dur>=1.0s, enrollment centroid, and strict Gate 4 failure when ref missing."""
    from unittest.mock import MagicMock
    import torch
    from src.vitruevoice.evaluator import MultiGateEvaluator

    ev = MultiGateEvaluator.__new__(MultiGateEvaluator)
    ev.device = "cpu"
    ev.asr_pipe = MagicMock(return_value={"text": "xin chào việt nam"})
    ev._ref_emb_cache = {}
    emb = torch.ones(192)
    ev.spk_classifier = MagicMock()
    ev.spk_classifier.encode_batch = MagicMock(return_value=emb.unsqueeze(0).unsqueeze(0))

    sr = 16000
    # Too short (0.8s < 1.0s) must fail Gate 3
    t_short = np.linspace(0, 0.8, int(0.8 * sr), endpoint=False)
    sig_short = (0.2 * np.sin(2 * np.pi * 150 * t_short)).astype(np.float32)
    qm_short = ev.evaluate(
        audio=sig_short,
        sr=sr,
        target_text="xin chào việt nam",
        ref_audio_path="",
        enrollment_centroid=emb / torch.norm(emb),
        strict_gates=True,
    )
    assert qm_short.gate3_pass is False
    assert qm_short.gate4_pass is False
    assert qm_short.overall_pass is False

    # Valid duration (1.5s) but missing ref_audio_path in strict_gates mode must fail Gate 4
    t_ok = np.linspace(0, 1.5, int(1.5 * sr), endpoint=False)
    sig_ok = (0.2 * np.sin(2 * np.pi * 150 * t_ok)).astype(np.float32)
    qm_noref = ev.evaluate(
        audio=sig_ok,
        sr=sr,
        target_text="xin chào việt nam",
        ref_audio_path="",
        enrollment_centroid=emb / torch.norm(emb),
        strict_gates=True,
    )
    assert qm_noref.gate1_pass is True
    assert qm_noref.gate2_pass is True
    assert qm_noref.gate3_pass is True
    assert qm_noref.gate4_pass is False
    assert qm_noref.overall_pass is False
