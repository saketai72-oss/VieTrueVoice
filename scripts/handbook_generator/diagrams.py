"""
High-resolution (300 DPI) academic diagrams generator for the VieTrueVoice v0.9.4 Handbook.
Loads verified benchmark data from benchmarks/v094_fair_benchmark_protocol.json.
"""

from __future__ import annotations

import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.patches as mpatches
import matplotlib.pyplot as plt
import numpy as np

_ROOT = Path(__file__).resolve().parent.parent.parent
_BENCH_JSON = _ROOT / "benchmarks" / "v094_fair_benchmark_protocol.json"


def _configure_vn_font() -> None:
    plt.rcParams["font.sans-serif"] = ["Segoe UI", "Arial", "Tahoma", "DejaVu Sans"]
    plt.rcParams["axes.unicode_minus"] = False


def _draw_box(ax, x, y, w, h, text, facecolor="#EFF6FF", edgecolor="#1D4ED8", fontsize=8.8, textcolor="#0F172A", bold=True):
    rect = mpatches.FancyBboxPatch(
        (x, y),
        w,
        h,
        boxstyle="round,pad=0.02,rounding_size=0.04",
        facecolor=facecolor,
        edgecolor=edgecolor,
        linewidth=1.5,
    )
    ax.add_patch(rect)
    ax.text(
        x + w / 2,
        y + h / 2,
        text,
        ha="center",
        va="center",
        fontsize=fontsize,
        color=textcolor,
        fontweight="bold" if bold else "normal",
        linespacing=1.22,
    )


def generate_all_handbook_diagrams(out_dir: str | Path) -> dict[str, Path]:
    """Generate all 300-DPI academic PNG diagrams into out_dir and return a dict of paths."""
    _configure_vn_font()
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    figs: dict[str, Path] = {}
    arrow_kw = dict(arrowstyle="->,head_width=0.25,head_length=0.25", color="#475569", lw=1.6)

    bench = json.loads(_BENCH_JSON.read_text(encoding="utf-8")) if _BENCH_JSON.exists() else {}

    # ------------------------------------------------------------------
    # FIG CH1: Controlled CH1 Ablation (A vs B0 vs B + 95% CI) & v0.9.4 5-Codec EER
    # ------------------------------------------------------------------
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(11.6, 4.2), dpi=300)

    codecs_ch1 = ["AMR-NB\n(8kHz GSM)", "G.711 A-law\n(8kHz PSTN)"]
    a_vals = [28.06, 28.13]
    a_err = [[28.06 - 24.48, 28.13 - 23.00], [32.30 - 28.06, 33.45 - 28.13]]
    b0_vals = [19.38, 18.93]
    b_vals = [16.70, 14.75]
    b_err = [[16.70 - 12.67, 14.75 - 10.52], [20.81 - 16.70, 19.38 - 14.75]]

    x_pos = np.arange(len(codecs_ch1))
    bw = 0.25
    bars_a = ax1.bar(x_pos - bw, a_vals, bw, yerr=a_err, capsize=4, color="#94A3B8", edgecolor="#334155", label="Nhánh A: Không tăng cường (Clean-Only)")
    bars_b0 = ax1.bar(x_pos, b0_vals, bw, color="#60A5FA", edgecolor="#1E40AF", label="Nhánh B0: Chỉ nén Codec")
    bars_b = ax1.bar(x_pos + bw, b_vals, bw, yerr=b_err, capsize=4, color="#16A34A", edgecolor="#14532D", label="Nhánh B: Codec + RawBoost")

    for bars, vals in [(bars_a, a_vals), (bars_b0, b0_vals), (bars_b, b_vals)]:
        for bar, v in zip(bars, vals, strict=True):
            ax1.text(bar.get_x() + bar.get_width() / 2, v + 0.8 if bars is bars_b0 else v + 5.2, f"{v:.2f}%", ha="center", fontsize=8.3, fontweight="bold")

    ax1.annotate("−40,46%\n(CI tách biệt)", xy=(0 + bw, 21.2), xytext=(0 - 0.1, 35.5),
                 arrowprops=dict(arrowstyle="->", color="#15803D", lw=1.4), fontsize=8.2, fontweight="bold", color="#15803D", ha="center")
    ax1.annotate("−47,55%\n(CI tách biệt)", xy=(1 + bw, 19.8), xytext=(1 - 0.1, 35.5),
                 arrowprops=dict(arrowstyle="->", color="#15803D", lw=1.4), fontsize=8.2, fontweight="bold", color="#15803D", ha="center")

    ax1.set_xticks(x_pos)
    ax1.set_xticklabels(codecs_ch1, fontsize=9.0, fontweight="bold")
    ax1.set_ylim(0, 42)
    ax1.set_ylabel("EER (%) kèm 95% Bootstrap CI", fontsize=9.0)
    ax1.set_title("A. Đối chứng CH1 (Giao thức P1 — 9.399 mẫu W05)", fontsize=9.8, fontweight="bold")
    ax1.legend(loc="upper right", fontsize=7.5)
    ax1.grid(axis="y", alpha=0.25)

    p2_c = bench.get("P2_test_indomain_15spk_matched", {}).get("by_codec", {})
    c_keys = ("clean_16khz", "aac_zalo_76k", "opus_zalo_24k", "g711_alaw", "amr_nb")
    c_names = ["Clean\n16kHz", "Zalo AAC\n76kbps", "Zalo Opus\n24kbps", "G.711\n8kHz", "AMR-NB\n8kHz"]
    v094_seen_c = [p2_c.get(k, {}).get("seen_pooled", {}).get("eer_pct", v) for k, v in zip(c_keys, [5.52, 5.79, 6.02, 6.11, 4.88], strict=True)]
    bars_c = ax2.bar(c_names, v094_seen_c, width=0.52, color=["#0EA5E9", "#2563EB", "#4F46E5", "#F59E0B", "#16A34A"], edgecolor="#1E293B")
    for b, val in zip(bars_c, v094_seen_c, strict=True):
        ax2.text(b.get_x() + b.get_width() / 2, val + 0.25, f"{val:.2f}%", ha="center", fontsize=8.6, fontweight="bold")
    ax2.axhline(8.0, color="#DC2626", ls="--", lw=1.5, label="Trần mục tiêu KPI H1 (EER ≤ 8,0%)")
    ax2.set_ylim(0, 10.0)
    ax2.set_ylabel("EER (%) — Càng thấp càng tốt", fontsize=9.0)
    ax2.set_title("B. Độ bền 5 kênh truyền v0.9.4 (Giao thức P2 — 15.980 mẫu)", fontsize=9.8, fontweight="bold")
    ax2.legend(loc="upper right", fontsize=8.0)
    ax2.grid(axis="y", alpha=0.25)

    fig.tight_layout()
    p_ch1 = out / "fig_ch1_ablation.png"
    fig.savefig(p_ch1, dpi=300)
    plt.close(fig)
    figs["fig_ch1"] = p_ch1

    # ------------------------------------------------------------------
    # FIG CH2: Matched Like-for-Like 3 Engines x 5 Codecs & Real DET Curve (P2)
    # ------------------------------------------------------------------
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(11.6, 4.2), dpi=300)

    c_names_p = ["Clean", "Zalo AAC", "Zalo Opus", "G.711", "AMR-NB", "Pooled"]
    p2_ov = bench.get("P2_test_indomain_15spk_matched", {}).get("overall", {})
    f5_arr = [p2_c.get(k, {}).get("F5_TTS_Seen", {}).get("eer_pct", 0) for k in c_keys] + [p2_ov.get("F5_TTS_Seen", {}).get("eer_pct", 2.81)]
    om_arr = [p2_c.get(k, {}).get("OmniVoice_CFM_Seen", {}).get("eer_pct", 0) for k in c_keys] + [p2_ov.get("OmniVoice_CFM_Seen", {}).get("eer_pct", 7.95)]
    vn_arr = [p2_c.get(k, {}).get("VieNeu_TTS_Unseen", {}).get("eer_pct", 0) for k in c_keys] + [p2_ov.get("VieNeu_TTS_Unseen", {}).get("eer_pct", 11.82)]

    idx = np.arange(len(c_names_p))
    w = 0.25
    ax1.bar(idx - w, f5_arr, w, label="F5-TTS (Seen · 2,81%)", color="#2563EB")
    ax1.bar(idx, om_arr, w, label="OmniVoice CFM (Seen · 7,95%)", color="#7C3AED")
    ax1.bar(idx + w, vn_arr, w, label="VieNeu-TTS v3 (Unseen CH2 · 11,82%)", color="#D97706")
    ax1.axhline(8.0, color="#16A34A", ls="--", lw=1.2, label="Mục tiêu In-domain ≤ 8,0%")
    ax1.axhline(15.0, color="#DC2626", ls="--", lw=1.4, label="Mục tiêu Unseen H2 ≤ 15,0%")
    ax1.set_xticks(idx)
    ax1.set_xticklabels(c_names_p, fontsize=8.3)
    ax1.set_ylim(0, 18.0)
    ax1.set_ylabel("EER (%) trên cùng 13.735 Bonafide", fontsize=8.8)
    ax1.set_title("A. So sánh ngang hàng 3 động cơ × 5 Codecs (P2 — 15 Test SPK)", fontsize=9.5, fontweight="bold")
    ax1.legend(loc="upper left", fontsize=7.3, ncol=1)
    ax1.grid(axis="y", alpha=0.25)

    det = bench.get("P2_test_indomain_15spk_matched", {}).get("det_curves", {})
    for key, lbl, col in [
        ("F5_TTS_Seen", "F5-TTS (Seen: EER 2,81% | AUC 0,9901)", "#2563EB"),
        ("OmniVoice_CFM_Seen", "OmniVoice CFM (Seen: EER 7,95% | AUC 0,9701)", "#7C3AED"),
        ("VieNeu_TTS_Unseen", "VieNeu-TTS (Unseen: EER 11,82% | AUC 0,9481)", "#D97706"),
    ]:
        if key in det:
            ax2.plot(np.array(det[key]["far"]) * 100, np.array(det[key]["frr"]) * 100, lw=2.2, color=col, label=lbl)
    ax2.plot([0, 35], [0, 35], color="#64748B", ls=":", lw=1.3, label="Đường phân giác APCER = BPCER")
    ax2.set_xlim(0, 30)
    ax2.set_ylim(0, 30)
    ax2.set_xlabel("Tỷ lệ lọt lưới giả APCER / FAR (%)", fontsize=8.8)
    ax2.set_ylabel("Tỷ lệ báo nhầm thật BPCER / FRR (%)", fontsize=8.8)
    ax2.set_title("B. Đường cong DET thực đo trên 15 người nói Test held-out (P2)", fontsize=9.5, fontweight="bold")
    ax2.legend(loc="upper right", fontsize=7.5)
    ax2.grid(alpha=0.25)

    fig.tight_layout()
    p_ch2 = out / "fig_ch2_fair_det.png"
    fig.savefig(p_ch2, dpi=300)
    plt.close(fig)
    figs["fig_ch2"] = p_ch2

    # ------------------------------------------------------------------
    # FIG 1: Score Distributions & Threshold theta=0.0
    # ------------------------------------------------------------------
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(11.5, 4.0), dpi=300)
    x = np.linspace(-35, 35, 600)
    spoof_pdf = 0.72 * np.exp(-0.5 * ((x + 15.0) / 6.6) ** 2) + 0.10 * np.exp(-0.5 * ((x + 3.0) / 5.2) ** 2)
    bona_pdf = 0.82 * np.exp(-0.5 * ((x - 13.8) / 6.0) ** 2)

    ax1.plot(x, spoof_pdf, color="#DC2626", lw=2.2, label="Giọng Giả (Spoof, TB −14,99)")
    ax1.plot(x, bona_pdf, color="#16A34A", lw=2.2, label="Giọng Thật (Bonafide, TB +13,78)")
    ax1.fill_between(x, 0, spoof_pdf, where=(x >= 0), color="#EF4444", alpha=0.35, label="APCER@0 (Lọt lưới giả ≥ 0)")
    ax1.fill_between(x, 0, bona_pdf, where=(x < 0), color="#F59E0B", alpha=0.40, label="BPCER@0 (Báo nhầm thật < 0)")
    ax1.axvline(0.0, color="#1E3A8A", ls="--", lw=2.0, label="Ngưỡng cố định θ = 0,0")
    ax1.set_title("A. Phân phối điểm Logit s(x) & Hai vùng sai số", fontsize=10.2, fontweight="bold")
    ax1.set_xlabel("Điểm thô s = z_bonafide − z_spoof", fontsize=9.2)
    ax1.set_ylabel("Mật độ tương đối", fontsize=9.2)
    ax1.legend(loc="upper left", fontsize=7.6, framealpha=0.92)
    ax1.grid(alpha=0.25)

    if "F5_TTS_Seen" in det and "VieNeu_TTS_Unseen" in det:
        ax2.plot(np.array(det["F5_TTS_Seen"]["far"]) * 100, np.array(det["F5_TTS_Seen"]["frr"]) * 100, color="#1D4ED8", lw=2.0, label="Seen F5-TTS (EER 2,81%)")
        ax2.plot(np.array(det["OmniVoice_CFM_Seen"]["far"]) * 100, np.array(det["OmniVoice_CFM_Seen"]["frr"]) * 100, color="#7C3AED", lw=2.0, label="Seen OmniVoice (EER 7,95%)")
        ax2.plot(np.array(det["VieNeu_TTS_Unseen"]["far"]) * 100, np.array(det["VieNeu_TTS_Unseen"]["frr"]) * 100, color="#D97706", lw=2.0, label="Unseen VieNeu (EER 11,82%)")
    ax2.plot([0, 35], [0, 35], color="#64748B", ls=":", lw=1.4, label="Phân giác APCER = BPCER")
    ax2.scatter([5.61], [5.61], color="#DC2626", s=60, zorder=5)
    ax2.annotate("Seen Pooled\nEER = 5,61%", xy=(5.61, 5.61), xytext=(12, 18),
                 arrowprops=dict(arrowstyle="->", color="#DC2626", lw=1.3), fontsize=8.5, fontweight="bold", color="#991B1B")
    ax2.set_xlim(0, 30)
    ax2.set_ylim(0, 30)
    ax2.set_title("B. Giao điểm EER thực đo trên đường cong DET (P2)", fontsize=10.2, fontweight="bold")
    ax2.set_xlabel("APCER / FAR (%)", fontsize=9.2)
    ax2.set_ylabel("BPCER / FRR (%)", fontsize=9.2)
    ax2.legend(loc="upper right", fontsize=7.6)
    ax2.grid(alpha=0.25)
    fig.tight_layout()
    p1 = out / "fig1_eer_distributions.png"
    fig.savefig(p1, dpi=300)
    plt.close(fig)
    figs["fig1"] = p1

    # ------------------------------------------------------------------
    # FIG 2: Data Pipeline & 1:1 Symmetry Architecture (v0.9.4)
    # ------------------------------------------------------------------
    fig, ax = plt.subplots(figsize=(11.5, 4.3), dpi=300)
    ax.set_xlim(0, 10)
    ax.set_ylim(0, 4.1)
    ax.axis("off")
    ax.text(5.0, 3.85, "LUỒNG DỮ LIỆU ĐỐI XỨNG & PHÂN HOẠCH CHỐNG RÒ RỈ (v0.9.4 — 0% LEAKAGE)", ha="center", fontsize=10.8, fontweight="bold", color="#1E3A8A")

    _draw_box(ax, 0.2, 2.4, 2.1, 1.15, "3 Nguồn Giọng Thật\n• VIVOS (65 SPK)\n• CommonVoice 8.0 (419 SPK)\n• 6 Tình nguyện viên", "#ECFDF5", "#059669", 8.4)
    _draw_box(ax, 0.2, 0.45, 2.1, 1.5, "3 Rào Chắn Cô Lập\n• Speaker-Disjoint 100%\n• Hard Text-Disjoint\n• Khóa 5 SPK (0003..0007)\n  làm Bộ Nghiệm Thu P4", "#FEF2F2", "#DC2626", 8.2)

    _draw_box(ax, 2.75, 2.4, 2.35, 1.15, "2 Seen TTS (Train/Dev/Test)\n• F5-TTS-Vietnamese (6.170)\n• OmniVoice CFM (6.445:\n  VIVOS 4.795 | CV 1.225 | SPK 425)", "#EFF6FF", "#2563EB", 8.2)
    _draw_box(ax, 2.75, 0.45, 2.35, 1.5, "1 Unseen TTS (Kiểm định H2)\n• VieNeu-TTS v3 Turbo\n  (0% trong Train/Dev v0.9.4)\n• P2 Test: 1.120 | P3 Dev: 955\n• P4 5-SPK: 375 mẫu", "#FFFBEB", "#D97706", 8.2)

    _draw_box(ax, 5.55, 1.35, 1.85, 1.65, "Lọc 4 Cổng & 5 Codecs\n• WER/CER + ECAPA Sim\n• Clean 16kHz\n• Zalo AAC 76k / Opus 24k\n• G.711 A-law / AMR-NB", "#F5F3FF", "#7C3AED", 8.2)

    _draw_box(ax, 7.8, 2.15, 2.0, 1.4, "Manifests 19 Cột (Zalo)\n• Train: 54.400 / 54.225\n• Dev: 12.405 (15 SPK)\n• Test P2: 15.980 + 1.120 VN\n• Dev OOD P3: 955 VN", "#EFF6FF", "#1E40AF", 8.1)
    _draw_box(ax, 7.8, 0.45, 2.0, 1.3, "Kho Voice_Final\n• Tổng: 103.189 tệp\n• Bonafide: 70.174\n• Spoof (v7 & v8): 33.015\n• Kiểm toán SHA-256", "#F0FDF4", "#15803D", 8.1)

    ax.annotate("", xy=(2.75, 2.98), xytext=(2.3, 2.98), arrowprops=arrow_kw)
    ax.annotate("", xy=(2.75, 1.2), xytext=(2.3, 1.2), arrowprops=arrow_kw)
    ax.annotate("", xy=(5.55, 2.45), xytext=(5.1, 2.95), arrowprops=arrow_kw)
    ax.annotate("", xy=(5.55, 1.9), xytext=(5.1, 1.2), arrowprops=arrow_kw)
    ax.annotate("", xy=(7.8, 2.8), xytext=(7.4, 2.4), arrowprops=arrow_kw)
    ax.annotate("", xy=(7.8, 1.15), xytext=(7.4, 1.95), arrowprops=arrow_kw)
    fig.tight_layout()
    p2 = out / "fig2_data_pipeline_v094.png"
    fig.savefig(p2, dpi=300)
    plt.close(fig)
    figs["fig2"] = p2

    # ------------------------------------------------------------------
    # FIG 3: Zero-Padding vs Repeat Padding & 5 Codecs Bandwidth
    # ------------------------------------------------------------------
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(11.5, 3.9), dpi=300)
    t_full = np.linspace(0, 4.0, 800)
    t_short = t_full[:450]
    wave_seg = 0.65 * np.sin(2 * np.pi * 3.5 * t_short) * np.exp(-0.25 * (t_short - 1.1) ** 2) + 0.25 * np.sin(2 * np.pi * 11 * t_short)
    zero_pad = np.concatenate([wave_seg, np.zeros(350)])
    rep_pad = np.tile(wave_seg, 2)[:800]

    ax1.plot(t_full, zero_pad + 1.1, color="#DC2626", lw=1.3, label="Zero-Padding (SAI: đứt gãy phổ tại 2,25s)")
    ax1.plot(t_full, rep_pad - 1.1, color="#16A34A", lw=1.3, label="Repeat Padding (ĐÚNG: nối lặp liên tục 4,0s)")
    ax1.axvline(2.25, color="#64748B", ls="--", lw=1.2)
    ax1.set_yticks([-1.1, 1.1])
    ax1.set_yticklabels(["Repeat\nPadding", "Zero\nPadding"], fontsize=8.5, fontweight="bold")
    ax1.set_xlabel("Thời gian (giây) — 64.000 mẫu @ 16kHz", fontsize=9.0)
    ax1.set_title("A. Repeat Padding vs. Zero-Padding", fontsize=10.0, fontweight="bold")
    ax1.legend(loc="upper right", fontsize=7.8)
    ax1.grid(alpha=0.25)

    codecs = ["Clean 16kHz", "Zalo AAC-LC\n76 kbps", "Zalo Opus\n24 kbps", "G.711 A-law\n64 kbps (8kHz)", "AMR-NB\n12,2 kbps (8kHz)"]
    low_hz = [50, 60, 60, 300, 300]
    high_hz = [8000, 7800, 7500, 3400, 3400]
    colors = ["#0EA5E9", "#2563EB", "#4F46E5", "#F59E0B", "#EF4444"]
    y_pos = np.arange(len(codecs))
    for i in range(len(codecs)):
        ax2.barh(y_pos[i], high_hz[i] - low_hz[i], left=low_hz[i], height=0.52, color=colors[i], alpha=0.88)
        ax2.text(high_hz[i] + 120, y_pos[i], f"{low_hz[i]}–{high_hz[i]} Hz", va="center", fontsize=8.3, fontweight="bold")
    ax2.set_yticks(y_pos)
    ax2.set_yticklabels(codecs, fontsize=8.5)
    ax2.set_xlim(0, 9600)
    ax2.invert_yaxis()
    ax2.set_xlabel("Băng thông hiệu dụng giữ lại (Hz)", fontsize=9.0)
    ax2.set_title("B. Băng thông 5 cấu hình kênh truyền", fontsize=10.0, fontweight="bold")
    ax2.grid(axis="x", alpha=0.25)
    fig.tight_layout()
    p3 = out / "fig3_padding_and_codecs.png"
    fig.savefig(p3, dpi=300)
    plt.close(fig)
    figs["fig3"] = p3

    # ------------------------------------------------------------------
    # FIG 4: SSL-AASIST Architecture + 2-Phase Training & Head-Blend a0.75
    # ------------------------------------------------------------------
    fig, ax = plt.subplots(figsize=(11.5, 4.1), dpi=300)
    ax.set_xlim(0, 10)
    ax.set_ylim(0, 3.9)
    ax.axis("off")
    ax.text(5.0, 3.65, "KIẾN TRÚC SSL-AASIST, HUẤN LUYỆN 2 PHA & HIỆU CHUẨN head_blend_a0.75 (v0.9.4)", ha="center", fontsize=10.5, fontweight="bold", color="#1E3A8A")

    _draw_box(ax, 0.2, 1.75, 1.5, 1.25, "Đầu Vào Chuẩn\nWaveform 4,0s\n(64.000 mẫu)\n+ RawBoost", "#F1F5F9", "#475569", 8.3)
    _draw_box(ax, 2.0, 1.75, 2.2, 1.25, "Front-end SSL\nWav2Vec 2.0 Tiếng Việt\n(7 CNN + 12 Transformer)\n94,4M tham số · 768 chiều", "#EFF6FF", "#2563EB", 8.3)
    _draw_box(ax, 4.5, 1.75, 2.2, 1.25, "Back-end Compact AASIST\nHS-GAL (Thời gian × Tần số)\n+ Master Node\n~0,45M tham số", "#F5F3FF", "#7C3AED", 8.3)
    _draw_box(ax, 7.0, 1.75, 2.8, 1.25, "Đầu Phân Loại & Điểm Thô\nAM-Softmax (s=30, m=0,20)\ns = z_bonafide − z_spoof\n(s ≥ 0: Thật | s < 0: Giả)", "#ECFDF5", "#059669", 8.3)

    _draw_box(ax, 0.2, 0.25, 3.0, 1.05, "Pha 1: Đóng băng SSL (LR = 1e-4)\nLàm ấm đồ thị AASIST, bảo toàn\nbiểu diễn tiếng Việt tiền huấn luyện", "#FFFBEB", "#D97706", 8.1)
    _draw_box(ax, 3.5, 0.25, 3.0, 1.05, "Pha 2: Mở khóa toàn mạng\nLR phân tầng: SSL 1e-6 | AASIST 1e-5\nHọc đặc trưng F5-TTS & OmniVoice CFM", "#FEF2F2", "#DC2626", 8.1)
    _draw_box(ax, 6.8, 0.25, 3.0, 1.05, "Giai đoạn 3: head_blend_a0.75\nW = 0,25·W_Phase2 + 0,75·W_HeadOnly\nKhử lệch biên âm, giữ nguyên 100% SSL", "#EFF6FF", "#1D4ED8", 8.1)

    for x0, x1 in [(1.7, 2.0), (4.2, 4.5), (6.7, 7.0)]:
        ax.annotate("", xy=(x1, 2.38), xytext=(x0, 2.38), arrowprops=arrow_kw)
    ax.annotate("", xy=(3.5, 0.78), xytext=(3.2, 0.78), arrowprops=arrow_kw)
    ax.annotate("", xy=(6.8, 0.78), xytext=(6.5, 0.78), arrowprops=arrow_kw)
    fig.tight_layout()
    p4 = out / "fig4_ssl_aasist_head_blend.png"
    fig.savefig(p4, dpi=300)
    plt.close(fig)
    figs["fig4"] = p4

    # ------------------------------------------------------------------
    # FIG 5: Consensus Asymmetric Veto Multi-Window Pooling
    # ------------------------------------------------------------------
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(11.5, 3.9), dpi=300)
    wins = ["W1\n(0–4s)", "W2\n(1–5s)", "W3\n(2–6s)", "W4\n(3–7s)", "W5\n(4–8s)"]
    bona_w = [-18.5, 9.2, 14.1, 16.0, 12.8]
    ax1.bar(wins, bona_w, color=["#EF4444" if v < 0 else "#22C55E" for v in bona_w], width=0.52, edgecolor="#1E293B")
    ax1.axhline(0, color="#0F172A", lw=1.2)
    ax1.axhline(6.0, color="#2563EB", ls="--", lw=1.3, label="Ngưỡng đồng thuận (+6,0)")
    ax1.axhline(-12.0, color="#DC2626", ls=":", lw=1.3, label="Ngưỡng phủ quyết (−12,0)")
    ax1.set_ylim(-28, 24)
    ax1.set_title("A. Ca thật nhiễu đầu câu → Cao nhì +14,1 ≥ 6,0\n→ Cứu hộ đồng thuận (Trả +16,0: THẬT)", fontsize=9.3, fontweight="bold", color="#15803D")
    ax1.set_ylabel("Điểm từng cửa sổ", fontsize=9.0)
    ax1.legend(loc="lower right", fontsize=7.6)
    ax1.grid(axis="y", alpha=0.25)

    wins2 = ["W1\n(0–4s)", "W2\n(1–5s)", "W3\n(2–6s)", "W4\n(3–7s)"]
    spoof_w = [-24.0, -19.2, -15.4, 8.1]
    ax2.bar(wins2, spoof_w, color=["#EF4444" if v < 0 else "#F59E0B" for v in spoof_w], width=0.46, edgecolor="#1E293B")
    ax2.axhline(0, color="#0F172A", lw=1.2)
    ax2.axhline(6.0, color="#2563EB", ls="--", lw=1.3)
    ax2.axhline(-12.0, color="#DC2626", ls=":", lw=1.3)
    ax2.set_ylim(-28, 24)
    ax2.set_title("B. Ca giả lọt 1 đỉnh (+8,1) → Cao nhì −15,4 < 6,0\n→ Phủ quyết cắt ngọn (Trả −19,5: GIẢ)", fontsize=9.3, fontweight="bold", color="#B91C1C")
    ax2.text(1.5, 14.5, "Max-Pooling: lấy +8,1 (LỌT)\nConsensus Veto: loại +8,1 → −19,5 (CHẶN)", ha="center", fontsize=8.2, bbox=dict(boxstyle="round", fc="#FEF2F2", ec="#DC2626"))
    ax2.grid(axis="y", alpha=0.25)
    fig.tight_layout()
    p5 = out / "fig5_consensus_asymmetric_veto.png"
    fig.savefig(p5, dpi=300)
    plt.close(fig)
    figs["fig5"] = p5

    # ------------------------------------------------------------------
    # FIG 6: Platt Scaling Calibration Curve (T = 6.0 / k = 0.1667, Dev NLL fitted)
    # ------------------------------------------------------------------
    fig, ax = plt.subplots(figsize=(10.5, 3.6), dpi=300)
    s_grid = np.linspace(-35, 35, 500)
    naive_prob = 100.0 / (1.0 + np.exp(-s_grid))
    platt_prob = np.clip(100.0 / (1.0 + np.exp(-s_grid / 6.0)), 0.1, 99.9)

    ax.plot(s_grid, naive_prob, color="#94A3B8", ls="--", lw=1.8, label="Sigmoid thô (Quá tự tin: s=5 đã báo 99,3%)")
    ax.plot(s_grid, platt_prob, color="#1D4ED8", lw=2.4, label="Platt Scaling (T = 6,0 · k = 0,1667) + Kẹp chuẩn NIST [0,1%, 99,9%]")
    ax.axvspan(-8.0, 8.0, color="#FEF3C7", alpha=0.55, label="Vùng biên thận trọng (|s| ≤ 8,0)")
    ax.axvline(0.0, color="#DC2626", lw=1.5, ls=":", label="Ngưỡng phân định θ = 0,0")
    ax.set_xlabel("Điểm thô sau gộp cửa sổ (s)", fontsize=9.3)
    ax.set_ylabel("Xác suất Giọng Thật (%)", fontsize=9.3)
    ax.set_title("Hiệu chuẩn xác suất Platt Scaling & Vùng biên chuẩn NIST", fontsize=10.2, fontweight="bold")
    ax.legend(loc="lower right", fontsize=8.0)
    ax.grid(alpha=0.25)
    fig.tight_layout()
    p6 = out / "fig6_platt_calibration.png"
    fig.savefig(p6, dpi=300)
    plt.close(fig)
    figs["fig6"] = p6

    # ------------------------------------------------------------------
    # FIG 8: Evolution V7 -> V8.0 -> v0.9.4 (P2) & 5-SPK Per-Speaker Slice (P4)
    # ------------------------------------------------------------------
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(11.6, 4.1), dpi=300)
    c_labels = ["Clean", "Zalo AAC", "Zalo Opus", "G.711", "AMR-NB", "Pooled"]
    v7_eer = [13.37, 12.92, 14.92, 14.03, 13.36, 13.72]
    v80_eer = [6.46, 7.35, 6.90, 6.24, 6.11, 6.79]
    v094_eer = [5.52, 5.79, 6.02, 6.11, 4.88, 5.61]
    idx = np.arange(len(c_labels))
    w = 0.26
    ax1.bar(idx - w, v7_eer, w, label="V7 Best (13,72%)", color="#94A3B8")
    ax1.bar(idx, v80_eer, w, label="V8.0 Legacy (6,79%)", color="#60A5FA")
    ax1.bar(idx + w, v094_eer, w, label="v0.9.4 Chính thức (5,61%)", color="#16A34A")
    ax1.axhline(8.0, color="#DC2626", ls="--", lw=1.4, label="Mục tiêu KPI H1 ≤ 8,0%")
    ax1.set_xticks(idx)
    ax1.set_xticklabels(c_labels, fontsize=8.3)
    ax1.set_ylabel("EER (%) — Càng thấp càng tốt", fontsize=8.8)
    ax1.set_title("A. Tiến hóa V7 → V8.0 → v0.9.4 trên P2 (15.980 mẫu)", fontsize=9.6, fontweight="bold")
    ax1.legend(fontsize=7.6)
    ax1.grid(axis="y", alpha=0.25)

    spks = ["SPK_0003", "SPK_0004", "SPK_0005", "SPK_0006", "SPK_0007"]
    p4_spks = bench.get("P4_acceptance_5spk_isolated", {}).get("by_speaker", {})
    bona_r = [p4_spks.get(s, {}).get("bona_pass_at_0_pct", 0) for s in spks]
    omni_r = [p4_spks.get(s, {}).get("OmniVoice_block_at_0_pct", 0) for s in spks]
    vn_r = [p4_spks.get(s, {}).get("VieNeu_block_at_0_pct", 0) for s in spks]
    s_idx = np.arange(len(spks))
    sw = 0.25
    ax2.bar(s_idx - sw, bona_r, sw, label="Bonafide Pass (TB 94,76%)", color="#16A34A")
    ax2.bar(s_idx, omni_r, sw, label="Chặn OmniVoice (TB 83,47%)", color="#7C3AED")
    ax2.bar(s_idx + sw, vn_r, sw, label="Chặn VieNeu Unseen (TB 92,53%)", color="#D97706")
    ax2.set_xticks(s_idx)
    ax2.set_xticklabels(spks, fontsize=8.3)
    ax2.set_ylim(0, 114)
    ax2.set_ylabel("Tỷ lệ đạt tại θ = 0,0 (%)", fontsize=8.8)
    ax2.set_title("B. Phân rã từng người nói Bộ P4 (5 SPK độc lập · 1.545 tệp)", fontsize=9.6, fontweight="bold")
    ax2.legend(loc="lower right", fontsize=7.4)
    ax2.grid(axis="y", alpha=0.25)
    fig.tight_layout()
    p8 = out / "fig8_benchmark_v094.png"
    fig.savefig(p8, dpi=300)
    plt.close(fig)
    figs["fig8"] = p8

    # ------------------------------------------------------------------
    # FIG 9: 0 VND Local Docker Compose + Zero-Persistence Stream
    # ------------------------------------------------------------------
    fig, ax = plt.subplots(figsize=(11.5, 3.8), dpi=300)
    ax.set_xlim(0, 10)
    ax.set_ylim(0, 3.7)
    ax.axis("off")
    ax.text(5.0, 3.45, "KIẾN TRÚC DOCKER CỤC BỘ 0 VNĐ (CHUẨN AWS GÓI A) & XỬ LÝ RAM ZERO-PERSISTENCE", ha="center", fontsize=10.2, fontweight="bold", color="#1E3A8A")

    _draw_box(ax, 0.2, 1.25, 2.0, 1.75, "Kênh Tiếp Nhận\n• Web UI (localhost:8000)\n• Telegram Bot\n  (@VieTrueVoice_bot)", "#F8FAFC", "#475569", 8.3)
    _draw_box(ax, 2.65, 1.95, 2.35, 1.1, "Container: VieTrueVoice-api\n• Non-root (appuser)\n• Model volume chỉ đọc (:ro)\n• HEALTHCHECK /health 30s", "#EFF6FF", "#2563EB", 8.1)
    _draw_box(ax, 2.65, 0.45, 2.35, 1.1, "Container: VieTrueVoice-bot\n• Mạng nội bộ Docker Bridge\n• Tách bí mật qua .env\n• Tự khởi động lại (restart)", "#F5F3FF", "#7C3AED", 8.1)
    _draw_box(ax, 5.45, 1.25, 2.15, 1.75, "Xử Lý RAM (Zero-Persistence)\n1. Kiểm tra Magic Bytes\n2. Giải mã FFmpeg Pipe RAM\n3. Suy luận 5 cửa sổ (~0,7s)\n4. Xóa hủy bộ đệm tức thì", "#ECFDF5", "#059669", 8.1)
    _draw_box(ax, 8.0, 1.25, 1.8, 1.75, "Nhật Ký Ẩn Danh\n• Chỉ lưu SHA-256\n  + độ trễ\n• 0 byte giọng thô\n• Luật 91/2025/QH15", "#FFFBEB", "#D97706", 8.1)

    ax.annotate("", xy=(2.65, 2.5), xytext=(2.2, 2.35), arrowprops=arrow_kw)
    ax.annotate("", xy=(2.65, 1.0), xytext=(2.2, 1.75), arrowprops=arrow_kw)
    ax.annotate("", xy=(3.82, 1.95), xytext=(3.82, 1.55), arrowprops=arrow_kw)
    ax.annotate("", xy=(5.45, 2.12), xytext=(5.0, 2.5), arrowprops=arrow_kw)
    ax.annotate("", xy=(8.0, 2.12), xytext=(7.6, 2.12), arrowprops=arrow_kw)
    fig.tight_layout()
    p9 = out / "fig9_docker_zero_persistence.png"
    fig.savefig(p9, dpi=300)
    plt.close(fig)
    figs["fig9"] = p9

    return figs
