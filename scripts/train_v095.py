#!/usr/bin/env python3
"""VieTrueVoice v0.9.5 2-phase trainer supporting ablation configs (B_am, B_ce, A_am).

Preserves V8 hyperparameters (am_s=30.0, am_m=0.35, lr_phase1=1e-4, lr_backend=1e-5, lr_ssl=1e-6,
batch_size=8, accum_steps=2, effective_batch=16, AMP=True, NO WeightedRandomSampler).
Computes dynamic loss_weights_from_counts on the actual filtered train manifest, asserts weights
are applied to the loss criterion, and logs margin/scale/LR/weights/trainable_params/peak_VRAM.
"""

from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path

import pandas as pd
import torch
from torch.utils.data import DataLoader

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from scripts.train import validate_manifest
from src.evaluation.metrics import compute_eer
from src.models.ssl_aasist import SSLAASIST
from src.training.augment import make_rawboost
from src.training.dataset import VieTrueVoiceDataset
from src.training.losses import AMSoftmaxLoss, loss_weights_from_counts
from src.training.trainer import EarlyStopper, TrainConfig, Trainer, make_optimizer, predict

MANIFEST_DIR = ROOT / "outputs_local/manifests/v095"
OUT_ROOT = ROOT / "out/v095_expanded"
TARGET_LEN = 64_000

ABLATION_CONFIGS = {
    "B_am": {
        "train_manifest": str(MANIFEST_DIR / "train_v095_B_capped.csv"),
        "loss_type": "am_softmax",
        "am_s": 30.0,
        "am_m": 0.35,
    },
    "B_ce": {
        "train_manifest": str(MANIFEST_DIR / "train_v095_B_capped.csv"),
        "loss_type": "ce",
        "am_s": 30.0,
        "am_m": 0.0,
    },
    "A_am": {
        "train_manifest": str(MANIFEST_DIR / "train_v095_A_uncapped.csv"),
        "loss_type": "am_softmax",
        "am_s": 30.0,
        "am_m": 0.35,
    },
}


def _count_params(model: torch.nn.Module) -> tuple[int, int]:
    total = sum(p.numel() for p in model.parameters())
    trainable = sum(p.numel() for p in model.parameters() if p.requires_grad)
    return total, trainable


def run_training(args: argparse.Namespace) -> dict:
    preset = ABLATION_CONFIGS[args.config]
    train_path = Path(args.train_manifest or preset["train_manifest"])
    dev_path = Path(args.dev_manifest)
    out_dir = Path(args.out_dir or (OUT_ROOT / args.config))
    out_dir.mkdir(parents=True, exist_ok=True)

    torch.manual_seed(args.seed)
    if torch.cuda.is_available():
        torch.cuda.manual_seed_all(args.seed)

    train_df = pd.read_csv(train_path, keep_default_na=False)
    dev_df = pd.read_csv(dev_path, keep_default_na=False)
    validate_manifest(train_df, "train", allow_vieneu=False)
    validate_manifest(dev_df, "dev", allow_vieneu=False)

    n_spoof = int((train_df["label"] == "spoof").sum())
    n_bona = int((train_df["label"] == "bonafide").sum())
    clamp = (0.35, 0.65) if args.clamp_bzalo else None
    class_weights = tuple(loss_weights_from_counts(n_spoof, n_bona, clamp_range=clamp))

    cfg = TrainConfig(
        branch="B_zalo",
        phase1_epochs=args.phase1_epochs,
        phase2_epochs=args.phase2_epochs,
        lr_phase1=1e-4,
        lr_backend=1e-5,
        lr_ssl=1e-6,
        betas=(0.9, 0.98),
        weight_decay=1e-4,
        accum_steps=args.accum_steps,
        grad_clip=5.0,
        patience=args.patience,
        class_weights=class_weights,
        loss_type=preset["loss_type"],
        am_s=preset["am_s"],
        am_m=preset["am_m"],
        amp=not args.no_amp,
        out_dir=str(out_dir),
    )

    train_ds = VieTrueVoiceDataset(
        train_df, audio_root=".", mode="augmented", train=True,
        transform=make_rawboost(), target_len=TARGET_LEN, seed=args.seed,
    )
    dev_ds = VieTrueVoiceDataset(
        dev_df, audio_root=".", mode="eval", train=False, target_len=TARGET_LEN, seed=args.seed,
    )
    train_loader = DataLoader(
        train_ds, batch_size=args.batch_size, shuffle=True,
        num_workers=args.num_workers, pin_memory=(args.device == "cuda"),
    )
    dev_loader = DataLoader(
        dev_ds, batch_size=args.batch_size * 2, shuffle=False,
        num_workers=args.num_workers, pin_memory=(args.device == "cuda"),
    )

    model = SSLAASIST(d_graph=64, conv_channels=(64, 128), n_hs=1)
    init_ckpt = args.init_ckpt
    if init_ckpt:
        ck = torch.load(init_ckpt, map_location="cpu", weights_only=False)
        sd = ck.get("model", ck.get("model_state_dict"))
        model.load_state_dict(sd)
        print(f"[v095:{args.config}] Loaded warmstart weights from {init_ckpt}", flush=True)

    trainer = Trainer(model, cfg, device=args.device)
    # Explicit verification that dynamic class_weights are bound inside criterion
    assert trainer.criterion.weight is not None, "class_weights NOT bound to criterion!"
    bound_w = [round(float(x), 6) for x in trainer.criterion.weight.detach().cpu().tolist()]
    expected_w = [round(float(x), 6) for x in class_weights]
    assert bound_w == expected_w, f"Bound weights mismatch: {bound_w} vs {expected_w}"

    print(
        f"[v095:{args.config}] loss={cfg.loss_type} s={cfg.am_s} m={cfg.am_m} "
        f"| n_spoof={n_spoof} n_bona={n_bona} | class_weights={bound_w} (VERIFIED in criterion) "
        f"| sampler=RandomShuffle(NO WeightedRandomSampler) | bs={args.batch_size} accum={args.accum_steps} "
        f"eff={args.batch_size*args.accum_steps} | AMP={trainer.use_amp}",
        flush=True,
    )

    history: list[dict] = []
    phase_logs: dict[str, dict] = {}
    epoch = 0
    best_eer = float("inf")
    t_all = time.time()

    for phase, n_ep in ((1, cfg.phase1_epochs), (2, cfg.phase2_epochs)):
        if n_ep <= 0:
            continue
        if trainer.device.type == "cuda":
            torch.cuda.empty_cache()
            torch.cuda.reset_peak_memory_stats(trainer.device)

        trainer.model.freeze_ssl() if phase == 1 else trainer.model.unfreeze_ssl()
        total_params, trainable_params = _count_params(trainer.model)
        opt = make_optimizer(trainer.model, phase, cfg)
        lrs = [pg["lr"] for pg in opt.param_groups]
        stopper = EarlyStopper(cfg.patience)
        phase_best_eer = float("inf")
        phase_t0 = time.time()

        print(
            f"\n=== [v095:{args.config}] PHASE {phase} ({n_ep} ep, patience={cfg.patience}) "
            f"| trainable={trainable_params:,}/{total_params:,} | lrs={lrs} | s={cfg.am_s} m={cfg.am_m} ===",
            flush=True,
        )

        for _ in range(n_ep):
            epoch += 1
            ep_t0 = time.time()
            train_ds.set_epoch(epoch)
            tr_loss = trainer._train_epoch(train_loader, opt, phase=phase, epoch=epoch)
            if trainer.device.type == "cuda":
                torch.cuda.empty_cache()
            scores, labels, _ = predict(trainer.model, dev_loader, trainer.device)
            eer, thr = compute_eer(scores, labels)
            ep_sec = time.time() - ep_t0
            peak_vram_mb = (
                torch.cuda.max_memory_allocated(trainer.device) / (1024**2)
                if trainer.device.type == "cuda"
                else 0.0
            )
            if eer < best_eer:
                best_eer = eer
                trainer._save(phase, epoch, eer)
                print(f"   ★ New overall BEST saved -> {out_dir}/best_model.pt (dev_EER={eer:.5f}, thr={thr:.4f})", flush=True)
            if eer < phase_best_eer:
                phase_best_eer = eer
                trainer._save(phase, epoch, eer, destination=out_dir / f"best_phase{phase}.pt")
            stopper.step(eer)
            rec = {
                "phase": phase,
                "epoch": epoch,
                "train_loss": round(float(tr_loss), 6),
                "dev_eer": round(float(eer), 6),
                "dev_thr": round(float(thr), 6),
                "lrs": lrs,
                "am_s": cfg.am_s,
                "am_m": cfg.am_m,
                "class_weights": bound_w,
                "trainable_params": trainable_params,
                "total_params": total_params,
                "peak_vram_mb": round(float(peak_vram_mb), 1),
                "elapsed_s": round(float(ep_sec), 1),
            }
            history.append(rec)
            (out_dir / "history.json").write_text(json.dumps(history, indent=2), encoding="utf-8")
            print(
                f"[P{phase} Ep {epoch}] loss={tr_loss:.4f} dev_EER={eer:.5f} thr={thr:.4f} "
                f"| peak_VRAM={peak_vram_mb:.0f}MB | elapsed={ep_sec/60:.1f}m",
                flush=True,
            )
            if stopper.should_stop:
                print(f"[P{phase}] Early stopping triggered at epoch {epoch}.", flush=True)
                break

        peak_phase_mb = (
            torch.cuda.max_memory_allocated(trainer.device) / (1024**2)
            if trainer.device.type == "cuda"
            else 0.0
        )
        phase_logs[f"phase{phase}"] = {
            "best_dev_eer": round(float(phase_best_eer), 6),
            "trainable_params": trainable_params,
            "total_params": total_params,
            "lrs": lrs,
            "am_s": cfg.am_s,
            "am_m": cfg.am_m,
            "class_weights": bound_w,
            "peak_vram_mb": round(float(peak_phase_mb), 1),
            "elapsed_min": round((time.time() - phase_t0) / 60.0, 2),
        }

    summary = {
        "config_name": args.config,
        "train_manifest": str(train_path),
        "dev_manifest": str(dev_path),
        "init_ckpt": init_ckpt,
        "seed": args.seed,
        "loss_type": cfg.loss_type,
        "am_s": cfg.am_s,
        "am_m": cfg.am_m,
        "n_spoof": n_spoof,
        "n_bonafide": n_bona,
        "class_weights": bound_w,
        "amp": trainer.use_amp,
        "batch_size": args.batch_size,
        "accum_steps": args.accum_steps,
        "effective_batch_size": args.batch_size * args.accum_steps,
        "best_dev_eer": round(float(best_eer), 6),
        "total_elapsed_min": round((time.time() - t_all) / 60.0, 2),
        "phases": phase_logs,
        "history": history,
    }
    (out_dir / "run_summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print(f"\n[v095:{args.config}] DONE! best_dev_EER={best_eer:.5f} | total={summary['total_elapsed_min']:.1f}m -> {out_dir}", flush=True)
    return summary


def main() -> None:
    p = argparse.ArgumentParser()
    p.add_argument("--config", choices=list(ABLATION_CONFIGS.keys()), default="B_am")
    p.add_argument("--train-manifest", default=None)
    p.add_argument("--dev-manifest", default=str(MANIFEST_DIR / "dev_v095.csv"))
    p.add_argument("--init-ckpt", default="out/v0.9.4/best_model.pt")
    p.add_argument("--out-dir", default=None)
    p.add_argument("--batch-size", type=int, default=8)
    p.add_argument("--accum-steps", type=int, default=2)
    p.add_argument("--phase1-epochs", type=int, default=2)
    p.add_argument("--phase2-epochs", type=int, default=5)
    p.add_argument("--patience", type=int, default=2)
    p.add_argument("--num-workers", type=int, default=2)
    p.add_argument("--seed", type=int, default=42)
    p.add_argument("--clamp-bzalo", action="store_true")
    p.add_argument("--no-amp", action="store_true")
    p.add_argument("--device", default="cuda" if torch.cuda.is_available() else "cpu")
    args = p.parse_args()
    run_training(args)


if __name__ == "__main__":
    main()
