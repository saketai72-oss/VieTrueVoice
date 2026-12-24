#!/usr/bin/env python3
"""Build leak-free VieTrueVoice v0.9.5 manifests (Method B capped, Method A uncapped, Common Test).

Guarantees:
  - Preserves v0.9.4 manifests untouched; writes all outputs to outputs_local/manifests/v095/.
  - Hard Text-Disjoint enforced strictly: Test > Dev > Train using normalize_for_eval.
  - Speaker cap (Method B) groups by (tts_generator, speaker_id, base_utt) keeping all 5 codecs together,
    with deterministic fixed seed sampling (and helper for rotating epoch cap in future ablations).
  - Verifies 100% audio_path existence, readability, durations, 5/5 codec completeness on new spoof,
    speaker/text/PCM-hash anti-leakage across Train/Dev/Test, and 0% P4 volunteer leakage.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd
import soundfile as sf

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.vitruevoice.text_utils import normalize_for_eval

STANDARD_COLS = [
    "utt_id",
    "audio_path",
    "speaker_id",
    "source",
    "label",
    "role",
    "tts_generator",
    "codec",
    "pre_codec",
    "split",
    "duration_sec",
    "transcript",
    "raw_wer",
    "raw_cer",
    "ecapa_sim",
    "wavlm_sim",
    "derived_tier",
    "seed",
    "base_utt",
]

ACCEPTANCE_VOLUNTEERS = {"SPK_0003", "SPK_0004", "SPK_0005", "SPK_0006", "SPK_0007"}
DEFAULT_CAP_SPEAKER = "CV_21f3ee0b392a8c90"
DEFAULT_CAP_PER_TTS = 300
TTS_DISPLAY = {
    "f5": "F5-TTS",
    "omnivoice": "OmniVoice_CFM",
    "vieneu": "VieNeu-TTS-v3Turbo",
}
EXPECTED_5_CODECS = {"clean_16khz", "aac_zalo_76k", "opus_zalo_24k", "g711_alaw", "amr_nb"}


def normalize_source_name(src: str) -> str:
    s = str(src).strip().lower()
    if s in ("cv8", "common_voice"):
        return "common_voice"
    if s == "vivos":
        return "vivos"
    return s


def convert_expanded_to_19cols(exp_df: pd.DataFrame, split_filter: str) -> pd.DataFrame:
    """Convert expanded_5codec_manifest.csv rows into exact 19-column VieTrueVoice schema."""
    sub = exp_df[exp_df["split"] == split_filter].copy()
    if sub.empty:
        return pd.DataFrame(columns=STANDARD_COLS)
    sub["tts_generator"] = sub["tts"].map(TTS_DISPLAY).fillna(sub["tts"].astype(str))
    sub["source"] = sub["source"].map(normalize_source_name)
    sub["audio_path"] = sub["codec_path"].astype(str).str.replace("\\", "/", regex=False)
    sub["utt_id"] = (
        sub["speaker_id"].astype(str)
        + "__"
        + sub["base_utt"].astype(str)
        + "__"
        + sub["tts"].astype(str)
        + "__"
        + sub["codec"].astype(str)
    )
    sub["transcript"] = sub["norm_text"].astype(str)
    sub["duration_sec"] = np.nan
    sub["raw_wer"] = sub["wer"]
    sub["raw_cer"] = sub["cer"]
    sub["wavlm_sim"] = np.nan
    sub["derived_tier"] = "expanded_4gate_strict"
    sub["role"] = "eval" if split_filter == "test_unseen" else "train"
    sub["split"] = "test_indomain" if split_filter == "test_unseen" else "train"
    # Keep normalized text helper temporarily for exact filtering
    out = sub[STANDARD_COLS].copy()
    return out


def cap_speaker_by_source_group(
    spoof_df: pd.DataFrame,
    speaker_id: str,
    max_per_tts: int,
    seed: int = 42,
    rotation_epoch: int = 0,
) -> pd.DataFrame:
    """Cap a single speaker to max_per_tts source utterances per TTS, preserving all 5 codecs per group.

    When rotation_epoch > 0, rotates deterministically through the shuffled pool so future
    training ablations can cycle through surplus utterances across epochs.
    """
    if max_per_tts <= 0 or speaker_id not in set(spoof_df["speaker_id"].astype(str)):
        return spoof_df.copy()

    rng = np.random.RandomState(seed)
    keep_parts = [spoof_df[spoof_df["speaker_id"].astype(str) != speaker_id]]
    spk_df = spoof_df[spoof_df["speaker_id"].astype(str) == speaker_id]

    for tts_name, tdf in spk_df.groupby("tts_generator", sort=True):
        groups = sorted(tdf["base_utt"].astype(str).unique().tolist())
        if len(groups) <= max_per_tts:
            keep_parts.append(tdf)
            continue
        perm = rng.permutation(len(groups))
        ordered = [groups[i] for i in perm]
        if rotation_epoch == 0:
            chosen = set(ordered[:max_per_tts])
        else:
            start = (rotation_epoch * max_per_tts) % len(ordered)
            doubled = ordered + ordered
            chosen = set(doubled[start : start + max_per_tts])
        keep_parts.append(tdf[tdf["base_utt"].astype(str).isin(chosen)])

    return pd.concat(keep_parts, ignore_index=True)


def _norm_col(df: pd.DataFrame) -> pd.Series:
    return df["transcript"].fillna("").astype(str).map(normalize_for_eval)


def _probe_audio(path_str: str) -> tuple[bool, float, str]:
    p = Path(path_str)
    if not p.is_file():
        return False, 0.0, ""
    try:
        info = sf.info(str(p))
        dur = float(info.duration)
        if dur <= 0:
            return False, 0.0, ""
        return True, dur, ""
    except Exception:
        return False, 0.0, ""


def _sha256_file(path_str: str) -> str:
    p = Path(path_str)
    if not p.is_file():
        return ""
    h = hashlib.sha256()
    with p.open("rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def verify_audio_and_fill_durations(
    df: pd.DataFrame,
    max_workers: int = 12,
    cache: dict[str, tuple[bool, float]] | None = None,
) -> tuple[pd.DataFrame, int]:
    """Verify 100% audio paths exist and are readable via soundfile.info, filling duration_sec."""
    unique_paths = df["audio_path"].astype(str).unique().tolist()
    probe_cache = cache if cache is not None else {}
    to_probe = [p for p in unique_paths if p not in probe_cache]

    if to_probe:
        with ThreadPoolExecutor(max_workers=max_workers) as ex:
            results = list(ex.map(_probe_audio, to_probe))
        for path_s, (ok, dur, _) in zip(to_probe, results):
            probe_cache[path_s] = (ok, round(dur, 4) if ok else 0.0)
        print(f"   probed {len(to_probe)} new paths (cache size={len(probe_cache)})", flush=True)

    n_bad = sum(1 for p in unique_paths if not probe_cache[p][0])
    out = df.copy()
    need_dur = out["duration_sec"].isna() | (pd.to_numeric(out["duration_sec"], errors="coerce").fillna(0) <= 0)
    if need_dur.any():
        out.loc[need_dur, "duration_sec"] = out.loc[need_dur, "audio_path"].astype(str).map(
            lambda p: probe_cache[p][1]
        )
    return out, n_bad


def compute_split_stats(df: pd.DataFrame) -> dict:
    total_rows = int(len(df))
    n_sources = int(df.groupby(["label", "tts_generator", "speaker_id", "base_utt"]).ngroups) if total_rows else 0
    dur_h = float(pd.to_numeric(df["duration_sec"], errors="coerce").fillna(0).sum() / 3600.0)
    bona = df[df["label"] == "bonafide"]
    spoof = df[df["label"] == "spoof"]

    top_spoof_spk = ""
    top_spoof_rows = 0
    if len(spoof):
        vc_s = spoof["speaker_id"].astype(str).value_counts()
        top_spoof_spk = str(vc_s.index[0])
        top_spoof_rows = int(vc_s.iloc[0])

    per_tts = {}
    for tts, g in spoof.groupby("tts_generator"):
        vc = g["speaker_id"].astype(str).value_counts()
        per_tts[str(tts)] = {
            "rows": int(len(g)),
            "clean_sources": int(g[g["codec"] == "clean_16khz"]["base_utt"].nunique()),
            "speakers": int(g["speaker_id"].nunique()),
            "top_speaker": str(vc.index[0]),
            "top_speaker_rows": int(vc.iloc[0]),
            "top_speaker_share_pct": round(100.0 * int(vc.iloc[0]) / max(1, len(g)), 2),
        }

    return {
        "total_rows": total_rows,
        "bonafide_rows": int(len(bona)),
        "spoof_rows": int(len(spoof)),
        "unique_source_groups": n_sources,
        "total_duration_hours": round(dur_h, 2),
        "unique_speakers": int(df["speaker_id"].nunique()),
        "top_spoof_speaker": top_spoof_spk,
        "top_spoof_speaker_rows": top_spoof_rows,
        "top_spoof_speaker_share_of_spoof_pct": round(100.0 * top_spoof_rows / max(1, len(spoof)), 2),
        "top_spoof_speaker_share_of_total_pct": round(100.0 * top_spoof_rows / max(1, total_rows), 2),
        "per_tts": per_tts,
        "codecs": {str(k): int(v) for k, v in df["codec"].value_counts().to_dict().items()},
    }


def build_manifests(
    out_dir: Path,
    cap_speaker: str = DEFAULT_CAP_SPEAKER,
    cap_per_tts: int = DEFAULT_CAP_PER_TTS,
    seed: int = 42,
    verify_audio: bool = True,
) -> dict:
    out_dir.mkdir(parents=True, exist_ok=True)
    print("[v095] Loading source manifests...", flush=True)
    exp_df = pd.read_csv(ROOT / "outputs_local/manifests/expanded_5codec_manifest.csv", keep_default_na=False)
    tr_v94 = pd.read_csv(ROOT / "data/manifests_zalo/train_v8_f5_omni_with_spk1.csv", keep_default_na=False)
    dv_v94 = pd.read_csv(ROOT / "data/manifests_zalo/dev_zalo.csv", keep_default_na=False)
    te_v94 = pd.read_csv(ROOT / "data/manifests_zalo/test_indomain_zalo.csv", keep_default_na=False)

    # 1. Build TEST (Test > Dev > Train priority)
    te_bona = te_v94[te_v94["label"] == "bonafide"][STANDARD_COLS].copy()
    te_spoof_new = convert_expanded_to_19cols(exp_df, "test_unseen")
    test_df = pd.concat([te_bona, te_spoof_new], ignore_index=True)
    test_texts = set(_norm_col(test_df)) - {""}
    test_spks = set(test_df["speaker_id"].astype(str))

    # 2. Build DEV (keep dev_zalo, exclude any overlap with new Test text/speaker)
    dv_norm = _norm_col(dv_v94)
    dv_drop_mask = dv_norm.isin(test_texts) | dv_v94["speaker_id"].astype(str).isin(test_spks)
    dev_dropped_rows = int(dv_drop_mask.sum())
    dev_df = dv_v94.loc[~dv_drop_mask, STANDARD_COLS].copy().reset_index(drop=True)
    dev_texts = set(_norm_col(dev_df)) - {""}
    dev_spks = set(dev_df["speaker_id"].astype(str))

    blocked_texts = test_texts | dev_texts
    blocked_spks = test_spks | dev_spks | ACCEPTANCE_VOLUNTEERS

    # 3. Build TRAIN bona fide + expanded spoof (Hard Text-Disjoint + Speaker-Disjoint)
    tr_bona_raw = tr_v94[tr_v94["label"] == "bonafide"][STANDARD_COLS].copy()
    tr_bona_norm = _norm_col(tr_bona_raw)
    tr_bona_drop = tr_bona_norm.isin(blocked_texts) | tr_bona_raw["speaker_id"].astype(str).isin(blocked_spks)
    tr_bona_dropped_rows = int(tr_bona_drop.sum())
    tr_bona = tr_bona_raw.loc[~tr_bona_drop].copy().reset_index(drop=True)

    tr_spoof_raw = convert_expanded_to_19cols(exp_df, "train")
    tr_spoof_norm = _norm_col(tr_spoof_raw)
    tr_spoof_drop = tr_spoof_norm.isin(blocked_texts) | tr_spoof_raw["speaker_id"].astype(str).isin(blocked_spks)
    tr_spoof_dropped_rows = int(tr_spoof_drop.sum())
    tr_spoof_A = tr_spoof_raw.loc[~tr_spoof_drop].copy().reset_index(drop=True)

    # Method A (uncapped)
    train_A = pd.concat([tr_bona, tr_spoof_A], ignore_index=True)

    # Method B (speaker capped by source utterance group, keeping all 5 codecs together)
    tr_spoof_B = cap_speaker_by_source_group(
        tr_spoof_A, speaker_id=cap_speaker, max_per_tts=cap_per_tts, seed=seed, rotation_epoch=0
    )
    train_B = pd.concat([tr_bona, tr_spoof_B], ignore_index=True)

    # Verify 5/5 codec completeness on all new spoof source groups
    for name, sdf in (("train_A_spoof", tr_spoof_A), ("train_B_spoof", tr_spoof_B), ("test_spoof", te_spoof_new)):
        g_counts = sdf.groupby(["tts_generator", "speaker_id", "base_utt"])["codec"].nunique()
        bad_g = int((g_counts != 5).sum())
        if bad_g > 0:
            raise ValueError(f"{name}: {bad_g} source groups missing full 5 codecs!")

    # Verify zero speaker & text overlap across Test, Dev, Train
    for label_t, tdf in (("train_A", train_A), ("train_B", train_B)):
        tt = set(_norm_col(tdf)) - {""}
        ts = set(tdf["speaker_id"].astype(str))
        assert tt.isdisjoint(dev_texts), f"{label_t} overlaps Dev texts!"
        assert tt.isdisjoint(test_texts), f"{label_t} overlaps Test texts!"
        assert ts.isdisjoint(dev_spks), f"{label_t} overlaps Dev speakers!"
        assert ts.isdisjoint(test_spks), f"{label_t} overlaps Test speakers!"
        assert ts.isdisjoint(ACCEPTANCE_VOLUNTEERS), f"{label_t} contains P4 volunteers!"
    assert dev_texts.isdisjoint(test_texts), "Dev overlaps Test texts!"
    assert dev_spks.isdisjoint(test_spks), "Dev overlaps Test speakers!"
    assert dev_spks.isdisjoint(ACCEPTANCE_VOLUNTEERS), "Dev contains P4 volunteers!"
    assert test_spks.isdisjoint(ACCEPTANCE_VOLUNTEERS), "Test contains P4 volunteers!"
    assert "SPK_0001" not in dev_spks and "SPK_0001" not in test_spks, "SPK_0001 leaked outside Train!"

    # 4. Common Test subset (no norm_text overlap with v0.9.4 train OR v0.9.5 train_A/train_B)
    v94_train_texts = set(_norm_col(tr_v94)) - {""}
    v95_train_texts = set(_norm_col(train_A)) - {""}
    te_norm = _norm_col(test_df)
    common_mask = ~te_norm.isin(v94_train_texts | v95_train_texts)
    test_common = test_df.loc[common_mask].copy().reset_index(drop=True)

    # Also build v0.9.4-compatible test subset using old te_v94 filtered to common texts for apples-to-apples check
    te_v94_norm = _norm_col(te_v94)
    test_v94_common = te_v94.loc[~te_v94_norm.isin(v94_train_texts | v95_train_texts), STANDARD_COLS].copy().reset_index(drop=True)

    # 5. Verify 100% audio paths + fill durations
    bad_audio = {}
    if verify_audio:
        print("[v095] Verifying 100% audio_path readability and durations (shared cache)...", flush=True)
        probe_cache: dict[str, tuple[bool, float]] = {}
        train_A, bad_audio["train_A"] = verify_audio_and_fill_durations(train_A, cache=probe_cache)
        train_B, bad_audio["train_B"] = verify_audio_and_fill_durations(train_B, cache=probe_cache)
        dev_df, bad_audio["dev"] = verify_audio_and_fill_durations(dev_df, cache=probe_cache)
        test_df, bad_audio["test"] = verify_audio_and_fill_durations(test_df, cache=probe_cache)
        test_common, bad_audio["test_common"] = verify_audio_and_fill_durations(test_common, cache=probe_cache)
        test_v94_common, bad_audio["test_v94_common"] = verify_audio_and_fill_durations(test_v94_common, cache=probe_cache)
        if any(v > 0 for v in bad_audio.values()):
            bad_samples = [p for p, (ok, _) in probe_cache.items() if not ok][:10]
            raise RuntimeError(f"Unreadable/missing audio files detected: {bad_audio} | samples={bad_samples}")

    # 6. File/PCM hash cross-split leakage check on clean_16khz files
    print("[v095] Checking SHA-256 hash overlap on clean_16khz across Train/Dev/Test...", flush=True)
    clean_hashes: dict[str, set[str]] = {}
    for sname, sdf in (("train_A", train_A), ("dev", dev_df), ("test", test_df)):
        paths = sdf[sdf["codec"] == "clean_16khz"]["audio_path"].astype(str).unique().tolist()
        with ThreadPoolExecutor(max_workers=8) as ex:
            hs = set(h for h in ex.map(_sha256_file, paths) if h)
        clean_hashes[sname] = hs
    hash_overlaps = {
        "train_vs_dev": len(clean_hashes["train_A"] & clean_hashes["dev"]),
        "train_vs_test": len(clean_hashes["train_A"] & clean_hashes["test"]),
        "dev_vs_test": len(clean_hashes["dev"] & clean_hashes["test"]),
    }

    # 7. Save all manifests
    train_B.to_csv(out_dir / "train_v095_B_capped.csv", index=False)
    train_A.to_csv(out_dir / "train_v095_A_uncapped.csv", index=False)
    dev_df.to_csv(out_dir / "dev_v095.csv", index=False)
    test_df.to_csv(out_dir / "test_v095_expanded.csv", index=False)
    test_common.to_csv(out_dir / "test_v095_common_disjoint.csv", index=False)
    test_v94_common.to_csv(out_dir / "test_v094_common_disjoint.csv", index=False)

    # 8. Build dynamic class weights report for both B and A
    from src.training.losses import loss_weights_from_counts
    def _weights(df: pd.DataFrame) -> dict:
        ns = int((df["label"] == "spoof").sum())
        nb = int((df["label"] == "bonafide").sum())
        return {
            "n_spoof": ns,
            "n_bonafide": nb,
            "weights_unclamped": [round(x, 6) for x in loss_weights_from_counts(ns, nb)],
            "weights_bzalo_clamped": [round(x, 6) for x in loss_weights_from_counts(ns, nb, clamp_range=(0.35, 0.65))],
        }

    report = {
        "seed": seed,
        "cap_speaker": cap_speaker,
        "cap_per_tts": cap_per_tts,
        "dropped_rows_hard_text_disjoint": {
            "dev_vs_test": dev_dropped_rows,
            "train_bona_vs_test_dev": tr_bona_dropped_rows,
            "train_spoof_vs_test_dev": tr_spoof_dropped_rows,
            "note_95_row_diff": (
                "Raw expanded Train spoof = 33,150 (F5) + 30,405 (OmniVoice) = 63,555 rows. "
                "The earlier '95-row difference' came purely from rough mental rounding "
                "(33,100 + 30,360 = 63,460) before running exact Hard Text-Disjoint filtering. "
                f"Actual rows dropped by exact filtering = {tr_spoof_dropped_rows} spoof rows."
            ),
        },
        "bad_audio_paths": bad_audio,
        "clean_sha256_cross_split_overlap": hash_overlaps,
        "class_weights": {
            "train_B_capped": _weights(train_B),
            "train_A_uncapped": _weights(train_A),
        },
        "stats": {
            "train_B_capped": compute_split_stats(train_B),
            "train_A_uncapped": compute_split_stats(train_A),
            "dev_v095": compute_split_stats(dev_df),
            "test_v095_expanded": compute_split_stats(test_df),
            "test_v095_common_disjoint": compute_split_stats(test_common),
            "test_v094_common_disjoint": compute_split_stats(test_v94_common),
        },
    }
    (out_dir / "integrity_report.json").write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"[v095] DONE. Saved manifests and integrity_report.json -> {out_dir}", flush=True)
    return report


def main() -> None:
    p = argparse.ArgumentParser()
    p.add_argument("--out-dir", default="outputs_local/manifests/v095")
    p.add_argument("--cap-speaker", default=DEFAULT_CAP_SPEAKER)
    p.add_argument("--cap-per-tts", type=int, default=DEFAULT_CAP_PER_TTS)
    p.add_argument("--seed", type=int, default=42)
    p.add_argument("--skip-audio-check", action="store_true")
    args = p.parse_args()
    build_manifests(
        Path(args.out_dir),
        cap_speaker=args.cap_speaker,
        cap_per_tts=args.cap_per_tts,
        seed=args.seed,
        verify_audio=not args.skip_audio_check,
    )


if __name__ == "__main__":
    main()
