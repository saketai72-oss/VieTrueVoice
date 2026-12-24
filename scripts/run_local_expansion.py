#!/usr/bin/env python3
"""VRAM-safe 2-phase local GPU expansion runner for RTX 3050 4GB.

Alternates per macro-batch:
  Phase 1: Load ONLY TTS model (OmniVoice bfloat16 or VieNeu) -> write temp WAVs -> unload GPU.
  Phase 2: Load ONLY MultiGateEvaluator (strict_gates=True, jump_excess<=0.18) -> keep 4/4 WAVs -> unload GPU.
Retries failed pairs up to --max-retries (seeds 100/200/300, cycling ref_idx 0/1/2).
"""

from __future__ import annotations

import argparse
import gc
import json
import os
import shutil
import sys
import time
import unicodedata
from pathlib import Path

import librosa
import numpy as np
import pandas as pd
import soundfile as sf
import torch

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
VOICESTUDIO_DIR = ROOT / "external" / "VoiceStudio"
if VOICESTUDIO_DIR.exists() and str(VOICESTUDIO_DIR) not in sys.path:
    sys.path.insert(0, str(VOICESTUDIO_DIR))

LOCAL_ROOT = ROOT / "outputs_local"
DATASETS_DIR = LOCAL_ROOT / "datasets"
STATE_DIR = LOCAL_ROOT / "state"
CLEAN_DIR = LOCAL_ROOT / "clean"


def normalize_omnivoice_text(text: str) -> str:
    """Sentence-case + trailing period for OmniVoice tokenizer only (keep raw text for Gate 1)."""
    s = unicodedata.normalize("NFC", str(text)).strip()
    if not s:
        return ""
    s_lower = s.lower()
    s_norm = s_lower[0].upper() + s_lower[1:]
    if not s_norm.endswith((".", "!", "?", "...", ":")):
        s_norm += "."
    return s_norm


def build_audio_index() -> dict[str, str]:
    idx: dict[str, str] = {}
    t0 = time.time()
    for ext in ("*.wav", "*.mp3"):
        for p in DATASETS_DIR.rglob(ext):
            idx.setdefault(p.name, str(p))
    print(f"[index] Indexed {len(idx)} files in {DATASETS_DIR} ({time.time()-t0:.1f}s)", flush=True)
    return idx


def resolve_path(raw: str, idx: dict[str, str]) -> str:
    if os.path.exists(raw):
        return raw
    name = Path(raw.replace("\\", "/")).name
    if name in idx:
        return idx[name]
    raise FileNotFoundError(f"Missing audio file for {raw} (basename={name})")


def unload_gpu(*objs) -> None:
    for o in objs:
        try:
            del o
        except Exception:
            pass
    gc.collect()
    if torch.cuda.is_available():
        torch.cuda.empty_cache()
        torch.cuda.ipc_collect()


def generate_batch_wavs(
    stage: str,
    jobs: list[dict],
    tmp_dir: Path,
    audio_idx: dict[str, str],
    omnivoice_steps: int,
    vieneu_temp: float,
) -> tuple[list[dict], int]:
    """Phase 1: Load ONLY TTS model, generate temp WAVs for jobs, unload GPU."""
    torch.cuda.reset_peak_memory_stats()
    t0 = time.time()
    results: list[dict] = []
    n_exc = 0

    omni_model = None
    vieneu_tts = None
    try:
        if stage == "omnivoice":
            from omnivoice.models.omnivoice import OmniVoice
            try:
                omni_model = OmniVoice.from_pretrained(
                    "k2-fsa/OmniVoice",
                    device_map="cuda:0",
                    dtype=torch.bfloat16,
                    local_files_only=True,
                )
            except Exception:
                omni_model = OmniVoice.from_pretrained(
                    "k2-fsa/OmniVoice",
                    device_map="cuda:0",
                    dtype=torch.bfloat16,
                )
        elif stage == "vieneu":
            from src.vitruevoice.adapters.vieneu_adapter import VieNeuAdapter
            from src.vitruevoice.base import SynthesisRequest
            vieneu_tts = VieNeuAdapter(mode="v3turbo")
        else:
            raise ValueError(f"Unsupported stage: {stage}")

        load_mem = torch.cuda.memory_allocated() / 1e9
        print(f"[{stage}][Gen] Loaded model (VRAM={load_mem:.2f} GB) for {len(jobs)} jobs", flush=True)

        for j in jobs:
            seed = j["seed"]
            r_idx = j["ref_idx"]
            ref_path = resolve_path(j["ref_paths"][r_idx], audio_idx)
            ref_text = j["ref_texts"][r_idx]
            prompt_text = j["prompt_text"]
            tmp_wav = tmp_dir / f"{j['spk_id']}__{j['base_utt']}__a{j['attempt']}.wav"

            torch.manual_seed(seed)
            np.random.seed(seed)
            torch.cuda.manual_seed_all(seed)
            try:
                if stage == "omnivoice":
                    with torch.inference_mode():
                        out = omni_model.generate(
                            text=normalize_omnivoice_text(prompt_text),
                            ref_audio=ref_path,
                            ref_text=normalize_omnivoice_text(ref_text),
                            language="vi",
                            num_step=omnivoice_steps,
                            guidance_scale=2.0,
                        )
                    raw = out[0] if isinstance(out, (list, tuple)) else out
                    if isinstance(raw, torch.Tensor):
                        raw = raw.detach().cpu().float().numpy()
                    wav = np.asarray(raw, dtype=np.float32).squeeze()
                    sr = 24000
                else:
                    req = SynthesisRequest(
                        text=prompt_text,
                        speaker_id=j["spk_id"],
                        ref_audio=ref_path,
                        seed=seed,
                        engine_preset="VieNeu-A",
                        extra_params={"ref_text": ref_text, "temperature": vieneu_temp},
                    )
                    res = vieneu_tts.synthesize(req)
                    wav = np.asarray(res.audio, dtype=np.float32)
                    if wav.ndim > 1:
                        wav = wav.mean(axis=1)
                    sr = res.sample_rate

                if wav.size == 0:
                    raise RuntimeError("Empty generated waveform")
                wav16 = librosa.resample(wav, orig_sr=sr, target_sr=16000) if sr != 16000 else wav
                sf.write(str(tmp_wav), wav16, 16000, subtype="PCM_16")
                results.append({**j, "tmp_wav": str(tmp_wav), "ref_path_resolved": ref_path, "gen_error": ""})
            except Exception as exc:
                n_exc += 1
                results.append({**j, "tmp_wav": "", "ref_path_resolved": ref_path, "gen_error": str(exc)})
    finally:
        peak_gb = torch.cuda.max_memory_allocated() / 1e9 if torch.cuda.is_available() else 0.0
        for _m in (omni_model, vieneu_tts):
            if _m is not None and hasattr(_m, "cpu"):
                try:
                    _m.cpu()
                except Exception:
                    pass
        omni_model = None
        vieneu_tts = None
        unload_gpu()
        rem_gb = torch.cuda.memory_allocated() / 1e9 if torch.cuda.is_available() else 0.0
        print(
            f"[{stage}][Gen] Done {len(jobs)} jobs in {time.time()-t0:.1f}s "
            f"(exc={n_exc}, peak VRAM={peak_gb:.2f} GB, post-free VRAM={rem_gb:.2f} GB)",
            flush=True,
        )
    return results, n_exc


def score_batch_wavs(
    stage: str,
    gen_results: list[dict],
    out_dir: Path,
    audio_idx: dict[str, str],
) -> tuple[list[dict], list[dict]]:
    """Phase 2: Load ONLY MultiGateEvaluator, score temp WAVs, keep 4/4, unload GPU."""
    import transformers.pipelines.automatic_speech_recognition as _asr_mod
    _asr_mod.is_torchcodec_available = lambda: False
    from src.vitruevoice.evaluator import MultiGateEvaluator

    torch.cuda.reset_peak_memory_stats()
    t0 = time.time()
    passed_or_final: list[dict] = []
    retry_items: list[dict] = []

    evaluator = MultiGateEvaluator(device="cuda")
    centroid_cache: dict[str, torch.Tensor | None] = {}
    try:
        for item in gen_results:
            spk_id = item["spk_id"]
            if item["gen_error"] or not item["tmp_wav"] or not os.path.exists(item["tmp_wav"]):
                item["last_error"] = item["gen_error"] or "Missing temp wav"
                item["last_qm"] = None
                retry_items.append(item)
                continue

            if spk_id not in centroid_cache:
                enr = [resolve_path(p, audio_idx) for p in item["enroll_paths"]]
                centroid_cache[spk_id] = evaluator.compute_enrollment_centroid(enr, k=4)
            centroid = centroid_cache[spk_id]

            wav16, sr = sf.read(item["tmp_wav"], dtype="float32")
            if wav16.ndim > 1:
                wav16 = wav16.mean(axis=1)
            try:
                qm = evaluator.evaluate(
                    audio=wav16,
                    sr=16000,
                    target_text=item["prompt_text"],
                    ref_audio_path=item["ref_path_resolved"],
                    engine_name=stage,
                    enrollment_centroid=centroid,
                    strict_gates=True,
                )
            except Exception as exc:
                qm = None
                item["last_error"] = str(exc)
            else:
                item["last_error"] = ""
            item["last_qm"] = qm

            if qm is not None and qm.overall_pass:
                spk_dir = out_dir / spk_id
                spk_dir.mkdir(parents=True, exist_ok=True)
                dst_wav = spk_dir / f"{item['base_utt']}_{stage}.wav"
                shutil.move(item["tmp_wav"], dst_wav)
                passed_or_final.append({
                    "speaker_id": spk_id,
                    "source": item["source"],
                    "base_utt": item["base_utt"],
                    "norm_text": item["norm_text"],
                    "tts": stage,
                    "seed": item["seed"],
                    "ref_idx": item["ref_idx"],
                    "pass_4of4": True,
                    "wav_path": str(dst_wav),
                    "wer": float(qm.clean_wer),
                    "cer": float(qm.clean_cer),
                    "ecapa_sim": float(qm.speaker_sim),
                    "g1": bool(qm.gate1_pass),
                    "g2": bool(qm.gate2_pass),
                    "g3": bool(qm.gate3_pass),
                    "g4": bool(qm.gate4_pass),
                    "dialect_score": float(qm.dialect_score),
                })
            else:
                try:
                    os.remove(item["tmp_wav"])
                except OSError:
                    pass
                retry_items.append(item)
    finally:
        peak_gb = torch.cuda.max_memory_allocated() / 1e9 if torch.cuda.is_available() else 0.0
        try:
            evaluator.asr_pipe.model.cpu()
        except Exception:
            pass
        try:
            evaluator.spk_classifier.cpu()
        except Exception:
            pass
        evaluator = None
        centroid_cache.clear()
        unload_gpu()
        rem_gb = torch.cuda.memory_allocated() / 1e9 if torch.cuda.is_available() else 0.0
        print(f"[{stage}][Eval] Done {len(gen_results)} wavs in {time.time()-t0:.1f}s (peak VRAM={peak_gb:.2f} GB, post-free VRAM={rem_gb:.2f} GB)", flush=True)

    return passed_or_final, retry_items


def run_stage(
    stage: str,
    audio_idx: dict[str, str],
    batch_size: int,
    max_retries: int,
    omnivoice_steps: int,
    vieneu_temp: float,
    limit_pairs: int,
    max_batches: int = 0,
) -> bool:
    csv_name = "pairs_test_unseen_rr.csv" if stage == "vieneu" else "pairs_train_rr.csv"
    df = pd.read_csv(LOCAL_ROOT / csv_name)
    if limit_pairs > 0:
        df = df.head(limit_pairs)

    progress_file = STATE_DIR / f"progress_{stage}.jsonl"
    done_keys: set[tuple[str, str]] = set()
    if progress_file.exists():
        for line in progress_file.read_text(encoding="utf-8").splitlines():
            if line.strip():
                rec = json.loads(line)
                done_keys.add((str(rec["speaker_id"]), str(rec["norm_text"])))

    todo_rows = []
    for _, row in df.iterrows():
        spk_id = str(row["speaker_id"])
        norm_text = str(row["norm_text"])
        if spk_id.startswith("SPK_") or (spk_id, norm_text) in done_keys:
            continue
        todo_rows.append({
            "spk_id": spk_id,
            "source": str(row["source"]),
            "base_utt": str(row["base_utt"]),
            "norm_text": norm_text,
            "prompt_text": str(row["prompt_text"]),
            "ref_paths": str(row["ref_paths"]).split("|"),
            "ref_texts": str(row["ref_texts"]).split("|||"),
            "enroll_paths": str(row["enroll_paths"]).split("|"),
        })

    print(f"[{stage}] Total={len(df)} | AlreadyDone={len(done_keys)} | Todo={len(todo_rows)}", flush=True)
    if not todo_rows:
        return True

    out_dir = CLEAN_DIR / stage
    out_dir.mkdir(parents=True, exist_ok=True)
    tmp_dir = LOCAL_ROOT / f"tmp_{stage}"
    tmp_dir.mkdir(parents=True, exist_ok=True)

    seeds = [100, 200, 300][:max_retries]
    total_pass = 0
    total_fail = 0
    total_g1 = 0
    t_stage = time.time()

    batches_done = 0
    finished_all = True
    for b_start in range(0, len(todo_rows), batch_size):
        if max_batches > 0 and batches_done >= max_batches:
            print(f"[{stage}] Reached max_batches={max_batches}. Exiting cleanly to recycle VRAM.", flush=True)
            finished_all = False
            break
        batches_done += 1
        chunk = todo_rows[b_start : b_start + batch_size]
        pending = [
            {**r, "attempt": 0, "seed": seeds[0], "ref_idx": 0}
            for r in chunk
        ]
        batch_records: list[dict] = []

        for attempt_idx in range(len(seeds)):
            if not pending:
                break
            for j in pending:
                j["attempt"] = attempt_idx
                j["seed"] = seeds[attempt_idx]
                j["ref_idx"] = attempt_idx % len(j["ref_paths"])
            gen_res, n_exc = generate_batch_wavs(
                stage, pending, tmp_dir, audio_idx, omnivoice_steps, vieneu_temp
            )
            if attempt_idx == 0 and n_exc == len(pending) and len(pending) >= 5:
                raise RuntimeError(f"[{stage}] Circuit breaker: 100% generation exceptions in batch! Sample: {gen_res[0]['gen_error']}")

            ok_recs, retry_items = score_batch_wavs(stage, gen_res, out_dir, audio_idx)
            batch_records.extend(ok_recs)

            if attempt_idx == len(seeds) - 1:
                for item in retry_items:
                    qm = item.get("last_qm")
                    batch_records.append({
                        "speaker_id": item["spk_id"],
                        "source": item["source"],
                        "base_utt": item["base_utt"],
                        "norm_text": item["norm_text"],
                        "tts": stage,
                        "pass_4of4": False,
                        "g1": bool(getattr(qm, "gate1_pass", False)),
                        "g2": bool(getattr(qm, "gate2_pass", False)),
                        "g3": bool(getattr(qm, "gate3_pass", False)),
                        "g4": bool(getattr(qm, "gate4_pass", False)),
                        "wer": float(getattr(qm, "clean_wer", 1.0)),
                        "cer": float(getattr(qm, "clean_cer", 1.0)),
                        "ecapa_sim": float(getattr(qm, "speaker_sim", 0.0)),
                        "error": item.get("last_error", "") if qm is None else (qm.error_message or ""),
                    })
                pending = []
            else:
                pending = retry_items

        with progress_file.open("a", encoding="utf-8") as f:
            f.write("\n".join(json.dumps(r, ensure_ascii=False) for r in batch_records) + "\n")
            f.flush()

        b_pass = sum(1 for r in batch_records if r.get("pass_4of4"))
        b_fail = len(batch_records) - b_pass
        b_g1 = sum(1 for r in batch_records if r.get("g1"))
        total_pass += b_pass
        total_fail += b_fail
        total_g1 += b_g1
        elapsed_m = (time.time() - t_stage) / 60.0
        rate = (total_pass + total_fail) / max(1e-3, time.time() - t_stage)
        print(
            f"[{stage}] Batch {b_start+len(chunk)}/{len(todo_rows)} | batch_pass={b_pass}/{len(batch_records)} "
            f"| total_pass={total_pass}/{total_pass+total_fail} ({100*total_pass/max(1,total_pass+total_fail):.1f}%) "
            f"| G1={100*total_g1/max(1,total_pass+total_fail):.1f}% | rate={rate:.2f} utt/s | elapsed={elapsed_m:.1f}m",
            flush=True,
        )

        # G1 sanity guard on first batch
        if b_start == 0 and len(batch_records) >= 20 and (b_g1 / len(batch_records)) < 0.15:
            raise RuntimeError(f"[{stage}] G1 circuit breaker: only {b_g1}/{len(batch_records)} passed G1 in first batch!")

    shutil.rmtree(tmp_dir, ignore_errors=True)
    write_report()
    return finished_all


def write_report() -> None:
    summary = []
    for tts_name in ("f5", "omnivoice", "vieneu"):
        pf = STATE_DIR / f"progress_{tts_name}.jsonl"
        if not pf.exists():
            summary.append({"TTS": tts_name, "Attempted": 0, "Pass_4of4": 0, "Pass_Rate_%": 0.0, "G1_Pass_%": 0.0, "G2_Pass_%": 0.0, "G3_Pass_%": 0.0, "G4_Pass_%": 0.0, "Unique_Speakers": 0, "Top_Speaker": "", "Top_Speaker_Share_%": 0.0})
            continue
        recs = [json.loads(l) for l in pf.read_text(encoding="utf-8").splitlines() if l.strip()]
        if not recs:
            continue
        df = pd.DataFrame(recs).drop_duplicates(subset=["speaker_id", "norm_text"], keep="last")
        passed = df[df["pass_4of4"] == True]
        n_df = max(1, len(df))
        if len(passed):
            vc = passed["speaker_id"].value_counts()
            top_spk, top_share, uniq_spk = str(vc.index[0]), float(vc.iloc[0] / len(passed) * 100.0), int(passed["speaker_id"].nunique())
        else:
            top_spk, top_share, uniq_spk = "", 0.0, 0
        summary.append({
            "TTS": tts_name,
            "Attempted": int(len(df)),
            "Pass_4of4": int(len(passed)),
            "Pass_Rate_%": round(len(passed) / n_df * 100.0, 2),
            "G1_Pass_%": round(float(df["g1"].fillna(False).astype(bool).sum()) / n_df * 100.0, 2),
            "G2_Pass_%": round(float(df["g2"].fillna(False).astype(bool).sum()) / n_df * 100.0, 2),
            "G3_Pass_%": round(float(df["g3"].fillna(False).astype(bool).sum()) / n_df * 100.0, 2),
            "G4_Pass_%": round(float(df["g4"].fillna(False).astype(bool).sum()) / n_df * 100.0, 2),
            "Unique_Speakers": uniq_spk,
            "Top_Speaker": top_spk,
            "Top_Speaker_Share_%": round(top_share, 2),
        })
    sdf = pd.DataFrame(summary)
    sdf.to_csv(LOCAL_ROOT / "summary_for_approval.csv", index=False)
    md = "# Bảng số lượng thực đạt 4/4 (Chờ chủ dự án duyệt)\n\n" + sdf.to_markdown(index=False) + "\n"
    (LOCAL_ROOT / "summary_for_approval.md").write_text(md, encoding="utf-8")
    print(md, flush=True)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--stage", choices=["omnivoice", "vieneu", "both", "report"], default="both")
    parser.add_argument("--batch-size", type=int, default=100)
    parser.add_argument("--max-retries", type=int, default=3)
    parser.add_argument("--omnivoice-steps", type=int, default=16)
    parser.add_argument("--vieneu-temp", type=float, default=0.60)
    parser.add_argument("--limit", type=int, default=0)
    parser.add_argument("--max-batches", type=int, default=0)
    args = parser.parse_args()

    STATE_DIR.mkdir(parents=True, exist_ok=True)
    if args.stage == "report":
        write_report()
        return

    assert torch.cuda.is_available(), "CUDA GPU required!"
    audio_idx = build_audio_index()
    if args.stage == "both":
        for st in ("vieneu", "omnivoice"):
            done = run_stage(st, audio_idx, args.batch_size, args.max_retries, args.omnivoice_steps, args.vieneu_temp, args.limit, args.max_batches)
            if not done:
                sys.exit(2)  # Exit code 2 = more batches remain, safe to recycle process
    else:
        done = run_stage(args.stage, audio_idx, args.batch_size, args.max_retries, args.omnivoice_steps, args.vieneu_temp, args.limit, args.max_batches)
        if not done:
            sys.exit(2)


if __name__ == "__main__":
    main()
