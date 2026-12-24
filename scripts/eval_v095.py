#!/usr/bin/env python3
"""Unified evaluation of VieTrueVoice v0.9.5 vs v0.9.4 baseline.

Protocol:
  - Threshold (EER threshold) is chosen STRICTLY on Dev (dev_v095.csv).
  - Never tunes on Test VieNeu or P4 volunteers.
  - Reports: EER, ROC-AUC, FPR, FNR, Macro F1, confusion matrix, per-codec EER,
    worst-codec EER, and per-speaker metrics.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import torch
from sklearn.metrics import confusion_matrix, f1_score, roc_auc_score
from torch.utils.data import DataLoader

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.evaluation.metrics import compute_eer
from src.models.ssl_aasist import SSLAASIST
from src.training.dataset import VieTrueVoiceDataset

MANIFEST_DIR = ROOT / "outputs_local/manifests/v095"
OUT_ROOT = ROOT / "out/v095_expanded"


def load_model(ckpt_path: str, device: str) -> SSLAASIST:
    ck = torch.load(ckpt_path, map_location="cpu", weights_only=False)
    kwargs = ck.get("model_kwargs") or {"d_graph": 64, "conv_channels": (64, 128), "n_hs": 1}
    model = SSLAASIST(**kwargs)
    model.load_state_dict(ck.get("model", ck.get("model_state_dict")))
    model.to(device).eval()
    return model


@torch.no_grad()
def score_manifest(model: SSLAASIST, df: pd.DataFrame, device: str, batch_size: int = 16, num_workers: int = 2) -> np.ndarray:
    ds = VieTrueVoiceDataset(df, audio_root=".", mode="eval", train=False, target_len=64_000)
    loader = DataLoader(ds, batch_size=batch_size, shuffle=False, num_workers=num_workers, pin_memory=(device == "cuda"))
    out = []
    for b in loader:
        with torch.autocast(device_type="cuda" if device == "cuda" else "cpu", enabled=(device == "cuda")):
            s = model.score(b["wave"].to(device))
        out.append(s.float().cpu().numpy())
    return np.concatenate(out)


def compute_full_metrics(scores: np.ndarray, labels: np.ndarray, df: pd.DataFrame, thr: float) -> dict:
    eer, eer_thr_local = compute_eer(scores, labels)
    auc = float(roc_auc_score(labels, scores)) if len(np.unique(labels)) == 2 else None
    preds = (scores >= thr).astype(int)
    cm = confusion_matrix(labels, preds, labels=[0, 1])  # [[TN(spoof->spoof), FP(spoof->bona)], [FN(bona->spoof), TP(bona->bona)]]
    tn, fp, fn, tp = (int(cm[0, 0]), int(cm[0, 1]), int(cm[1, 0]), int(cm[1, 1]))
    fpr = fp / max(1, fp + tn)  # APCER (spoof accepted as bona fide)
    fnr = fn / max(1, fn + tp)  # BPCER (bona fide rejected as spoof)
    macro_f1 = float(f1_score(labels, preds, average="macro")) if len(np.unique(labels)) == 2 else None

    per_codec = {}
    for c, idx in df.groupby("codec").groups.items():
        idx = list(idx)
        yl, sl = labels[idx], scores[idx]
        if len(np.unique(yl)) == 2:
            ceer, _ = compute_eer(sl, yl)
            per_codec[str(c)] = round(float(ceer) * 100.0, 2)
    worst_codec = max(per_codec.items(), key=lambda kv: kv[1]) if per_codec else None

    per_speaker = {}
    for spk, idx in df.groupby("speaker_id").groups.items():
        idx = list(idx)
        yl, sl, pl = labels[idx], scores[idx], preds[idx]
        entry = {
            "n": int(len(idx)),
            "mean_score": round(float(np.mean(sl)), 3),
            "acc_pct": round(100.0 * float((pl == yl).mean()), 2),
        }
        if len(np.unique(yl)) == 2:
            seer, _ = compute_eer(sl, yl)
            entry["eer_pct"] = round(float(seer) * 100.0, 2)
        per_speaker[str(spk)] = entry

    return {
        "n": int(len(labels)),
        "dev_thr": round(float(thr), 6),
        "eer_pct": round(float(eer) * 100.0, 2),
        "roc_auc": round(auc, 5) if auc is not None else None,
        "fpr_apcer_pct": round(100.0 * fpr, 2),
        "fnr_bpcer_pct": round(100.0 * fnr, 2),
        "macro_f1": round(macro_f1, 4) if macro_f1 is not None else None,
        "confusion_matrix_0spoof_1bona": [[tn, fp], [fn, tp]],
        "per_codec_eer_pct": per_codec,
        "worst_codec": {"codec": worst_codec[0], "eer_pct": worst_codec[1]} if worst_codec else None,
        "per_speaker": per_speaker,
    }


def _infer_codec_from_name(name: str) -> str:
    low = name.lower()
    if "aac_zalo" in low:
        return "aac_zalo_76k"
    if "opus_zalo" in low:
        return "opus_zalo_24k"
    if "amrnb" in low or "amr_nb" in low:
        return "amr_nb"
    if "g711" in low:
        return "g711_alaw"
    return "clean_16khz"


def build_p4_acceptance_df() -> tuple[pd.DataFrame, pd.DataFrame]:
    """Build read-only P4 acceptance DataFrames (SPK_0003..0007): (p4_all, p4_unseen_vieneu)."""
    p4_spks = ("SPK_0003", "SPK_0004", "SPK_0005", "SPK_0006", "SPK_0007")
    bona_rows, vieneu_rows, other_spoof_rows = [], [], []

    for spk in p4_spks:
        raw_d = ROOT / "data/raw" / spk
        if raw_d.exists():
            for wf in sorted(raw_d.glob("*.wav")):
                bona_rows.append({
                    "audio_path": wf.relative_to(ROOT).as_posix(),
                    "speaker_id": spk,
                    "label": "bonafide",
                    "codec": _infer_codec_from_name(wf.name),
                    "tts_generator": "",
                })
        vn_d = ROOT / "data/spoof_vieneu" / spk
        if vn_d.exists():
            for wf in sorted(vn_d.glob("*.wav")):
                vieneu_rows.append({
                    "audio_path": wf.relative_to(ROOT).as_posix(),
                    "speaker_id": spk,
                    "label": "spoof",
                    "codec": _infer_codec_from_name(wf.name),
                    "tts_generator": "VieNeu-TTS",
                })
        f5_d = ROOT / "data/spoof_f5tts" / spk
        if f5_d.exists():
            for wf in sorted(f5_d.glob("*.wav")):
                other_spoof_rows.append({
                    "audio_path": wf.relative_to(ROOT).as_posix(),
                    "speaker_id": spk,
                    "label": "spoof",
                    "codec": _infer_codec_from_name(wf.name),
                    "tts_generator": "F5-TTS",
                })

    omni_csv = ROOT / "data/manifests_zalo/unseen_omnivoice_benchmark.csv"
    if omni_csv.exists():
        odf = pd.read_csv(omni_csv, keep_default_na=False)
        for _, r in odf.iterrows():
            if str(r["speaker_id"]) in p4_spks:
                other_spoof_rows.append({
                    "audio_path": str(r["audio_path"]).replace("\\", "/"),
                    "speaker_id": str(r["speaker_id"]),
                    "label": "spoof",
                    "codec": str(r.get("codec") or _infer_codec_from_name(str(r["audio_path"]))),
                    "tts_generator": "OmniVoice_CFM",
                })

    p4_all = pd.DataFrame(bona_rows + vieneu_rows + other_spoof_rows)
    p4_unseen = pd.DataFrame(bona_rows + vieneu_rows)
    return p4_all, p4_unseen


def eval_checkpoint(
    name: str,
    ckpt_path: str,
    manifests: dict[str, Path],
    p4_dfs: dict[str, pd.DataFrame],
    device: str,
    batch_size: int,
) -> dict:
    print(f"\n=== Evaluating {name}: {ckpt_path} ===", flush=True)
    model = load_model(ckpt_path, device)
    dev_df = pd.read_csv(manifests["dev"], keep_default_na=False)
    dev_scores = score_manifest(model, dev_df, device, batch_size=batch_size)
    dev_labels = (dev_df["label"].astype(str) == "bonafide").astype(int).to_numpy()
    dev_eer, dev_thr = compute_eer(dev_scores, dev_labels)
    print(f"  [dev] EER={dev_eer*100:.2f}% | locked thr={dev_thr:.4f}", flush=True)

    res = {"checkpoint": ckpt_path, "dev_locked_thr": round(float(dev_thr), 6), "splits": {}}
    res["splits"]["dev"] = compute_full_metrics(dev_scores, dev_labels, dev_df, dev_thr)

    for sname, spath in manifests.items():
        if sname == "dev" or not spath.exists():
            continue
        sdf = pd.read_csv(spath, keep_default_na=False)
        sc = score_manifest(model, sdf, device, batch_size=batch_size)
        yl = (sdf["label"].astype(str) == "bonafide").astype(int).to_numpy()
        m = compute_full_metrics(sc, yl, sdf, dev_thr)
        res["splits"][sname] = m
        print(
            f"  [{sname}] n={m['n']} | EER={m['eer_pct']:.2f}% | AUC={m['roc_auc']} "
            f"| FPR={m['fpr_apcer_pct']:.2f}% | FNR={m['fnr_bpcer_pct']:.2f}% "
            f"| MacroF1={m['macro_f1']} | worst_codec={m['worst_codec']}",
            flush=True,
        )

    for pname, pdf in p4_dfs.items():
        if pdf.empty:
            continue
        sc = score_manifest(model, pdf, device, batch_size=batch_size)
        yl = (pdf["label"].astype(str) == "bonafide").astype(int).to_numpy()
        m = compute_full_metrics(sc, yl, pdf, dev_thr)
        res["splits"][pname] = m
        print(
            f"  [{pname}] n={m['n']} | EER={m['eer_pct']:.2f}% | AUC={m['roc_auc']} "
            f"| FPR={m['fpr_apcer_pct']:.2f}% | FNR={m['fnr_bpcer_pct']:.2f}% "
            f"| MacroF1={m['macro_f1']} | worst_codec={m['worst_codec']}",
            flush=True,
        )

    del model
    if torch.cuda.is_available():
        torch.cuda.empty_cache()
    return res


def main() -> None:
    p = argparse.ArgumentParser()
    p.add_argument("--v095-ckpt", default=None)
    p.add_argument("--candidates", nargs="*", default=None, help="name=path pairs to evaluate")
    p.add_argument("--v094-ckpt", default="out/v0.9.4/best_model.pt")
    p.add_argument("--p4-only", action="store_true")
    p.add_argument("--out-json", default=str(OUT_ROOT / "eval_comparison.json"))
    p.add_argument("--batch-size", type=int, default=16)
    p.add_argument("--device", default="cuda" if torch.cuda.is_available() else "cpu")
    args = p.parse_args()

    manifests = {"dev": MANIFEST_DIR / "dev_v095.csv"}
    if not args.p4_only:
        manifests.update({
            "test_v095_expanded": MANIFEST_DIR / "test_v095_expanded.csv",
            "test_v095_common_disjoint": MANIFEST_DIR / "test_v095_common_disjoint.csv",
            "test_v094_common_disjoint": MANIFEST_DIR / "test_v094_common_disjoint.csv",
        })
    p4_all, p4_unseen = build_p4_acceptance_df()
    p4_dfs = {"p4_all_1545": p4_all, "p4_unseen_vieneu_795": p4_unseen}

    targets: list[tuple[str, str]] = [("v094_baseline", args.v094_ckpt)]
    if args.v095_ckpt:
        targets.append(("v095_candidate", args.v095_ckpt))
    if args.candidates:
        for item in args.candidates:
            k, v = item.split("=", 1)
            targets.append((k, v))

    report = {}
    for name, ckpt in targets:
        report[name] = eval_checkpoint(name, ckpt, manifests, p4_dfs, args.device, args.batch_size)

    out_p = Path(args.out_json)
    out_p.parent.mkdir(parents=True, exist_ok=True)
    out_p.write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"\nSaved full evaluation report -> {out_p}", flush=True)


if __name__ == "__main__":
    main()
