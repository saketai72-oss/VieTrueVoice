"""
Global Foundations: Concise system map, 4 core pillars, trilemma, and master lexicon for VieTrueVoice v0.9.4.
"""

from __future__ import annotations

from scripts.handbook_generator.styles import (
    add_bullet_item,
    add_callout_box,
    add_heading_part,
    add_heading_section,
    add_heading_subsection,
    add_omml_equation,
    add_styled_paragraph,
    add_styled_table,
    omml_delim,
    omml_frac,
    omml_r,
    omml_sub,
    omml_sup,
)


def add_global_foundations(doc) -> None:
    """Render concise Global Foundations & system map."""
    add_heading_part(
        doc,
        "PHẦN MỞ ĐẦU: BẢN ĐỒ HỆ THỐNG & KIẾN THỨC NỀN TẢNG VITRUEVOICE v0.9.4",
    )

    # G.0
    add_heading_section(doc, "G.0 Cấu Trúc Sổ Tay & Quy Ước Đọc Nhanh")
    add_styled_paragraph(
        doc,
        "Sổ tay đồng bộ 100% với bản phát hành chính thức **`VieTrueVoice v0.9.4`** (`out/v0.9.4/best_model.pt`) và bộ đo benchmark "
        "công bằng 4 giao thức **`P1`–`P4`** (`benchmarks/v094_fair_benchmark_protocol.json`, tham chiếu chuẩn báo cáo của *AASIST*, *wav2vec 2.0*, *Hidden Technical Debt in ML Systems* và *SHAP*). "
        "Mỗi mục gồm: **Tóm tắt kỹ thuật (🧭)** → **Công thức Word OMML (📐)** → **Bảng số liệu/Biểu đồ 300 DPI** → **Từ điển thuật ngữ (📖)**.",
    )

    # G.1
    add_heading_section(doc, "G.1 Phân Định 3 Bài Toán AI Tiếng Nói: ASR, ASV và CM (Anti-Spoofing)")
    add_styled_table(
        doc,
        headers=["Bài toán", "Câu hỏi trả lời", "Đầu ra chính", "Vai trò trong VieTrueVoice"],
        rows=[
            ("ASR (Speech Recognition)", "Người nói đang nói chữ gì?", "Văn bản tiếng Việt", "Dùng ở Cổng lọc 1 (WER/CER) khi tạo dữ liệu."),
            ("ASV (Speaker Verification)", "Giọng này có đúng của anh A không?", "Cosine Similarity", "Dùng ở Cổng lọc 2 (ECAPA-TDNN) kiểm định giống giọng."),
            ("CM / Anti-Spoofing (Đề tài)", "Âm thanh này do người thật nói hay AI tổng hợp?", "Thật (Bonafide) / Giả (Spoof)", "Lõi phát hiện chính: SSL-AASIST v0.9.4."),
        ],
        col_widths=[1.45, 1.85, 1.45, 1.95],
        highlight_row_pred=lambda idx, _: idx == 2,
    )

    # G.2
    add_heading_section(doc, "G.2 Bốn Trụ Cột Kiến Trúc Cốt Lõi Của VieTrueVoice v0.9.4")

    add_heading_subsection(doc, "Trụ cột 1: Front-end Wav2Vec 2.0 Tiếng Việt + Back-end Đồ thị Compact AASIST")
    add_bullet_item(
        doc,
        "Trích xuất đặc trưng 768 chiều trực tiếp từ sóng âm 16 kHz (`nguyenvulebinh/wav2vec2-base-vietnamese-250h`, 94,4M tham số), nắm bắt tốt 6 thanh điệu tiếng Việt ngay cả khi mất dải cao tần.",
        "Front-end SSL",
    )
    add_bullet_item(
        doc,
        "Mạng đồ thị chú ý dị thể (`HS-GAL`, ~0,45M tham số) kết nối chéo nút thời gian × nút tần số và nút trung tâm (`Master Node`) để bắt vi nhiễu pha/lượng tử hóa của neural vocoder.",
        "Back-end AASIST",
    )

    add_heading_subsection(doc, "Trụ cột 2: Dữ Liệu Đối Xứng 1:1, 5 Kênh Nén Thực Tế & RawBoost")
    add_bullet_item(
        doc,
        "Huấn luyện đối xứng trên 2 động cơ Seen khác họ (`F5-TTS` + `OmniVoice CFM`, `6.445` mẫu), cô lập hoàn toàn `VieNeu-TTS v3 Turbo` làm động cơ Unseen kiểm định Giả thuyết H2.",
        "Seen vs. Unseen",
    )
    add_bullet_item(
        doc,
        "Mọi câu thoại được nhân bản qua 5 kênh truyền (`Clean 16kHz`, `Zalo AAC-LC 76k`, `Zalo Opus 24k`, `G.711 A-law 8kHz`, `AMR-NB 8kHz`) gắn chung `base_utt`, kết hợp nhiễu `RawBoost` trực tuyến.",
        "Đa kênh nén",
    )

    add_heading_subsection(doc, "Trụ cột 3: Gộp Đa Cửa Sổ Phủ Quyết Đồng Thuận Bất Đối Xứng (Consensus Asymmetric Veto)")
    add_styled_paragraph(
        doc,
        "Trích xuất tối đa `5` cửa sổ trượt 4,0s (`64.000` mẫu, bước nhảy `16.000`) chạy song song trong 1 lượt GPU. "
        "Nếu không có cửa sổ nào `< −12,0`, lấy `max` để bảo vệ giọng thật; nếu có cửa sổ `< −12,0`, kiểm tra cửa sổ cao nhì `s_(K−1)`: "
        "`≥ +6,0` thì cứu hộ người thật, `< +6,0` thì loại đỉnh cao nhất và lấy trung bình phần còn lại để chặn giả mạo.",
    )

    add_heading_subsection(doc, "Trụ cột 4: Hiệu Chuẩn Đầu Phân Loại head_blend_a0.75 & Xác Suất Platt Scaling")
    eq_hb = (
        omml_sub(omml_r("W"), omml_r("final", normal=True))
        + omml_r(" = 0,25 · ", normal=True)
        + omml_sub(omml_r("W"), omml_r("Phase2", normal=True))
        + omml_r(" + 0,75 · ", normal=True)
        + omml_sub(omml_r("W"), omml_r("HeadOnly", normal=True))
    )
    add_omml_equation(
        doc,
        "Nội suy trọng số đầu phân loại Giai đoạn 3 (head_blend_a0.75)",
        eq_hb,
        [
            ("W_Phase2", "Trọng số lớp tuyến tính cuối sau Pha 2 (phân tách mạnh nhưng biên dịch âm)."),
            ("W_HeadOnly", "Trọng số tinh chỉnh riêng lớp đầu trên tập cân bằng 5.100 mẫu (giữ đóng băng 100% backbone SSL)."),
            ("α = 0,75", "Hệ số pha trộn chọn trên tập Dev độc lập; cân bằng tối ưu giữa EER nội bộ và BPCER người thật."),
        ],
    )

    eq_platt = (
        omml_r("P", normal=True)
        + omml_delim(omml_r("Bonafide | s", normal=True))
        + omml_r(" = clip", normal=True)
        + omml_delim(
            omml_frac(
                omml_r("1", normal=True),
                omml_r("1 + exp", normal=True) + omml_delim(omml_r("−k · (s − θ)", normal=True)),
            )
            + omml_r(", 0,001, 0,999", normal=True)
        )
    )
    add_omml_equation(
        doc,
        "Hiệu chuẩn xác suất hậu nghiệm Platt Scaling kẹp chuẩn NIST",
        eq_platt,
        [
            ("s", "Điểm logit gộp sau Consensus Asymmetric Veto; ngưỡng quyết định θ = 0,0."),
            ("T = 6,0 (k = 0,1667)", "Nhiệt độ hiệu chuẩn cực tiểu hóa Balanced-NLL trên 12.405 mẫu Dev v0.9.4 (T* = 5,45), tránh bão hòa 100%."),
            ("[0,1%, 99,9%]", "Kẹp xác suất chuẩn Giám định số NIST, không khẳng định tuyệt đối 100%."),
        ],
    )

    # G.3
    add_heading_section(doc, "G.3 Tam Giác Đánh Đổi Kỹ Thuật (Core Engineering Trilemma)")
    add_styled_table(
        doc,
        headers=["Đỉnh đánh đổi", "Mâu thuẫn kỹ thuật", "Giải pháp v0.9.4", "Kết quả đo chuẩn P2 / P4"],
        rows=[
            ("1. Độ bền nén 5 kênh (CH1)", "Mất phổ > 3,4 kHz trên PSTN/GSM và che lấp MDCT trên Zalo.", "Tăng cường 5 codec thực tế + RawBoost + Repeat Padding 64k.", "P1 giảm 40,46%–47,55% EER; P2 đạt 5,61% EER (5/5 kênh ≤ 6,11%)."),
            ("2. Khái quát hóa Unseen TTS (CH2)", "Overfit vocoder đã thấy làm EER tăng vọt > 20% trên công cụ mới.", "Huấn luyện 2 pha phân tầng LR + Seen đối xứng + head_blend_a0.75.", "P2 ngang hàng (15 Test SPK): 11,82% EER; P4 (5 SPK): 6,90% EER (≤ 15%)."),
            ("3. Cân bằng APCER vs. BPCER", "Chặn chặt dễ từ chối nhầm giọng trầm; nới lỏng dễ lọt mẫu CFM.", "AM-Softmax (s=30, m=0,20) + Consensus Asymmetric Veto tại θ = 0,0.", "P2: chặn 95,01% Seen, BPCER 6,71%; P4: Bonafide 94,76%, F5 100%, VieNeu 92,53%."),
        ],
        col_widths=[1.30, 1.70, 1.85, 1.85],
    )

    # G.4
    add_heading_section(doc, "G.4 Từ Điển Tham Chiếu Nhanh Toàn Dự Án")
    add_styled_table(
        doc,
        headers=["Thuật ngữ", "Nghĩa gốc", "Định nghĩa ngắn gọn trong VieTrueVoice"],
        rows=[
            ("Bonafide / Spoof", "Genuine / Fake", "Giọng người thật (nhãn 1, s ≥ 0) vs. Giọng AI giả mạo (nhãn 0, s < 0)."),
            ("APCER / BPCER", "ISO/IEC 30107-3", "APCER: tỷ lệ giả lọt lưới (≥ θ); BPCER: tỷ lệ thật bị báo nhầm (< θ)."),
            ("EER & 95% CI", "Equal Error Rate", "Điểm APCER = BPCER; kèm khoảng tin cậy 95% Bootstrap theo cụm người nói."),
            ("minDCF", "Min Detection Cost", "Chi phí quyết định tối thiểu chuẩn ASVspoof (P_spoof = 0,05, C_miss = C_fa = 1)."),
            ("SSL-AASIST", "Wav2Vec2 + HS-GAL", "Mạng lai gồm bộ mã hóa tự giám sát tiếng Việt và đồ thị chú ý thời gian–tần số."),
            ("CFM / RVQ", "Flow Matching / Residual VQ", "Hai họ tổng hợp giọng: dòng liên tục (OmniVoice) vs. lượng tử hóa rời rạc (VieNeu)."),
            ("Zero-Persistence", "In-Memory RAM Only", "Giải mã âm thanh trên RAM, xóa tức thì sau suy luận, chỉ ghi log SHA-256."),
        ],
        col_widths=[1.30, 1.55, 3.85],
    )

    add_callout_box(
        doc,
        "Mọi số liệu trong Sổ tay này đều tách bạch rõ **4 giao thức đánh giá (`P1`–`P4`)**, báo cáo đồng thời **EER [95% CI] + minDCF** "
        "(độc lập ngưỡng) và **APCER / BPCER tại ngưỡng cố định `θ = 0,0`** (vận hành thực tế), không trộn lẫn tập dữ liệu giữa các bảng.",
        title="NGUYÊN TẮC MINH BẠCH SỐ LIỆU CỦA SỔ TAY",
    )
