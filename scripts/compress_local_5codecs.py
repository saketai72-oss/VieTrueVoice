#!/usr/bin/env python3
"""Resumable multi-threaded 5-codec compressor for local 4/4-passing TTS clones.

Generates 4 compressed variants alongside each clean_16khz WAV:
  - aac_zalo_76k  (AAC-LC 76kbps @ 48kHz mono via ADTS stream)
  - opus_zalo_24k (Opus 24kbps OGG stream)
  - g711_alaw     (G.711 A-law 8kHz -> 16kHz PCM_16)
  - amr_nb        (AMR-NB simulation via CodecSimulator._amr_np)

Writes paired 5-codec manifest to outputs_local/manifests/expanded_5codec_manifest.csv.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

import pandas as pd
import soundfile as sf

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from scripts.generate_zalo_paired_manifests import (
    transcode_aac_adts_stream,
    transcode_opus_ogg_stream,
)
from src.preprocessing.codec_simulator import CodecSimulator

LOCAL_ROOT = ROOT / "outputs_local"
STATE_DIR = LOCAL_ROOT / "state"
CLEAN_DIR = LOCAL_ROOT / "clean"
MANIFEST_DIR = LOCAL_ROOT / "manifests"


def transcode_g711_alaw(raw_wav_bytes: bytes) -> bytes:
    cmd_enc = [
        "ffmpeg", "-v", "error", "-i", "pipe:0",
        "-ar", "8000", "-ac", "1", "-c:a", "pcm_alaw", "-f", "alaw", "pipe:1",
    ]
    proc_enc = subprocess.run(cmd_enc, input=raw_wav_bytes, capture_output=True, check=True)
    cmd_dec = [
        "ffmpeg", "-v", "error", "-f", "alaw", "-ar", "8000", "-ac", "1", "-i", "pipe:0",
        "-f", "wav", "-ar", "16000", "-ac", "1", "pipe:1",
    ]
    proc_dec = subprocess.run(cmd_dec, input=proc_enc.stdout, capture_output=True, check=True)
    return proc_dec.stdout


def process_one(rec: dict, clean_p: Path) -> tuple[list[dict], bool, str]:
    """Compress 1 clean WAV into 4 codecs if missing, returning 5 manifest rows."""
    sim = CodecSimulator(sr=16000)
    try:
        raw_bytes = clean_p.read_bytes()
        sha256 = hashlib.sha256(raw_bytes).hexdigest()

        aac_p = clean_p.with_name(f"{clean_p.stem}_aac_zalo_76k.wav")
        opus_p = clean_p.with_name(f"{clean_p.stem}_opus_zalo_24k.wav")
        g711_p = clean_p.with_name(f"{clean_p.stem}_g711_alaw.wav")
        amr_p = clean_p.with_name(f"{clean_p.stem}_amr_nb.wav")

        created_any = False
        if not aac_p.exists() or aac_p.stat().st_size == 0:
            aac_p.write_bytes(transcode_aac_adts_stream(raw_bytes))
            created_any = True
        if not opus_p.exists() or opus_p.stat().st_size == 0:
            opus_p.write_bytes(transcode_opus_ogg_stream(raw_bytes))
            created_any = True
        if not g711_p.exists() or g711_p.stat().st_size == 0:
            g711_p.write_bytes(transcode_g711_alaw(raw_bytes))
            created_any = True
        if not amr_p.exists() or amr_p.stat().st_size == 0:
            sig, sr = sf.read(str(clean_p), dtype="float32")
            if sig.ndim > 1:
                sig = sig.mean(axis=1)
            amr_sig = sim._amr_np(sig)
            sf.write(str(amr_p), amr_sig, sr, subtype="PCM_16")
            created_any = True

        split = "test_unseen" if rec["tts"] == "vieneu" else "train"
        pre_codec = "mp3" if rec.get("source") == "cv8" else "none"
        base_meta = {
            "split": split,
            "label": "spoof",
            "role": "eval" if split == "test_unseen" else "train",
            "source": rec.get("source", ""),
            "pre_codec": pre_codec,
            "speaker_id": rec["speaker_id"],
            "base_utt": rec["base_utt"],
            "norm_text": rec["norm_text"],
            "tts": rec["tts"],
            "seed": rec.get("seed", 100),
            "ref_idx": rec.get("ref_idx", 0),
            "clean_sha256": sha256,
            "wer": rec.get("wer", 0.0),
            "cer": rec.get("cer", 0.0),
            "ecapa_sim": rec.get("ecapa_sim", 0.0),
            "dialect_score": rec.get("dialect_score", 0.0),
            "pass_4of4": True,
        }
        rows = [
            {**base_meta, "codec": "clean_16khz", "codec_path": clean_p.as_posix()},
            {**base_meta, "codec": "aac_zalo_76k", "codec_path": aac_p.as_posix()},
            {**base_meta, "codec": "opus_zalo_24k", "codec_path": opus_p.as_posix()},
            {**base_meta, "codec": "g711_alaw", "codec_path": g711_p.as_posix()},
            {**base_meta, "codec": "amr_nb", "codec_path": amr_p.as_posix()},
        ]
        return rows, created_any, ""
    except Exception as exc:
        return [], False, f"{clean_p.name}: {exc}"


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--workers", type=int, default=8)
    args = parser.parse_args()

    MANIFEST_DIR.mkdir(parents=True, exist_ok=True)
    jobs: list[tuple[dict, Path]] = []
    missing_by_tts: dict[str, int] = {}

    for tts_name in ("f5", "omnivoice", "vieneu"):
        pf = STATE_DIR / f"progress_{tts_name}.jsonl"
        if not pf.exists():
            continue
        recs = [json.loads(l) for l in pf.read_text(encoding="utf-8").splitlines() if l.strip()]
        seen = {(str(r["speaker_id"]), str(r["norm_text"])): r for r in recs}
        miss = 0
        for rec in seen.values():
            if not rec.get("pass_4of4"):
                continue
            clean_p = CLEAN_DIR / tts_name / str(rec["speaker_id"]) / f"{rec['base_utt']}_{tts_name}.wav"
            if clean_p.exists():
                jobs.append((rec, clean_p))
            else:
                miss += 1
        missing_by_tts[tts_name] = miss

    print(f"[compress] Found {len(jobs)} clean 4/4 WAVs on disk | missing={missing_by_tts}", flush=True)
    t0 = time.time()
    all_rows: list[dict] = []
    n_created = 0
    n_errors = 0

    with ThreadPoolExecutor(max_workers=args.workers) as ex:
        futs = [ex.submit(process_one, rec, cp) for rec, cp in jobs]
        for i, fut in enumerate(as_completed(futs), start=1):
            rows, created, err = fut.result()
            if err:
                n_errors += 1
                if n_errors <= 10:
                    print(f"[compress][ERR] {err}", flush=True)
            else:
                all_rows.extend(rows)
                if created:
                    n_created += 1
            if i % 500 == 0 or i == len(jobs):
                elapsed = time.time() - t0
                print(
                    f"[compress] {i}/{len(jobs)} ({100*i/max(1,len(jobs)):.1f}%) | "
                    f"newly_compressed={n_created} | errs={n_errors} | "
                    f"rate={i/max(1e-3,elapsed):.1f} wav/s | elapsed={elapsed/60:.1f}m",
                    flush=True,
                )

    out_csv = MANIFEST_DIR / "expanded_5codec_manifest.csv"
    df = pd.DataFrame(all_rows)
    if not df.empty:
        df = df.sort_values(["tts", "speaker_id", "base_utt", "codec"]).reset_index(drop=True)
    df.to_csv(out_csv, index=False)
    print(f"[compress] DONE: {len(all_rows)//5} clean WAVs -> {len(all_rows)} rows (5 codecs) | errs={n_errors} -> {out_csv}", flush=True)


if __name__ == "__main__":
    main()
