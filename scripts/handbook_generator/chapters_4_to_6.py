"""
Chapters 4 to 6: SSL-AASIST Architecture & Training, Consensus Asymmetric Veto, and Platt Calibration.
Concise, direct, zero verbose analogies, preserving all OMML formulas and verified v0.9.4 figures.
"""

from __future__ import annotations

from scripts.handbook_generator.styles import (
    add_bullet_item,
    add_callout_box,
    add_figure,
    add_foundation_primer,
    add_heading_chapter,
    add_heading_part,
    add_heading_section,
    add_heading_subsection,
    add_omml_equation,
    add_styled_paragraph,
    add_styled_table,
    add_term_glossary,
    omml_delim,
    omml_frac,
    omml_r,
    omml_sub,
    omml_sup,
)


def add_chapters_4_to_6(doc, figs: dict) -> None:
    """Render Part III (Chapters 4, 5, 6) concisely."""
    add_heading_part(doc, "PHẦN III: KIẾN TRÚC SSL-AASIST, ĐA CỬA SỔ ĐỒNG THUẬN & HIỆU CHUẨN XÁC SUẤT")

    # =========================================================================
    # CHƯƠNG 4
    # =========================================================================
    add_heading_chapter(
        doc,
        "Chương 4",
        "Kiến Trúc SSL-AASIST, Huấn Luyện 2 Pha & Hiệu Chuẩn Đầu Phân Loại head_blend_a0.75",
    )

    add_heading_section(doc, "4.1 Kiến Trúc Mạng Lai SSL-AASIST & So Sánh Với Các Baseline")
    add_foundation_primer(
        doc,
        process_name="Vì sao kết hợp Wav2Vec 2.0 tiếng Việt với đồ thị Compact AASIST",
        why_needed="Đặc trưng thủ công (LFCC) dễ mất dấu vết khi bị cắt phổ 8 kHz; mạng SSL tiền huấn luyện trên 250 giờ tiếng Việt trích xuất biểu diễn giàu ngữ âm và vi cấu trúc pha.",
        core_points=[
            "**Front-end (`SSLFrontEnd`):** `wav2vec2-base-vietnamese-250h` (7 CNN + 12 Transformer, `94,4M` tham số), xuất ma trận `(T=199, D=768)` chiếu tuyến tính xuống `128` chiều.",
            "**Back-end (`Compact AASIST`):** 2 khối `ResBlock2d` + đồ thị dị thể `HS-GAL` (d_graph = 64, ~`0,45M` tham số) kết nối chéo nút thời gian × tần số và nút chủ `Master Node`.",
            "**Đầu ra:** Gộp `max + mean` nút đồ thị và `Master Node` → 2 logits `[z_spoof, z_bonafide]`, điểm `s = z_bonafide − z_spoof`.",
        ],
    )

    add_styled_table(
        doc,
        headers=["Kiến trúc", "Front-end", "# Tham số", "Điểm mạnh & Hạn chế"],
        rows=[
            ("LFCC + GMM (Baseline)", "60-dim LFCC thủ công", "~0,12M", "Rất nhanh nhưng sụp đổ nặng trên kênh nén 8 kHz và Unseen TTS."),
            ("AASIST nguyên bản", "SincConv (RawNet2)", "~0,30M", "Nhẹ, tốt trên ASVspoof tiếng Anh sạch nhưng thiếu tri thức thanh điệu tiếng Việt."),
            ("SSL-AASIST (v0.9.4)", "Wav2Vec 2.0 VN 250h", "~94,85M", "Kháng nén 5 codec mạnh (5,61% EER P2), khái quát hóa tốt Unseen VieNeu (11,82% EER P2)."),
        ],
        col_widths=[1.45, 1.55, 0.90, 2.80],
        highlight_row_pred=lambda idx, _: idx == 2,
    )

    add_heading_section(doc, "4.2 Chiến Lược Huấn Luyện 2 Pha, Hàm Mất Mát & Giai Đoạn 3 head_blend_a0.75")
    add_styled_table(
        doc,
        headers=["Giai đoạn", "Thành phần mở khóa", "Tốc độ học (LR)", "Mục đích kỹ thuật"],
        rows=[
            ("Pha 1 (Warm-up)", "Đóng băng SSL · Mở Back-end", "lr = 1e-4", "Ổn định đồ thị HS-GAL trước khi truyền gradient vào Wav2Vec 2.0."),
            ("Pha 2 (Joint FT)", "Mở toàn bộ SSL + Back-end", "SSL: 1e-6 | Back: 1e-5", "Tinh chỉnh sâu đặc trưng F5 + OmniVoice mà không gây quên thảm khốc."),
            ("Giai đoạn 3 (Calib)", "Đóng băng 100% SSL · Chỉ tinh chỉnh Head", "5.100 mẫu cân bằng", "Pha trộn W = 0,25·W_Phase2 + 0,75·W_HeadOnly khử lệch biên âm."),
        ],
        col_widths=[1.25, 1.75, 1.45, 2.25],
    )

    eq_wce = (
        omml_sub(omml_r("w"), omml_r("c"))
        + omml_r(" = ", normal=True)
        + omml_frac(omml_r("N"), omml_r("2 · ", normal=True) + omml_sub(omml_r("N"), omml_r("c")))
    )
    add_omml_equation(
        doc,
        "Trọng số lớp động Dynamic Weighted Cross-Entropy (cấm dùng kèm WeightedRandomSampler)",
        eq_wce,
        [
            ("N, N_c", "Tổng số mẫu Train và số mẫu của lớp c (Bonafide / Spoof)."),
            ("Lưu ý STUBBORN_FACT", "Tuyệt đối không bật đồng thời WeightedRandomSampler để tránh bù trừ kép (double penalty)."),
        ],
    )

    eq_am = (
        omml_sub(omml_r("L"), omml_r("AM", normal=True))
        + omml_r(" = −log ", normal=True)
        + omml_frac(
            omml_r("exp", normal=True)
            + omml_delim(
                omml_r("s · (cos ", normal=True)
                + omml_sub(omml_r("θ"), omml_sub(omml_r("y"), omml_r("i")))
                + omml_r(" − m)", normal=True)
            ),
            omml_r("exp", normal=True)
            + omml_delim(
                omml_r("s · (cos ", normal=True)
                + omml_sub(omml_r("θ"), omml_sub(omml_r("y"), omml_r("i")))
                + omml_r(" − m)", normal=True)
            )
            + omml_r(" + Σ exp(s · cos ", normal=True)
            + omml_sub(omml_r("θ"), omml_r("j"))
            + omml_r(")", normal=True),
        )
    )
    add_omml_equation(
        doc,
        "Hàm mất mát biên góc AM-Softmax (v0.9.4: s = 30,0, m = 0,20)",
        eq_am,
        [
            ("s = 30,0", "Hệ số phóng đại bán kính siêu cầu đơn vị."),
            ("m = 0,20", "Biên góc phạt cộng tính ép hai lớp Bonafide và Spoof tách biệt rõ hơn trong không gian nhúng."),
        ],
    )

    add_figure(
        doc,
        figs["fig4"],
        "Hình 4.1: Kiến trúc mạng SSL-AASIST, quy trình huấn luyện 2 pha phân tầng LR và hiệu chuẩn đầu phân loại head_blend_a0.75.",
    )

    # =========================================================================
    # CHƯƠNG 5
    # =========================================================================
    add_heading_chapter(
        doc,
        "Chương 5",
        "Suy Luận Đa Cửa Sổ Trượt & Thuật Toán Consensus Asymmetric Veto",
    )

    add_heading_section(doc, "5.1 Trích Xuất Cửa Sổ Trượt Song Song (src/preprocessing/pooling.py)")
    add_styled_paragraph(
        doc,
        "Đoạn thoại dài `> 4,0s` được cắt tối đa **`K ≤ 5` cửa sổ** (`win = 64.000` mẫu, `hop = 16.000` mẫu), xếp thành 1 mini-batch `(K, 64000)` "
        "và chạy trong **1 lượt forward GPU duy nhất**. Cách này tránh việc đoạn dài bị cắt cụt ở 4 giây đầu mà vẫn giữ độ trễ ổn định.",
    )

    add_heading_section(doc, "5.2 Công Thức Consensus Asymmetric Veto & Đối Chứng Trên 15.980 Mẫu (P2)")
    eq_veto = (
        omml_sub(omml_r("s"), omml_r("pool", normal=True))
        + omml_r(" = max(S) nếu min(S) ≥ −12,0 hoặc (K ≥ 3 và ", normal=True)
        + omml_sub(omml_r("s"), omml_r("(K−1)", normal=True))
        + omml_r(" ≥ +6,0) ; ngược lại = mean(S \\ {max(S)})", normal=True)
    )
    add_omml_equation(
        doc,
        "Quy tắc gộp Consensus Asymmetric Veto (khi K = 2 và min(S) < −12,0 lấy mean(S))",
        eq_veto,
        [
            ("min(S) < −12,0", "Cờ phát hiện bằng chứng giả mạo mạnh tại ít nhất một cửa sổ."),
            ("s_(K−1) ≥ +6,0", "Điều kiện cứu hộ đồng thuận: có ≥ 2 cửa sổ đồng thuận giọng thật → không phủ quyết nhầm người thật."),
            ("mean(S \\ {max})", "Trung bình cắt ngọn loại bỏ 1 cửa sổ đỉnh giả dương khi kẻ tấn công chèn khoảng lặng."),
        ],
    )

    add_styled_table(
        doc,
        headers=["Chế độ gộp (v0.9.4 · P2 15.980 mẫu)", "EER (%)", "minDCF", "APCER@0 (Chặn)", "BPCER@0", "Đánh giá"],
        rows=[
            ("Max-Pooling", "8,33%", "0,4030", "11,76% (88,24%)", "5,34%", "BPCER thấp nhưng dễ lọt mẫu giả có 1 đỉnh dương."),
            ("Mean-Pooling", "6,24%", "0,3823", "3,83% (96,17%)", "8,80%", "Chặn giả chặt nhưng phạt nặng giọng thật có nhiễu."),
            ("Consensus Asymmetric Veto", "5,63%", "0,3842", "4,99% (95,01%)", "6,73%", "Tối ưu EER thấp nhất, giảm >2 lần APCER so với Max."),
        ],
        col_widths=[1.55, 0.65, 0.68, 1.15, 0.72, 1.95],
        highlight_row_pred=lambda idx, _: idx == 2,
    )

    add_figure(
        doc,
        figs["fig5"],
        "Hình 5.1: Hai nhánh hoạt động của Consensus Asymmetric Veto — cứu hộ giọng thật nhiễu đầu câu (trái) và chặn giọng giả lọt 1 đỉnh dương (phải).",
    )

    # =========================================================================
    # CHƯƠNG 6
    # =========================================================================
    add_heading_chapter(
        doc,
        "Chương 6",
        "Hiệu Chuẩn Xác Suất Platt Scaling, Vùng Biên & Hàng Rào IQR",
    )

    add_heading_section(doc, "6.1 Platt Scaling (T = 6,0 · k = 0,1667) & Kẹp Biên Chuẩn NIST [0,1%, 99,9%]")
    add_styled_paragraph(
        doc,
        "Hàm `sigmoid(s)` thô khiến điểm `s = +5` đã báo `99,3%` giả tạo. Hệ thống áp dụng **`Platt / Temperature Scaling`** "
        "(`T_CALIB = 6,0`, `k_eff = 1/6,0 = 0,1667` trong `src/app/decision.py`, ước lượng theo cực tiểu hóa Balanced-NLL trên `12.405` mẫu Dev v0.9.4 với `T* = 5,45`, kẹp cứng `[0,1%, 99,9%]`) để độ tin cậy phản ánh trung thực xác suất hậu nghiệm (`s = +15` đạt `92,4%`, biên `|s| ≤ 8` giữ dưới `80%`).",
    )

    add_heading_section(doc, "6.2 Phân Tầng 3 Vùng Quyết Định & Hàng Rào Thống Kê IQR")
    add_styled_table(
        doc,
        headers=["Vùng điểm s(x)", "Nhãn hiển thị UI/Bot", "Hành động khuyến nghị cho người dùng"],
        rows=[
            ("s ≥ +8,0", "GIỌNG THẬT (Tin cậy cao)", "Xác nhận độ tương đồng tự nhiên cao; vẫn giữ cảnh giác giao dịch tài chính."),
            ("−8,0 ≤ s < +8,0", "VÙNG BIÊN (Borderline)", "Cảnh báo độ chắc chắn trung bình; yêu cầu gọi lại số quen hoặc hỏi câu bí mật."),
            ("s < −8,0", "GIẢ MẠO (Cảnh báo đỏ)", "Khuyến cáo dừng giao dịch ngay lập tức; dấu hiệu tổng hợp AI rõ rệt."),
        ],
        col_widths=[1.35, 1.85, 3.50],
    )

    add_styled_paragraph(
        doc,
        "**Hàng rào an toàn hiệu chuẩn đăng ký (`calibrate_by_enrollment`):** Tự động **từ chối hiệu chỉnh điểm** khi độ lệch cá nhân "
        "`|offset| > 4 × IQR_dev` (tránh thao túng ngưỡng hoặc méo phân phối trên ngoại lai cực đoan như `SPK_0001` lệch `−9,91 IQR`), giữ nguyên điểm thô để định tuyến kiểm tra thủ công.",
    )

    add_figure(
        doc,
        figs["fig6"],
        "Hình 6.1: Đường cong hiệu chuẩn Platt Scaling (T = 6,0 · k = 0,1667) so với Sigmoid thô và vùng biên thận trọng |s| ≤ 8,0.",
    )

    add_term_glossary(
        doc,
        [
            ("HS-GAL", "Heterogeneous Stacking Graph Attention Layer", "Tầng chú ý đồ thị không đồng nhất kết hợp đặc trưng thời gian và tần số."),
            ("AM-Softmax", "Additive Margin Softmax", "Hàm mất mát tạo biên góc an toàn m = 0,20 giữa lớp thật và giả."),
            ("Platt Scaling", "Logistic Probability Calibration", "Chuyển điểm logit thô sang xác suất hậu nghiệm đã hiệu chuẩn."),
            ("IQR Guardrail", "Interquartile Range Guardrail", "Chốt chặn từ chối tự động hiệu chỉnh nếu độ lệch vượt 4 lần khoảng tứ phân vị."),
        ],
    )
