"""
Chapters 1 to 3: Problem Formulation & Fair CH1/CH2 Benchmarks, Symmetric Data Pipeline, and Audio DSP.
Concise, academic, zero rambling analogies, aligned 100% with benchmarks/v094_fair_benchmark_protocol.json.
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
    omml_sqrt,
    omml_sub,
    omml_sup,
)


def add_chapters_1_to_3(doc, figs: dict) -> None:
    """Render Part I & II (Chapters 1, 2, 3) concisely with rigorous CH1 & CH2 benchmark tables."""
    add_heading_part(doc, "PHẦN I: BÀI TOÁN, GIẢ THUYẾT KHOA HỌC CH1/CH2 & HỆ ĐO LƯỜNG")

    # =========================================================================
    # CHƯƠNG 1
    # =========================================================================
    add_heading_chapter(
        doc,
        "Chương 1",
        "Bài Toán Deepfake Tiếng Việt, Đối Chứng CH1/CH2 & Hệ Đo Lường Chuẩn Quốc Tế",
    )

    # 1.1
    add_heading_section(doc, "1.1 Bối Cảnh Lừa Đảo Giọng Nói Qua Kênh OTT/Viễn Thông & Xóa Mờ Cao Tần")
    add_foundation_primer(
        doc,
        process_name="Bản chất vật lý của kênh thoại nén và bài toán chống giả mạo tiếng Việt",
        why_needed="Xác định nguyên nhân mô hình học trên âm thanh phòng thu thất bại khi chạy qua Zalo, PSTN hoặc GSM.",
        core_points=[
            "**Xóa mờ cao tần (High-Frequency Artifact Erasure):** PSTN (`G.711`) và GSM (`AMR-NB`) cắt toàn bộ phổ `> 3,4 kHz`; Zalo (`AAC-LC 76k`, `Opus 24k`) lượng tử hóa MDCT theo mô hình che lấp tâm lý âm học, xóa vi nhiễu vocoder ở dải `4–8 kHz`.",
            "**Đặc thù 6 thanh điệu tiếng Việt:** Đòi hỏi bộ trích xuất nắm vững đường cong cao độ `F0` bản địa thay vì dùng mô hình tiếng Anh.",
            "**Mốc tai người (Human Baseline — Tuần 2, 72 lượt nghe mù):** Con người mắc **`EER = 34,72%`** (`95% Wilson CI: [24,75%, 46,24%]`) và mất trung bình **`5,31 giây`** nghe kiểm tra.",
        ],
    )

    add_term_glossary(
        doc,
        [
            ("OTT", "Over-The-Top", "Ứng dụng nhắn tin/gọi thoại qua Internet (Zalo, Telegram) dùng nén AAC-LC hoặc Opus."),
            ("PSTN / GSM", "Mạng thoại cố định / di động", "Kênh băng hẹp 8 kHz (300–3.400 Hz) dùng G.711 A-law hoặc AMR-NB."),
            ("MDCT", "Modified Discrete Cosine Transform", "Phép biến đổi thời gian–tần số cốt lõi trong nén AAC và Opus."),
        ],
    )

    # 1.2 CH1 & CH2 WITH FAIR, DIRECT TABLES
    add_heading_section(
        doc,
        "1.2 Câu Hỏi Nghiên Cứu (CH1, CH2), Bảng Đối Chứng Trực Quan & Giả Thuyết Định Lượng",
    )
    add_styled_paragraph(
        doc,
        "Để đánh giá **công bằng và tái lập** (theo chuẩn *AASIST* và *wav2vec 2.0*), mọi kết quả dưới đây tách bạch theo đúng **4 giao thức cố định** "
        "(`P1`: Ablation CH1 W05; `P2`: Test In-domain 15 người nói VIVOS held-out; `P3`: Dev Cross-Corpus 15 người nói; `P4`: 5 tình nguyện viên độc lập), tuyệt đối không trộn tập dữ liệu.",
    )

    # CH1
    add_heading_subsection(doc, "1.2.1 CH1 (Giả thuyết H1): Tác động của huấn luyện tăng cường kênh nén & RawBoost")
    add_styled_paragraph(
        doc,
        "**Câu hỏi CH1:** Huấn luyện có tăng cường kênh nén và nhiễu `RawBoost` có làm giảm EER trên kênh thoại nén so với không tăng cường không, và giảm được bao nhiêu? "
        "**Mục tiêu H1:** Giảm tương đối **`≥ 30%`** EER trên kênh nén (so với không tăng cường) và đạt **`In-domain EER ≤ 8,0%`** trên phiên bản hoàn thiện.",
    )

    add_styled_table(
        doc,
        headers=[
            "Kênh thoại nén\n(Giao thức P1 · 9.399 mẫu)",
            "Không tăng cường\n(Nhánh A: Clean-Only)",
            "Chỉ nén Codec\n(Nhánh B0)",
            "Codec + RawBoost\n(Nhánh B)",
            "Giảm EER tương đối\n(B so với A / B0)",
            "CI Overlap\n& Kết luận H1",
        ],
        rows=[
            (
                "AMR-NB (8 kHz GSM)",
                "28,06%\n[24,48%–32,30%]",
                "19,38%\n(−30,93% vs A)",
                "16,70%\n[12,67%–20,81%]",
                "−40,46% vs A\n(−13,79% vs B0)",
                "False (Tách biệt)\nĐẠT (≥ 30%)",
            ),
            (
                "G.711 A-law (8 kHz PSTN)",
                "28,13%\n[23,00%–33,45%]",
                "18,93%\n(−32,71% vs A)",
                "14,75%\n[10,52%–19,38%]",
                "−47,55% vs A\n(−22,06% vs B0)",
                "False (Tách biệt)\nĐẠT (≥ 30%)",
            ),
        ],
        col_widths=[1.45, 1.15, 1.00, 1.15, 1.10, 0.85],
        highlight_row_pred=lambda idx, _: True,
    )

    add_callout_box(
        doc,
        "**Kết luận CH1 — CÓ giảm EER rất mạnh và có ý nghĩa thống kê:**\n"
        "• Trên cùng tập kiểm thử có kiểm soát `P1` (`9.399` mẫu `test_indomain.csv`, `docs/LOGIC_models.md`), huấn luyện có tăng cường (Nhánh B) **giảm `40,46%` EER tương đối trên `AMR-NB`** (`28,06% → 16,70%`) và **giảm `47,55%` trên `G.711 A-law`** (`28,13% → 14,75%`), vượt xa ngưỡng `≥ 30%` với khoảng tin cậy `95% CI` hoàn toàn không chồng lấn (`CI Overlap = False`).\n"
        "• **Bóc tách nguyên nhân:** Riêng nén Codec (B0) đóng góp mức giảm chính (`−30,93%` đến `−32,71%`); bổ sung `RawBoost` trực tuyến (B) giảm bồi thêm **`13,79%` (AMR-NB)** và **`22,06%` (G.711)**.\n"
        "• **Trên bản phát hành `v0.9.4` (Giao thức `P2` · `15.980` mẫu qua 5 kênh):** Sau khi nâng cấp huấn luyện 2 pha + AM-Softmax + Seen đối xứng + `head_blend_a0.75`, EER nội bộ giảm sâu xuống **`5,61%`** (`95% CI [2,98%–8,62%]`, `minDCF = 0,3844`), đạt chuẩn **`≤ 8,0%`** trên cả **5/5 kênh truyền** (`Clean 5,52%` | `Zalo AAC 5,79%` | `Zalo Opus 6,02%` | `G.711 6,11%` | `AMR-NB 4,88%`).",
        title="KẾT LUẬN ĐỊNH LƯỢNG CÂU HỎI NGHIÊN CỨU CH1 (H1 PASS)",
    )

    add_figure(
        doc,
        figs["fig_ch1"],
        "Hình 1.1: (A) Đối chứng có kiểm soát CH1 giữa Không tăng cường (A), Chỉ Codec (B0) và Codec+RawBoost (B) kèm 95% Bootstrap CI trên Giao thức P1; "
        "(B) Hiệu năng v0.9.4 giữ vững EER ≤ 8,0% trên đủ 5 kênh truyền (Giao thức P2 — 15.980 mẫu).",
    )

    # CH2
    add_heading_subsection(doc, "1.2.2 CH2 (Giả thuyết H2): Hiệu năng trên công cụ Unseen TTS (VieNeu-TTS v3 Turbo) & Thành phần tập giọng đo")
    add_styled_paragraph(
        doc,
        "**Câu hỏi CH2:** Khi gặp động cơ Zero-Shot TTS hoàn toàn vắng mặt trong Train/Dev (**`VieNeu-TTS v3 Turbo`** — kiến trúc Qwen LLM + NeuCodec 48 kHz), mô hình `v0.9.4` giữ được bao nhiêu EER? "
        "**Mục tiêu H2:** **`Unseen TTS EER ≤ 15,0%`**. Để đảm bảo so sánh **ngang hàng tuyệt đối (*like-for-like*)**, đồ án đo trực tiếp `VieNeu-TTS` trên **chính xác 15 người nói Test In-domain và cùng 13.735 mẫu thật (`P2`)**, đồng thời công bố thêm 2 mốc độc lập (`P3` Dev Cross-Corpus và `P4` 5 tình nguyện viên):",
    )

    add_styled_table(
        doc,
        headers=[
            "Giao thức & Vai trò tập đo",
            "Thành phần tập giọng đo (Spoof & Bonafide)",
            "Người nói & Rò rỉ Train/Dev",
            "EER (%)\n[95% CI]",
            "minDCF /\nROC-AUC",
            "Vận hành θ=0,0\n(Chặn / BPCER)",
        ],
        rows=[
            (
                "P2 (Chính — Ngang hàng Test)\nUnseen VieNeu-TTS v3",
                "1.120 giả VieNeu-TTS (224 câu × 5 codecs) vs. 13.735 thật (test_indomain_zalo.csv)",
                "Đúng 15 người nói VIVOS Test held-out (0% Train, 0% Dev) — ngang 100% Seen F5/Omni",
                "11,82%\n[7,11%–17,14%]\n(Macro: 6,71%)",
                "0,6317 /\n0,9481",
                "Chặn 78,84%\n(APCER 21,16%)\nBPCER 6,71%",
            ),
            (
                "P2 Đối chiếu Seen #1\nF5-TTS-Vietnamese",
                "1.125 giả F5-TTS vs. cùng 13.735 thật (test_indomain_v8_f5_omni.csv)",
                "Cùng 15 người nói VIVOS Test held-out (0% Train, 0% Dev)",
                "2,81%\n[1,16%–4,96%]\n(Macro: 1,87%)",
                "0,3062 /\n0,9901",
                "Chặn 98,49%\n(APCER 1,51%)\nBPCER 6,71%",
            ),
            (
                "P2 Đối chiếu Seen #2\nOmniVoice CFM",
                "1.120 giả OmniVoice vs. cùng 13.735 thật (test_indomain_v8_f5_omni.csv)",
                "Cùng 15 người nói VIVOS Test held-out (0% Train, 0% Dev)",
                "7,95%\n[4,21%–12,18%]\n(Macro: 5,37%)",
                "0,4407 /\n0,9701",
                "Chặn 91,52%\n(APCER 8,48%)\nBPCER 6,71%",
            ),
            (
                "P3 (Bổ trợ Cross-Corpus)\nUnseen VieNeu-TTS Dev",
                "955 giả VieNeu-TTS (191 câu × 5 codecs) vs. 2.000 thật phân tầng (400/codec)",
                "15 người nói Dev (10 VIVOS + 5 CommonVoice; 0% Train, 0% Test)",
                "12,00%\n[8,20%–17,09%]",
                "0,8933 /\n0,9341",
                "Chặn 79,58%\n(APCER 20,42%)\nBPCER 6,05%",
            ),
            (
                "P4 (Nghiệm thu 5 SPK)\nUnseen VieNeu-TTS",
                "375 giả VieNeu-TTS (15 câu × 5 người × 5 codecs) vs. 420 thật (84 clip × 5 codecs)",
                "5 tình nguyện viên SPK_0003..0007 (cô lập 100% Train/Dev/Calib)",
                "6,90%\n[2,00%–11,20%]\n(Macro: 3,67%)",
                "0,3519 /\n0,9861",
                "Chặn 92,53%\n(APCER 7,47%)\nBPCER 5,24%",
            ),
        ],
        col_widths=[1.22, 1.48, 1.25, 0.95, 0.78, 1.02],
        highlight_row_pred=lambda idx, _: idx in (0, 4),
    )

    add_callout_box(
        doc,
        "**Kết luận CH2 — ĐẠT chuẩn H2 (`≤ 15,0%`) trên cả 3 tập đo độc lập:**\n"
        "• Trên tập đo **công bằng ngang hàng 100% với Test In-domain (`P2` — cùng 15 người nói VIVOS Test & 13.735 bonafide)**, `v0.9.4` đạt **`EER = 11,82%`** (`Macro = 6,71% ± 4,77%`, `ROC-AUC = 0,9481`) và giữ dưới trần 15% trên cả **5/5 kênh truyền** (`Clean 10,94%`, `Zalo AAC 13,05%`, `Zalo Opus 11,16%`, `G.711 12,13%`, `AMR-NB 11,61%`).\n"
        "• **Lưu ý trung thực theo chuẩn *Hidden Technical Debt §7*:** Cận trên `95% CI` của `P2` (`17,14%`) hơi vượt `15%` do phương sai cụm trên 15 người nói (người khó nhất `VIVOSDEV11 = 17,62%`), và tại ngưỡng cố định `θ = 0,0` thì `APCER = 21,16%` cao hơn `EER = 11,82%` vì ngưỡng tối ưu của công cụ lạ dịch lên `θ_EER = +6,81`.",
        title="KẾT LUẬN ĐỊNH LƯỢNG CÂU HỎI NGHIÊN CỨU CH2 (H2 PASS)",
    )

    add_figure(
        doc,
        figs["fig_ch2"],
        "Hình 1.2: (A) Đối sánh ngang hàng 3 động cơ (F5 Seen, OmniVoice Seen, VieNeu Unseen) qua 5 kênh truyền trên cùng 15 người nói Test held-out (P2); "
        "(B) Đường cong DET thực đo trên cùng 13.735 mẫu thật (nguồn: benchmarks/v094_fair_benchmark_protocol.json).",
    )

    # Summary KPI Table (including NFR1 & Human Baseline)
    add_heading_subsection(doc, "1.2.3 Bảng Tổng Hợp KPI Nghiệm Thu Toàn Đề Tài (v0.9.4)")
    add_styled_table(
        doc,
        headers=["Mã KPI", "Mục tiêu cam kết", "Giao thức đo chuẩn", "Kết quả chính thức v0.9.4", "Trạng thái"],
        rows=[
            ("H1 (CH1 — Giảm nén)", "Giảm ≥ 30% EER nén vs. không tăng cường", "P1 (9.399 mẫu W05)", "−40,46% (AMR-NB) · −47,55% (G.711) · CI không chồng lấn", "ĐẠT"),
            ("H1 (CH1 — In-domain)", "In-domain EER ≤ 8,0% qua 5 codecs", "P2 (15.980 mẫu · 15 Test SPK)", "5,61% [2,98%–8,62%] · 5/5 codecs ≤ 6,11% · minDCF 0,3844", "ĐẠT"),
            ("H2 (CH2 — Unseen TTS)", "Unseen Zero-Shot TTS EER ≤ 15,0%", "P2 (1.120 VN) · P3 (955) · P4 (375)", "P2: 11,82% · P3: 12,00% · P4 (5 SPK): 6,90%", "ĐẠT"),
            ("NFR1 (Độ trễ thực)", "Trung vị độ trễ ≤ 3,0 giây (5–10s audio)", "30 lượt chuẩn & 140 lượt log SHA-256", "1,101 giây (chuẩn 30 ca) · 0,705 giây (log thực tế)", "ĐẠT"),
            ("Đối chứng Tai người", "Mốc cơ sở phân biệt trước khi có AI", "72 lượt nghe mù (Tuần 2)", "EER = 34,72% [24,75%–46,24%] · TB 5,31 giây", "Giảm > 6 lần"),
        ],
        col_widths=[1.15, 1.50, 1.35, 2.00, 0.70],
        highlight_row_pred=lambda idx, _: idx < 4,
    )

    # 1.3
    add_heading_section(doc, "1.3 Hệ Đo Lường Sinh Trắc Học Chuẩn Quốc Tế (Logit, APCER, BPCER, EER & minDCF)")
    add_foundation_primer(
        doc,
        process_name="Các thước đo chuẩn ISO/IEC 30107-3 và ASVspoof",
        why_needed="Accuracy thông thường sai lệch nặng khi tập dữ liệu mất cân bằng (ví dụ 86% thật / 14% giả); bài toán sinh trắc bắt buộc đo bằng EER, minDCF và cặp APCER/BPCER.",
        core_points=[
            "**Độc lập ngưỡng:** `EER` và `minDCF` đo năng lực phân tách nội tại của mô hình trên toàn trục ngưỡng.",
            "**Tại ngưỡng vận hành cố định (`θ = 0,0`):** `APCER(0)` (lọt lưới giả) và `BPCER(0)` (báo nhầm thật) phản ánh rủi ro triển khai thực tế.",
        ],
    )

    add_heading_subsection(doc, "1.3.1 Điểm Biên Logit Thô s(x) & Ngưỡng Quyết Định θ = 0,0")
    eq_logit = (
        omml_r("s(x) = ", normal=True)
        + omml_sub(omml_r("z"), omml_r("bonafide", normal=True))
        + omml_r(" − ", normal=True)
        + omml_sub(omml_r("z"), omml_r("spoof", normal=True))
        + omml_r("  ;   s(x) ≥ θ ⇒ Thật ,  s(x) < θ ⇒ Giả", normal=True)
    )
    add_omml_equation(
        doc,
        "Điểm biên Logit thô (Raw Logit Margin Score)",
        eq_logit,
        [
            ("z_bonafide, z_spoof", "Hai giá trị logit đầu ra trước Softmax của lớp Giọng Thật và Giọng Giả."),
            ("θ = 0,0", "Ngưỡng quyết định cố định mặc định của hệ thống; s > 0 nghiêng về thật, s < 0 nghiêng về giả."),
        ],
    )

    add_heading_subsection(doc, "1.3.2 Hai Tỷ Lệ Sai Số Chuẩn ISO/IEC 30107-3: APCER(θ) và BPCER(θ)")
    eq_apcer = (
        omml_r("APCER(θ) = ", normal=True)
        + omml_frac(
            omml_r("Số mẫu Giọng Giả có s(x) ≥ θ", normal=True),
            omml_sub(omml_r("N"), omml_r("spoof", normal=True)),
        )
        + omml_r(" × 100%", normal=True)
    )
    add_omml_equation(
        doc,
        "Tỷ lệ lọt lưới giả mạo APCER(θ) — Tương đương FAR",
        eq_apcer,
        [("APCER", "Attack Presentation Classification Error Rate — càng thấp, hệ thống chống lọt lừa đảo càng chặt.")],
    )

    eq_bpcer = (
        omml_r("BPCER(θ) = ", normal=True)
        + omml_frac(
            omml_r("Số mẫu Giọng Thật có s(x) < θ", normal=True),
            omml_sub(omml_r("N"), omml_r("bonafide", normal=True)),
        )
        + omml_r(" × 100%", normal=True)
    )
    add_omml_equation(
        doc,
        "Tỷ lệ báo nhầm người thật BPCER(θ) — Tương đương FRR",
        eq_bpcer,
        [("BPCER", "Bona Fide Presentation Classification Error Rate — càng thấp, trải nghiệm người dùng càng ít phiền toái.")],
    )

    add_heading_subsection(doc, "1.3.3 Tỷ Lệ Sai Số Cân Bằng EER & Đường Cong DET")
    eq_eer = (
        omml_r("EER = APCER(", normal=True)
        + omml_sub(omml_r("θ"), omml_r("EER", normal=True))
        + omml_r(") = BPCER(", normal=True)
        + omml_sub(omml_r("θ"), omml_r("EER", normal=True))
        + omml_r(")", normal=True)
    )
    add_omml_equation(
        doc,
        "Tỷ lệ sai số cân bằng EER (Equal Error Rate)",
        eq_eer,
        [("θ_EER", "Ngưỡng nội suy nơi APCER giao cắt BPCER trên đường cong DET; EER = 0% là phân tách hoàn hảo.")],
    )

    add_heading_subsection(doc, "1.3.4 Hàm Chi Phí Phát Hiện Tối Thiểu minDCF (Chuẩn ASVspoof / NIST)")
    eq_dcf = (
        omml_r("minDCF = ", normal=True)
        + omml_frac(
            omml_sub(omml_r("min", normal=True), omml_r("θ"))
            + omml_delim(
                omml_sub(omml_r("C"), omml_r("miss", normal=True))
                + omml_r(" · (1 − ", normal=True)
                + omml_sub(omml_r("P"), omml_r("spoof", normal=True))
                + omml_r(") · BPCER(θ) + ", normal=True)
                + omml_sub(omml_r("C"), omml_r("fa", normal=True))
                + omml_r(" · ", normal=True)
                + omml_sub(omml_r("P"), omml_r("spoof", normal=True))
                + omml_r(" · APCER(θ)", normal=True)
            ),
            omml_r("min", normal=True)
            + omml_delim(
                omml_sub(omml_r("C"), omml_r("miss", normal=True))
                + omml_r("(1 − ", normal=True)
                + omml_sub(omml_r("P"), omml_r("spoof", normal=True))
                + omml_r("), ", normal=True)
                + omml_sub(omml_r("C"), omml_r("fa", normal=True))
                + omml_sub(omml_r("P"), omml_r("spoof", normal=True))
            ),
        )
    )
    add_omml_equation(
        doc,
        "Hàm chi phí phát hiện tối thiểu chuẩn hóa minDCF (src/evaluation/metrics.py)",
        eq_dcf,
        [
            ("P_spoof = 0,05", "Xác suất tiên nghiệm gặp cuộc gọi giả trong thực tế (5% giả, 95% thật)."),
            ("C_miss = C_fa = 1,0", "Trọng số phạt chuẩn hóa dùng thống nhất trong toàn bộ benchmark của dự án."),
        ],
    )

    add_figure(
        doc,
        figs["fig1"],
        "Hình 1.3: (A) Phân phối điểm logit s(x) với hai vùng sai số APCER@0 và BPCER@0; "
        "(B) Giao điểm EER thực đo trên đường cong DET của Giao thức P2.",
    )

    # =========================================================================
    # CHƯƠNG 2
    # =========================================================================
    add_heading_part(doc, "PHẦN II: DỮ LIỆU ĐỐI XỨNG 1:1 & TIỀN XỬ LÝ TÍN HIỆU ÂM THANH (DSP)")
    add_heading_chapter(
        doc,
        "Chương 2",
        "Kiến Trúc Dữ Liệu Đối Xứng v0.9.4, Bộ Lọc 4 Cổng & Chống Rò Rỉ Tuyệt Đối",
    )

    add_heading_section(doc, "2.1 Ba Nguồn Giọng Thật & Phân Công Động Cơ TTS Đối Xứng 1:1")
    add_foundation_primer(
        doc,
        process_name="Phân hoạch nguồn dữ liệu và vai trò Seen/Unseen TTS",
        why_needed="Cân bằng quy mô giữa các họ sinh giọng giúp mạng học bản chất giả mạo thay vì học vẹt một bộ tổng hợp duy nhất.",
        core_points=[
            "**Giọng thật (`70.174` tệp trong `Voice_Final`):** VIVOS (65 SPK, 16 kHz), Mozilla Common Voice 8.0 tiếng Việt (419 SPK), và 6 tình nguyện viên thu âm trực tiếp có Phiếu đồng thuận.",
            "**Seen TTS đối xứng trong `v0.9.4`:** `F5-TTS-Vietnamese` (`6.170` tệp) + `OmniVoice CFM` (`6.445` tệp = 4.795 VIVOS + 1.225 CV + 425 SPK).",
            "**Unseen TTS (CH2):** `VieNeu-TTS v3 Turbo` (`6.445` tệp) bị loại **0%** khỏi Train/Dev của `v0.9.4` để kiểm định H2 khách quan.",
        ],
    )

    add_heading_section(doc, "2.2 Ba Rào Chắn Chống Rò Rỉ Dữ Liệu (0% Leakage) & Liên Kết base_utt")
    add_bullet_item(doc, "Người nói chỉ xuất hiện ở đúng 1 tập (`Train`: 100 SPK | `Dev`: 15 SPK | `Test P2`: 15 VIVOS SPK | `Nghiệm thu P4`: 5 SPK `SPK_0003..0007`). Trùng lặp chéo = `0%`.", "1. Speaker-Disjoint 100%")
    add_bullet_item(doc, "Lọc trùng câu thoại theo thứ tự ưu tiên `Test → Dev → Train` và tách riêng câu mồi tham chiếu (`ref/enroll`) khỏi câu kiểm thử (`eval`).", "2. Hard Text-Disjoint")
    add_bullet_item(doc, "Cả 5 biến thể codec của cùng một câu thoại chia sẻ chung khóa `base_utt`, đảm bảo 5 biến thể luôn rơi vào cùng một split.", "3. Liên kết cặp base_utt")

    add_heading_section(doc, "2.3 Bộ Lọc Chất Lượng Mẫu Giả 4 Cổng & Chuẩn Hóa Văn Bản Tiếng Việt")
    eq_wer = (
        omml_r("WER = ", normal=True)
        + omml_frac(omml_r("S + D + I", normal=True), omml_r("N", normal=True))
        + omml_r(" ≤ 15%   ;   CER ≤ 8%", normal=True)
    )
    add_omml_equation(
        doc,
        "Cổng 1 — Kiểm định độ rõ nội dung ASR (WER / CER)",
        eq_wer,
        [("S, D, I, N", "Số từ thay thế, xóa, chèn và tổng số từ chuẩn theo khoảng cách Levenshtein.")],
    )

    eq_cos = (
        omml_r("CosineSim(e_synth, e_enroll) = ", normal=True)
        + omml_frac(
            omml_r("e_synth · e_enroll", normal=True),
            omml_r("‖e_synth‖₂ · ‖e_enroll‖₂", normal=True),
        )
    )
    add_omml_equation(
        doc,
        "Cổng 2 — Kiểm định giống giọng ECAPA-TDNN 192 chiều",
        eq_cos,
        [("e_synth, e_enroll", "Vector nhúng giọng giả sinh ra và vector tâm của 4 câu thật đăng ký (ngưỡng sàn ≥ 0,4905).")],
    )

    add_styled_table(
        doc,
        headers=["Cổng lọc", "Tiêu chuẩn vượt qua", "Vai trò chống lỗi dữ liệu"],
        rows=[
            ("Cổng 1: ASR WER/CER", "WER ≤ 15%, CER ≤ 8%, không lặp vô hạn", "Loại mẫu AI đọc ngọng, nuốt chữ hoặc ảo giác từ."),
            ("Cổng 2: ECAPA-TDNN", "Cosine Sim ≥ T_spk (sàn 0,4905)", "Đảm bảo giọng giả thực sự giống người bị mạo danh."),
            ("Cổng 3: Signal Sanity", "Không NaN/Inf, RMS ≥ 0,01, Peak ≤ 0,999, ≥ 1,0s", "Loại tệp câm, vỡ tiếng (clipping) hoặc lỗi bộ giải mã."),
            ("Cổng 4: Ngữ điệu F0", "|ΔF0|/F0 ≤ 0,30, |ΔCV_F0| ≤ 0,12, dialect ≥ 0,65", "Đảm bảo tự nhiên thanh điệu và phương ngữ tiếng Việt."),
        ],
        col_widths=[1.40, 2.50, 2.80],
    )

    add_styled_paragraph(
        doc,
        "**Ranh giới chuẩn hóa văn bản (`src/vitruevoice/text_utils.py`):** Hàm `normalize_for_eval` (`NFC`, chuẩn hóa dấu thanh âm tiết mở `hoà → hòa` nhưng bảo toàn vần đóng `toàn`, `hoàng` và âm đầu `quý`, loại câu chứa số) **CHỈ dùng cho Cổng 1 WER/CER và lọc trùng văn bản**; prompt đưa vào TTS luôn giữ văn bản gốc.",
    )

    add_heading_section(doc, "2.4 Hệ Thống Manifest 19 Cột & Kho Lưu Trữ Voice_Final (103.189 Tệp)")
    add_styled_table(
        doc,
        headers=["Tệp Manifest (data/manifests_zalo/)", "Số dòng", "Thành phần chính", "Vai trò trong v0.9.4"],
        rows=[
            ("train_v8_f5_omni_with_spk1.csv", "54.400", "Bonafide + F5-TTS + OmniVoice + 175 dòng SPK_0001", "Tập Train chính thức Run 2 (0% 5-SPK, 0% VieNeu)."),
            ("train_v8_f5_omni_no_spk1.csv", "54.225", "Thuần dữ liệu công khai VIVOS + CV (không SPK_0001)", "Tập Train đối chứng Run 1."),
            ("dev_v8_f5_omni.csv", "12.405", "10.490 Bonafide + 960 F5 + 955 OmniVoice (15 Dev SPK)", "Chọn checkpoint, Early Stopping và hiệu chuẩn α."),
            ("test_indomain_v8_f5_omni.csv", "15.980", "13.735 Bonafide + 1.125 F5 + 1.120 OmniVoice (15 Test SPK)", "Đo P2 Seen In-domain qua 5 codecs (5,61% EER)."),
            ("test_indomain_zalo.csv", "15.980", "Cùng 13.735 Bonafide + 1.125 F5 + 1.120 Unseen VieNeu", "Đo P2 Unseen CH2 ngang hàng Test (11,82% EER)."),
            ("unseen_vieneu_benchmark.csv", "955", "191 câu gốc VieNeu-TTS × 5 codecs (15 Dev SPK)", "Đo P3 Cross-Corpus bổ trợ (12,00% EER)."),
        ],
        col_widths=[1.85, 0.65, 2.30, 1.90],
    )

    add_figure(
        doc,
        figs["fig2"],
        "Hình 2.1: Sơ đồ luồng dữ liệu đối xứng, 3 rào chắn chống rò rỉ và phân hoạch P1–P4 trong VieTrueVoice v0.9.4.",
    )

    # =========================================================================
    # CHƯƠNG 3
    # =========================================================================
    add_heading_chapter(
        doc,
        "Chương 3",
        "Tiền Xử Lý Tín Hiệu Số (DSP), Repeat Padding 64.000 Mẫu & 5 Kênh Nén",
    )

    add_heading_section(doc, "3.1 Giải Mã Đa Định Dạng Theo Magic Bytes Trên RAM & Tái Lấy Mẫu 16 kHz Mono")
    add_foundation_primer(
        doc,
        process_name="Chuẩn hóa đầu vào bất biến định dạng tệp trên RAM",
        why_needed="Tin nhắn thoại Zalo/Telegram/iOS dùng nhiều vỏ bọc (`.m4a`, `.ogg`, `.opus`, `.mp3`, `.amr`, `.wav`); đổi đuôi tệp giả mạo có thể gây lỗi hoặc tràn bộ nhớ.",
        core_points=[
            "**Nhận diện theo Magic Bytes (`audio_loader.py`):** Đọc header nhị phân (`RIFF`, `OggS`, `ftyp`, `ID3`, `#!AMR`), không tin phần mở rộng tên tệp.",
            "**FFmpeg Pipe In-Memory:** Giải mã trực tiếp trong RAM sang `float32` mono `16.000 Hz`, không ghi tệp tạm xuống ổ đĩa.",
        ],
    )

    add_heading_section(doc, "3.2 Cắt Khoảng Lặng P20, Điều Hòa Micro WebRTC & Repeat Padding 64.000 Mẫu")
    add_bullet_item(doc, "Tính năng lượng RMS theo khung 512 mẫu; cắt khoảng lặng dưới phân vị P20 kèm lề an toàn 150 ms để bỏ nhiễu đầu/cuối mà không cắt cụt phụ âm.", "1. RMS P20 Trimming")
    add_bullet_item(doc, "Luồng thu âm trình duyệt qua bộ lọc thông cao 80 Hz khử ù điện lưới và chuẩn hóa đỉnh để tránh nhiễu AGC/khử ồn WebRTC.", "2. WebRTC Conditioning")
    add_bullet_item(doc, "Với đoạn thoại `< 64.000` mẫu (4,0s), bắt buộc dùng **Repeat Padding (`np.tile`)** nối lặp liên tục; **CẤM Zero-Padding** vì vách đứt gãy về 0 tạo hài tần giả đánh lừa mạng đồ thị.", "3. Repeat Padding (STUBBORN_FACT)")

    add_heading_section(doc, "3.3 Chuẩn Hóa EBU R128 (−23 LUFS) & Z-Score Biên Độ")
    eq_zscore = (
        omml_r("x̂[t] = ", normal=True)
        + omml_frac(
            omml_r("x[t] − μ", normal=True),
            omml_sqrt(omml_sup(omml_r("σ"), omml_r("2", normal=True)) + omml_r(" + 10⁻⁷", normal=True)),
        )
    )
    add_omml_equation(
        doc,
        "Chuẩn hóa Z-Score đầu vào sóng âm 64.000 mẫu",
        eq_zscore,
        [("μ, σ", "Trung bình và độ lệch chuẩn biên độ từng cửa sổ; triệt tiêu sai lệch âm lượng micro to/nhỏ.")],
    )

    add_heading_section(doc, "3.4 Năm Cấu Hình Kênh Truyền & Tăng Cường Nhiễu RawBoost")
    add_styled_table(
        doc,
        headers=["Cấu hình kênh", "Chuẩn nén & Bitrate", "Tần số lấy mẫu & Băng thông", "Kịch bản thực tế mô phỏng"],
        rows=[
            ("clean_16khz", "PCM 16-bit không nén", "16 kHz · 50–8.000 Hz", "Âm thanh gốc phòng thu / micro trực tiếp."),
            ("aac_zalo_76k", "AAC-LC 76 kbps (.m4a)", "48→16 kHz · 60–7.800 Hz", "Zalo Profile A (tệp âm thanh đính kèm)."),
            ("opus_zalo_24k", "Opus 24 kbps (.ogg)", "16 kHz · 60–7.500 Hz", "Zalo Profile B & Telegram Voice Message."),
            ("g711_alaw", "G.711 A-law 64 kbps", "8→16 kHz · 300–3.400 Hz", "Tổng đài cố định PSTN / VoIP doanh nghiệp."),
            ("amr_nb", "AMR-NB 4,75–12,2 kbps", "8→16 kHz · 300–3.400 Hz", "Cuộc gọi SIM di động 2G/3G GSM."),
        ],
        col_widths=[1.15, 1.45, 1.75, 2.35],
    )
    add_styled_paragraph(
        doc,
        "**Tăng cường nhiễu `RawBoost` trực tuyến:** Kết hợp nhiễu tích chập tuyến tính/phi tuyến (`LnL`) mô phỏng méo loa–micro, nhiễu xung phụ thuộc tín hiệu (`ISD`) mô phỏng rớt gói mạng, và nhiễu cộng màu (`SSI`) mô phỏng tạp âm nền.",
    )

    add_figure(
        doc,
        figs["fig3"],
        "Hình 3.1: (A) Repeat Padding bảo toàn tính liên tục phổ so với Zero-Padding; (B) Băng thông giữ lại của 5 cấu hình kênh truyền.",
    )
