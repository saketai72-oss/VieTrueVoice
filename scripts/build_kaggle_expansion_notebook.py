"""Generate resumable Kaggle GPU background notebook for uncapped 4-gate TTS clone expansion."""

from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT_DIR = ROOT / "deploy_kaggle_expansion"
OUT_NB = OUT_DIR / "vietruevoice_kaggle_expansion.ipynb"
OUT_RUNNER = OUT_DIR / "run_stage_kaggle.py"
OUT_META = OUT_DIR / "kernel-metadata.json"

KAGGLE_USERNAME = "nguyenthanhtai1959"
STATE_DATASET_SLUG = f"{KAGGLE_USERNAME}/vietruevoice-expansion-state"
KERNEL_SLUG = f"{KAGGLE_USERNAME}/vietruevoice-expansion-runner"

RUNNER_CODE = r'''#!/usr/bin/env python3
"""VieTrueVoice Kaggle GPU Expansion Pipeline Runner (Resume-safe + 12h time budget guard).

Usage:
    python3 -u run_stage_kaggle.py <stage> [--limit N] [--flush-every 25] [--max-retries 3] [--max-hours 11.0]
Stages: f5 | omnivoice | vieneu | compress_codecs | report
"""

from __future__ import annotations

import argparse
import gc
import json
import os
import shutil
import subprocess
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd
import soundfile as sf
import torch

REPO_DIR = Path("/kaggle/working/VieTrueVoice")
if str(REPO_DIR) not in sys.path:
    sys.path.insert(0, str(REPO_DIR))

INPUT_ROOT = Path("/kaggle/input")
WORK_ROOT = Path("/kaggle/working")
STATE_DIR = WORK_ROOT / "state"
OUT_ROOT = WORK_ROOT / "outputs"


def find_state_dataset() -> Path:
    for p in INPUT_ROOT.rglob("pairs_train_rr.csv"):
        return p.parent
    raise FileNotFoundError(f"Could not locate pairs_train_rr.csv under {INPUT_ROOT}")


def build_audio_index() -> dict[str, str]:
    idx: dict[str, str] = {}
    t0 = time.time()
    for ext in ("*.wav", "*.mp3"):
        for p in INPUT_ROOT.rglob(ext):
            idx.setdefault(p.name, str(p))
    print(f"[index] Indexed {len(idx)} audio files under {INPUT_ROOT} in {time.time()-t0:.1f}s", flush=True)
    return idx


def resolve_audio_path(raw_path: str, audio_idx: dict[str, str]) -> str:
    if os.path.exists(raw_path):
        return raw_path
    name = Path(raw_path.replace("\\", "/")).name
    if name in audio_idx:
        return audio_idx[name]
    raise FileNotFoundError(f"Missing audio file for {raw_path} (basename={name})")


def ensure_dirs(seed_state_dir: Path) -> None:
    for sub in (
        STATE_DIR,
        OUT_ROOT / "clean/f5",
        OUT_ROOT / "clean/omnivoice",
        OUT_ROOT / "clean/vieneu",
        OUT_ROOT / "manifests",
    ):
        sub.mkdir(parents=True, exist_ok=True)
    # Seed progress JSONLs once from private Kaggle input dataset if not already in /kaggle/working/state
    for pf in seed_state_dir.glob("progress_*.jsonl"):
        dst = STATE_DIR / pf.name
        if not dst.exists():
            shutil.copy2(pf, dst)
            print(f"[init] Seeded {dst.name} from {pf}", flush=True)


def stage_tts(
    stage: str,
    seed_state_dir: Path,
    audio_idx: dict[str, str],
    limit_pairs: int,
    flush_every: int,
    max_retries: int,
    omnivoice_steps: int,
    vieneu_temp: float,
    max_hours: float,
    t_global_start: float,
) -> bool:
    """Returns True if stage finished all rows, False if stopped early for time budget."""
    import librosa
    from src.vitruevoice.base import SynthesisRequest
    from src.vitruevoice.evaluator import MultiGateEvaluator

    csv_name = "pairs_test_unseen_rr.csv" if stage == "vieneu" else "pairs_train_rr.csv"
    csv_path = seed_state_dir / csv_name
    pairs_df = pd.read_csv(csv_path)
    if limit_pairs and limit_pairs > 0:
        pairs_df = pairs_df.head(limit_pairs)

    progress_file = STATE_DIR / f"progress_{stage}.jsonl"
    done_keys: set[tuple[str, str]] = set()
    if progress_file.exists():
        for line in progress_file.read_text(encoding="utf-8").splitlines():
            if line.strip():
                rec = json.loads(line)
                done_keys.add((str(rec["speaker_id"]), str(rec["norm_text"])))

    print(f"[{stage}] CSV={csv_name} | Total={len(pairs_df)} | AlreadyDone={len(done_keys)}", flush=True)
    if len(done_keys) >= len(pairs_df):
        print(f"[{stage}] All pairs already completed. Skipping.", flush=True)
        return True

    evaluator = MultiGateEvaluator(device="cuda")
    out_dir = OUT_ROOT / "clean" / stage
    out_dir.mkdir(parents=True, exist_ok=True)

    tts = None
    omni_model = None
    if stage == "f5":
        from src.vitruevoice.adapters.f5_adapter import F5TTSAdapter
        tts = F5TTSAdapter(device="cuda")
        tts._ensure_loaded()
    elif stage == "vieneu":
        from src.vitruevoice.adapters.vieneu_adapter import VieNeuAdapter
        tts = VieNeuAdapter(mode="v3turbo")
    elif stage == "omnivoice":
        from omnivoice import OmniVoice
        omni_model = OmniVoice.from_pretrained("k2-fsa/OmniVoice", device_map="cuda:0")
    else:
        raise ValueError(f"Unknown TTS stage: {stage}")

    print(f"[{stage}] Loaded. GPU mem allocated={torch.cuda.memory_allocated()/1e9:.2f} GB", flush=True)

    def _normalize_omnivoice_text(text: str) -> str:
        import unicodedata
        s = unicodedata.normalize("NFC", str(text)).strip()
        if not s:
            return ""
        s_lower = s.lower()
        s_norm = s_lower[0].upper() + s_lower[1:]
        if not s_norm.endswith((".", "!", "?", "...", ":")):
            s_norm += "."
        return s_norm

    def synthesize_once(spk_id: str, ref_path: str, ref_text: str, prompt_text: str, seed: int):
        torch.manual_seed(seed)
        np.random.seed(seed)
        if torch.cuda.is_available():
            torch.cuda.manual_seed_all(seed)
        if stage == "f5":
            req = SynthesisRequest(
                text=prompt_text,
                speaker_id=spk_id,
                ref_audio=ref_path,
                seed=seed,
                engine_preset="F5",
                extra_params={"ref_text": ref_text, "nfe_step": 32},
            )
            res = tts.synthesize(req)
            return res.audio, res.sample_rate
        if stage == "vieneu":
            req = SynthesisRequest(
                text=prompt_text,
                speaker_id=spk_id,
                ref_audio=ref_path,
                seed=seed,
                engine_preset="VieNeu-A",
                extra_params={"ref_text": ref_text, "temperature": vieneu_temp},
            )
            res = tts.synthesize(req)
            return res.audio, res.sample_rate
        with torch.inference_mode():
            out = omni_model.generate(
                text=_normalize_omnivoice_text(prompt_text),
                ref_audio=ref_path,
                ref_text=_normalize_omnivoice_text(ref_text),
                language="vi",
                num_step=omnivoice_steps,
                guidance_scale=2.0,
            )
        raw = out[0] if isinstance(out, (list, tuple)) else out
        if isinstance(raw, torch.Tensor):
            raw = raw.detach().cpu().float().numpy()
        wav = np.asarray(raw, dtype=np.float32).squeeze()
        return wav, 24000

    centroid_cache: dict[str, torch.Tensor | None] = {}
    buffer_logs: list[str] = []
    seeds = [100, 200, 300][:max_retries]
    n_pass = 0
    n_fail = 0
    n_g1_pass = 0
    n_consec_exc = 0
    t_start = time.time()
    finished_all = True

    for idx, (_, row) in enumerate(pairs_df.iterrows(), start=1):
        if max_hours > 0 and (time.time() - t_global_start) >= max_hours * 3600:
            print(f"[{stage}] Reached time budget ({max_hours:.2f}h). Flushing & exiting cleanly.", flush=True)
            finished_all = False
            break

        spk_id = str(row["speaker_id"])
        norm_text = str(row["norm_text"])
        if (spk_id, norm_text) in done_keys or spk_id.startswith("SPK_"):
            continue

        ref_paths = [resolve_audio_path(p, audio_idx) for p in str(row["ref_paths"]).split("|")]
        ref_texts = str(row["ref_texts"]).split("|||")
        enroll_paths = [resolve_audio_path(p, audio_idx) for p in str(row["enroll_paths"]).split("|")]

        if spk_id not in centroid_cache:
            centroid_cache[spk_id] = evaluator.compute_enrollment_centroid(enroll_paths, k=4)
        centroid = centroid_cache[spk_id]

        passed_rec = None
        last_metrics = None
        for attempt_idx, seed in enumerate(seeds):
            r_idx = attempt_idx % len(ref_paths)
            try:
                wav, sr = synthesize_once(spk_id, ref_paths[r_idx], ref_texts[r_idx], str(row["prompt_text"]), seed)
                if wav is None or len(wav) == 0:
                    continue
                wav_np = np.asarray(wav, dtype=np.float32)
                if wav_np.ndim > 1:
                    wav_np = wav_np.mean(axis=1)
                wav16 = librosa.resample(wav_np, orig_sr=sr, target_sr=16000) if sr != 16000 else wav_np
                qm = evaluator.evaluate(
                    audio=wav16,
                    sr=16000,
                    target_text=str(row["prompt_text"]),
                    ref_audio_path=ref_paths[r_idx],
                    engine_name=stage,
                    enrollment_centroid=centroid,
                    strict_gates=True,
                )
                last_metrics = qm
                if qm.overall_pass:
                    spk_dir = out_dir / spk_id
                    spk_dir.mkdir(parents=True, exist_ok=True)
                    out_wav = spk_dir / f"{row['base_utt']}_{stage}.wav"
                    sf.write(str(out_wav), wav16, 16000, subtype="PCM_16")
                    passed_rec = {
                        "speaker_id": spk_id,
                        "source": str(row["source"]),
                        "base_utt": str(row["base_utt"]),
                        "norm_text": norm_text,
                        "tts": stage,
                        "seed": seed,
                        "ref_idx": r_idx,
                        "pass_4of4": True,
                        "wav_path": str(out_wav),
                        "wer": float(qm.clean_wer),
                        "cer": float(qm.clean_cer),
                        "ecapa_sim": float(qm.speaker_sim),
                        "g1": bool(qm.gate1_pass),
                        "g2": bool(qm.gate2_pass),
                        "g3": bool(qm.gate3_pass),
                        "g4": bool(qm.gate4_pass),
                        "dialect_score": float(qm.dialect_score),
                    }
                    break
            except Exception as exc:
                last_metrics = str(exc)

        if passed_rec is None:
            n_fail += 1
            passed_rec = {
                "speaker_id": spk_id,
                "source": str(row["source"]),
                "base_utt": str(row["base_utt"]),
                "norm_text": norm_text,
                "tts": stage,
                "pass_4of4": False,
                "g1": bool(getattr(last_metrics, "gate1_pass", False)),
                "g2": bool(getattr(last_metrics, "gate2_pass", False)),
                "g3": bool(getattr(last_metrics, "gate3_pass", False)),
                "g4": bool(getattr(last_metrics, "gate4_pass", False)),
                "wer": float(getattr(last_metrics, "clean_wer", 1.0)),
                "cer": float(getattr(last_metrics, "clean_cer", 1.0)),
                "ecapa_sim": float(getattr(last_metrics, "speaker_sim", 0.0)),
                "error": "" if hasattr(last_metrics, "overall_pass") else str(last_metrics),
            }
        else:
            n_pass += 1

        if passed_rec.get("g1"):
            n_g1_pass += 1

        if passed_rec.get("error"):
            n_consec_exc += 1
            if n_consec_exc >= 10 and n_pass == 0:
                raise RuntimeError(
                    f"[{stage}] Circuit breaker: 10 consecutive exceptions with 0 passes! "
                    f"Last error: {passed_rec['error']}"
                )
        else:
            n_consec_exc = 0

        n_session = n_pass + n_fail
        if n_session == 50 and (n_g1_pass / n_session) < 0.15:
            raise RuntimeError(
                f"[{stage}] G1 circuit breaker: only {n_g1_pass}/{n_session} passed G1 in first 50 pairs!"
            )

        buffer_logs.append(json.dumps(passed_rec, ensure_ascii=False))
        done_keys.add((spk_id, norm_text))

        if len(buffer_logs) >= flush_every:
            with progress_file.open("a", encoding="utf-8") as f:
                f.write("\n".join(buffer_logs) + "\n")
                f.flush()
            buffer_logs.clear()
            elapsed = time.time() - t_start
            print(
                f"[{stage}] Progress {idx}/{len(pairs_df)} | done_total={len(done_keys)} "
                f"| session pass={n_pass} fail={n_fail} | elapsed={elapsed/60:.1f}m "
                f"| rate={(n_pass+n_fail)/max(1e-3,elapsed):.2f} utt/s",
                flush=True,
            )

    if buffer_logs:
        with progress_file.open("a", encoding="utf-8") as f:
            f.write("\n".join(buffer_logs) + "\n")
            f.flush()

    del tts, omni_model, evaluator
    gc.collect()
    if torch.cuda.is_available():
        torch.cuda.empty_cache()

    # Bundle newly generated WAVs into a single tar for fast download (remove loose WAVs only after success)
    wav_count = sum(1 for _ in out_dir.rglob("*.wav"))
    if wav_count > 0:
        import tarfile
        tar_path = WORK_ROOT / f"outputs_{stage}.tar"
        with tarfile.open(tar_path, "w") as tf:
            tf.add(out_dir, arcname=f"outputs/clean/{stage}")
        if tar_path.exists() and tar_path.stat().st_size > 0:
            shutil.rmtree(out_dir)
            out_dir.mkdir(parents=True, exist_ok=True)
            print(f"[{stage}] Bundled {wav_count} WAVs into {tar_path} ({tar_path.stat().st_size/1e6:.1f} MB)", flush=True)

    print(f"[{stage}] EXIT finished_all={finished_all} session pass={n_pass} fail={n_fail} total_done={len(done_keys)}", flush=True)
    return finished_all


def stage_report() -> None:
    summary = []
    for tts_name in ("f5", "omnivoice", "vieneu"):
        pf = STATE_DIR / f"progress_{tts_name}.jsonl"
        if not pf.exists():
            summary.append({"TTS": tts_name, "Attempted": 0, "Pass_4of4": 0, "Pass_Rate_%": 0.0, "Unique_Speakers": 0, "Top_Speaker": "", "Top_Speaker_Share_%": 0.0})
            continue
        recs = [json.loads(l) for l in pf.read_text(encoding="utf-8").splitlines() if l.strip()]
        if not recs:
            summary.append({"TTS": tts_name, "Attempted": 0, "Pass_4of4": 0, "Pass_Rate_%": 0.0, "Unique_Speakers": 0, "Top_Speaker": "", "Top_Speaker_Share_%": 0.0})
            continue
        df = pd.DataFrame(recs).drop_duplicates(subset=["speaker_id", "norm_text"], keep="last")
        passed = df[df["pass_4of4"] == True]
        n_df = max(1, len(df))
        if len(passed):
            vc = passed["speaker_id"].value_counts()
            top_spk = str(vc.index[0])
            top_share = float(vc.iloc[0] / len(passed) * 100.0)
            uniq_spk = int(passed["speaker_id"].nunique())
        else:
            top_spk, top_share, uniq_spk = "", 0.0, 0
        summary.append({
            "TTS": tts_name,
            "Attempted": int(len(df)),
            "Pass_4of4": int(len(passed)),
            "Pass_Rate_%": round(len(passed) / n_df * 100.0, 2),
            "G1_Pass_%": round(float(df["g1"].fillna(False).astype(bool).sum()) / n_df * 100.0, 2) if "g1" in df else 0.0,
            "G2_Pass_%": round(float(df["g2"].fillna(False).astype(bool).sum()) / n_df * 100.0, 2) if "g2" in df else 0.0,
            "G3_Pass_%": round(float(df["g3"].fillna(False).astype(bool).sum()) / n_df * 100.0, 2) if "g3" in df else 0.0,
            "G4_Pass_%": round(float(df["g4"].fillna(False).astype(bool).sum()) / n_df * 100.0, 2) if "g4" in df else 0.0,
            "Unique_Speakers": uniq_spk,
            "Top_Speaker": top_spk,
            "Top_Speaker_Share_%": round(top_share, 2),
        })
    sdf = pd.DataFrame(summary)
    sdf.to_csv(OUT_ROOT / "summary_for_approval.csv", index=False)
    md = "# Bảng số lượng thực đạt 4/4 (Chờ chủ dự án duyệt)\n\n" + sdf.to_markdown(index=False) + "\n"
    (OUT_ROOT / "summary_for_approval.md").write_text(md, encoding="utf-8")
    print(md, flush=True)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("stage", choices=["f5", "omnivoice", "vieneu", "report", "auto"])
    parser.add_argument("--limit", type=int, default=0)
    parser.add_argument("--flush-every", type=int, default=25)
    parser.add_argument("--max-retries", type=int, default=3)
    parser.add_argument("--omnivoice-steps", type=int, default=32)
    parser.add_argument("--vieneu-temp", type=float, default=0.60)
    parser.add_argument("--max-hours", type=float, default=11.0)
    args = parser.parse_args()

    t_global_start = time.time()
    seed_state_dir = find_state_dataset()
    ensure_dirs(seed_state_dir)

    if args.stage == "report":
        stage_report()
        return

    audio_idx = build_audio_index()
    if args.stage == "auto":
        for st in ("f5", "omnivoice", "vieneu"):
            ok = stage_tts(
                st, seed_state_dir, audio_idx, args.limit, args.flush_every,
                args.max_retries, args.omnivoice_steps, args.vieneu_temp,
                args.max_hours, t_global_start,
            )
            if not ok:
                break
        stage_report()
    else:
        stage_tts(
            args.stage, seed_state_dir, audio_idx, args.limit, args.flush_every,
            args.max_retries, args.omnivoice_steps, args.vieneu_temp,
            args.max_hours, t_global_start,
        )
        stage_report()


if __name__ == "__main__":
    main()
'''


def _code(lines: list[str]) -> dict:
    return {
        "cell_type": "code",
        "execution_count": None,
        "metadata": {},
        "outputs": [],
        "source": [line + "\n" for line in lines],
    }


def _md(lines: list[str]) -> dict:
    return {"cell_type": "markdown", "metadata": {}, "source": [line + "\n" for line in lines]}


def build_notebook_dict() -> dict:
    cells = [
        _md([
            "# VieTrueVoice — Mở trần 4/4 cổng (Kaggle GPU • Background Run 12h)",
            "- Tự động nối tiếp từ `state/progress_*.jsonl` trên dataset riêng tư.",
            "- Nhánh mã nguồn: `codex/spoof-coverage-and-eval` (có `jump_excess <= 0.18` — commit `47a4f3f`).",
            "- Tự dừng an toàn ở `MAX_HOURS = 11.0` trước giới hạn 12h của Kaggle và nén WAV thành 1 file `.tar`.",
            "- Bảo mật: 0% tệp tình nguyện viên `SPK_xxxx`.",
        ]),
        _code([
            "import os, subprocess, sys, shutil",
            "from pathlib import Path",
            "import torch",
            "",
            "STAGE = 'omnivoice'  # 'f5' | 'omnivoice' | 'vieneu' | 'auto' | 'report'",
            "MAX_HOURS = 11.0",
            "FLUSH_EVERY = 25",
            "MAX_RETRIES = 3",
            "OMNIVOICE_STEPS = 16",
            "BRANCH = 'codex/spoof-coverage-and-eval'",
            "REPO_URL = 'https://github.com/saketai72-oss/VieTrueVoice.git'",
            "",
            "print('torch:', torch.__version__, '| cuda build:', torch.version.cuda, '| available:', torch.cuda.is_available(), flush=True)",
            "try:",
            "    smi = subprocess.run(['nvidia-smi'], capture_output=True, text=True)",
            "    print('nvidia-smi rc:', smi.returncode, '\\n', smi.stdout or smi.stderr, flush=True)",
            "except Exception as e:",
            "    print('nvidia-smi error:', e, flush=True)",
            "assert torch.cuda.is_available(), 'Please enable GPU accelerator in Kaggle Notebook settings!'",
            "print('GPU:', torch.cuda.get_device_name(0), '| VRAM:', round(torch.cuda.get_device_properties(0).total_memory/1e9, 2), 'GB', flush=True)",
            "",
            "subprocess.run(['apt-get', '-qq', 'update'], check=True)",
            "subprocess.run(['apt-get', '-qq', 'install', '-y', 'ffmpeg', 'libsndfile1'], check=True)",
            "base_pkgs = ['jiwer', 'speechbrain', 'transformers', 'librosa', 'soundfile', 'pandas', 'tqdm', 'huggingface_hub', 'tabulate']",
            "if STAGE in ('f5', 'auto'): base_pkgs.append('f5-tts')",
            "if STAGE in ('omnivoice', 'auto'): base_pkgs.append('omnivoice')",
            "subprocess.run([sys.executable, '-m', 'pip', 'install', '-q', *base_pkgs], check=True)",
            "",
            "repo_dir = Path('/kaggle/working/VieTrueVoice')",
            "if not repo_dir.exists():",
            "    subprocess.run(['git', 'clone', '--depth', '1', '-b', BRANCH, REPO_URL, str(repo_dir)], check=True)",
            "else:",
            "    subprocess.run(['git', '-C', str(repo_dir), 'pull', '--ff-only'], check=False)",
            "print('Repo HEAD:', subprocess.check_output(['git', '-C', str(repo_dir), 'rev-parse', '--short', 'HEAD'], text=True).strip(), flush=True)",
        ]),
        _code([
            "# Locate runner from attached private dataset",
            "runner_path = Path('/kaggle/working/run_stage_kaggle.py')",
            "found = list(Path('/kaggle/input').rglob('run_stage_kaggle.py'))",
            "if found:",
            "    shutil.copy2(found[0], runner_path)",
            "    print('Copied runner from:', found[0], flush=True)",
            "else:",
            "    raise FileNotFoundError('run_stage_kaggle.py not found in /kaggle/input')",
            "",
            "cmd = [",
            "    sys.executable, '-u', str(runner_path), STAGE,",
            "    '--flush-every', str(FLUSH_EVERY),",
            "    '--max-retries', str(MAX_RETRIES),",
            "    '--omnivoice-steps', str(OMNIVOICE_STEPS),",
            "    '--max-hours', str(MAX_HOURS),",
            "]",
            "print('Running:', ' '.join(cmd), flush=True)",
            "subprocess.run(cmd, check=True)",
        ]),
    ]
    return {
        "nbformat": 4,
        "nbformat_minor": 5,
        "metadata": {
            "kernelspec": {"display_name": "Python 3", "language": "python", "name": "python3"},
            "language_info": {"name": "python", "version": "3.10.0"},
        },
        "cells": cells,
    }


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    OUT_RUNNER.write_text(RUNNER_CODE, encoding="utf-8")
    OUT_NB.write_text(json.dumps(build_notebook_dict(), ensure_ascii=False, indent=2), encoding="utf-8")
    meta = {
        "id": KERNEL_SLUG,
        "title": "VieTrueVoice Expansion Runner",
        "code_file": OUT_NB.name,
        "language": "python",
        "kernel_type": "notebook",
        "is_private": True,
        "enable_gpu": True,
        "enable_tpu": False,
        "enable_internet": True,
        "machine_shape": "NvidiaTeslaT4",
        "dataset_sources": [
            "kynthesis/vivos-vietnamese-speech-corpus-for-asr",
            "tuannguyenvananh/vi-common-voice",
            STATE_DATASET_SLUG,
        ],
        "competition_sources": [],
        "kernel_sources": [],
        "model_sources": [],
    }
    OUT_META.write_text(json.dumps(meta, indent=2), encoding="utf-8")
    print(f"Generated Kaggle bundle in {OUT_DIR}")


if __name__ == "__main__":
    main()
