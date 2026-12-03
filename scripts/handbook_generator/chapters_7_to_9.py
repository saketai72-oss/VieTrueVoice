"""
Chapters 7 to 9: Deep Voice & Isolation Discipline, Fair Academic Benchmarks (P1-P4), and System Deployment.
Concise, zero verbose analogies, strictly faithful to benchmarks/v094_fair_benchmark_protocol.json and docs/LOGIC_models.md.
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
    add_styled_paragraph,
    add_styled_table,
    add_term_glossary,
)


def add_chapters_7_to_9(doc, figs: dict) -> None:
    """Render Part IV (Chapters 7, 8, 9) with publication-grade fair benchmark reporting."""
    add_heading_part(doc, "PHẦN IV: ĐỘ BỀN GIỌNG TRẦM, BENCHMARK HỌC THUẬT P1–P4 & TRIỂN KHAI HỆ THỐNG")

    # =========================================================================
    # CHƯƠNG 7
    # =========================================================================
    add_heading_chapter(
        doc,
        "Chương 7",
        "Độ Bền Giọng Trầm, Lỗ Hổng Dịch Cao Độ & Kỷ Luật Cô Lập 5 Tình Nguyện Viên",
    )

    add_heading_section(doc, "7.1 Phân Tích Giọng Trầm (F0), Tấn Công Dịch Cao Độ −6 Bán Cung & Tăng Cường")
    add_foundation_primer(
        doc,
        process_name="Giải quyết điểm mù cao độ mà không phá vỡ ranh giới dữ liệu",
        why_needed="Các mô hình huấn luyện giai đoạn đầu báo nhầm mạnh trên giọng trầm tự nhiên (SPK_0001) và sụp đổ trước spoof bị hạ cao độ bằng phase-vocoder.",
        core_points=[
            "**Bác bỏ giả thuyết F0 đơn biến:** Hạ cao độ sâu `−6 semitones` bằng phase-vocoder từng đẩy điểm spoof F5-TTS từ `−30,81` lên `+11,87` (`ROC-AUC: 0,9895 → 0,6717`, `EER = 43%`).",
            "**Cấm vá bằng offset tĩnh:** Cộng điểm cố định làm tăng lọt lưới giả toàn cục; phải giải quyết bằng tăng cường dữ liệu 2 chiều (`Pitch-Shift Augmentation` + mẫu giọng trầm offline).",
            "**Giới hạn đã biết:** Các mẫu nhạy phổ đặc thù (như `SPK_0003` trầm hoặc `SPK_0007` dải trung tập trung `84,3%`) vẫn cần được theo dõi theo lát cắt từng người nói.",
        ],
    )

    add_heading_section(doc, "7.2 Kỷ Luật Cô Lập 5 Tình Nguyện Viên Nghiệm Thu & Bài Học LOSO")
    add_bullet_item(
        doc,
        "Thử nghiệm tiền đăng ký `LOSO 4 Folds` (`48` lượt chạy) cho thấy huấn luyện trực tiếp trên nhóm tình nguyện viên làm tăng chuyển giao điểm dương nhưng đẩy `Dev EER` và `APCER` vượt trần an toàn (`0/4 Folds` đạt).",
        "Bằng chứng LOSO",
    )
    add_bullet_item(
        doc,
        "Khóa cứng **5 tình nguyện viên (`SPK_0003..0007`, `420` bonafide + `1.125` spoof = `1.545` tệp)** làm **Bộ Nghiệm Thu Độc Lập `P4`** — cô lập **100%** khỏi Train, Dev, `head_blend_a0.75`, `Platt Scaling` và chọn ngưỡng `θ = 0,0`.",
        "Niêm phong P4 (STUBBORN_FACT)",
    )
    add_bullet_item(
        doc,
        "Tình nguyện viên thứ 6 dư ngoài bộ nghiệm thu (`SPK_0001`, `175` dòng = 75 bonafide + 50 F5 + 50 OmniVoice, 0% VieNeu) được đưa vào tập Train `54.400` dòng (Run 2), đối chứng trực tiếp với Run 1 thuần công khai `54.225` dòng.",
        "Vai trò SPK_0001",
    )

    # =========================================================================
    # CHƯƠNG 8 — PUBLICATION-GRADE FAIR BENCHMARK SUITE (P1-P4)
    # =========================================================================
    add_heading_chapter(
        doc,
        "Chương 8",
        "Hệ Thống Benchmark Công Bằng Chuẩn Học Thuật (P1–P4) & Phân Tích Lỗi Định Lượng",
    )

    add_styled_paragraph(
        doc,
        "Toàn bộ bảng đo dưới đây tuân thủ 4 tiêu chuẩn báo cáo từ bộ tài liệu nền tảng trong `Docs/`: "
        "(1) **Tách rạch ròi giao thức & không trộn tập dữ liệu** (*AASIST* / *wav2vec 2.0*); "
        "(2) **Đối sánh ngang hàng `like-for-like`** trên cùng tập người nói và cùng tập mẫu thật; "
        "(3) **Báo cáo đủ `EER [95% CI]` + `minDCF` + `ROC-AUC` bên cạnh `APCER/BPCER@θ=0,0`** (*Hidden Technical Debt §7*); "
        "(4) **Phân rã lát cắt theo codec và từng người nói (*slice-by-slice*)** kèm tệp JSON nguồn tái lập (`benchmarks/v094_fair_benchmark_protocol.json`, `docs/LOGIC_models.md`).",
    )

    # Protocol Card
    add_heading_section(doc, "8.1 Thẻ Giao Thức Đánh Giá (Benchmark Protocol Cards P1–P4)")
    add_styled_table(
        doc,
        headers=["Mã", "Tên giao thức", "Cỡ mẫu (Bonafide / Spoof)", "Người nói & Tỷ lệ rò rỉ", "Nguồn dữ liệu / JSON"],
        rows=[
            ("P1", "CH1 Controlled Ablation (W05)", "9.399 mẫu eval (Paired Triplets 1:1:1)", "15 VIVOS Test SPK · 0% trùng Train", "test_indomain.csv · docs/LOGIC_models.md"),
            ("P2", "Test In-domain Ngang hàng 1-1 (Chính)", "13.735 Bona dùng chung · 1.125 F5 · 1.120 Omni · 1.120 Unseen VieNeu", "15 VIVOS Test SPK · 0% Train, 0% Dev", "test_indomain_v8_f5_omni.csv + test_indomain_zalo.csv"),
            ("P3", "OOD Dev Cross-Corpus (Bổ trợ)", "2.000 Bona Dev (400/codec) · 955 Unseen VieNeu", "15 Dev SPK (10 VIVOS + 5 CV) · 0% Train, 0% Test", "unseen_vieneu_benchmark.csv + dev_v8_f5_omni.csv"),
            ("P4", "Nghiệm thu Độc lập 5 Tình nguyện viên", "420 Bona · 375 F5 · 375 Omni · 375 Unseen VieNeu (1.545 tệp)", "SPK_0003..0007 · Cô lập 100% Train/Dev/Calib", "Voice_Final/SPK_Volunteers · v094_fair_benchmark_protocol.json"),
        ],
        col_widths=[0.42, 1.50, 1.75, 1.50, 1.53],
    )

    # 8.2 Table 8.1A (P1) & Table 8.1B (P2 Evolution)
    add_heading_section(doc, "8.2 Đối Chứng CH1 (P1) & Tiến Hóa Các Thế Hệ Mô Hình Trên Cùng Khung Test (P2)")

    add_heading_subsection(doc, "Bảng 8.1A — Kiểm chứng CH1 có kiểm soát trên Giao thức P1 (9.399 mẫu W05, không trộn tập P2)")
    add_styled_table(
        doc,
        headers=[
            "Mô hình / Nhánh thử nghiệm",
            "Front-end / # Tham số",
            "AMR-NB EER\n[95% CI]",
            "G.711 EER\n[95% CI]",
            "ΔEER tương đối\n(so với A)",
            "CI Overlap &\nKết luận H1",
        ],
        rows=[
            ("Baseline LFCC + GMM", "60-dim LFCC · ~0,12M", "Sụp đổ kênh 8 kHz", "Sụp đổ kênh 8 kHz", "Mốc phi học sâu", "Không đạt"),
            ("Nhánh A (Clean-Only)", "Wav2Vec2+AASIST · 94,85M", "28,06%\n[24,48%–32,30%]", "28,13%\n[23,00%–33,45%]", "0% (Baseline A)", "Mốc đối chứng"),
            ("Nhánh B0 (Chỉ Codec)", "Wav2Vec2+AASIST · 94,85M", "19,38%", "18,93%", "−30,93% / −32,71%", "ĐẠT (≥ 30%)"),
            ("Nhánh B (Codec + RawBoost)", "Wav2Vec2+AASIST · 94,85M", "16,70%\n[12,67%–20,81%]", "14,75%\n[10,52%–19,38%]", "−40,46% / −47,55%\n(B vs B0: −13,8% / −22,1%)", "False · ĐẠT XUẤT SẮC"),
        ],
        col_widths=[1.45, 1.25, 1.05, 1.05, 1.05, 0.85],
        highlight_row_pred=lambda idx, _: idx == 3,
    )

    add_heading_subsection(doc, "Bảng 8.1B — Tiến hóa V7 → V8.0 → v0.9.4 trên cùng khung Test P2 (15.980 mẫu Seen, Consensus Veto)")
    add_styled_table(
        doc,
        headers=[
            "Thế hệ mô hình\n(Cùng cấu hình Consensus Veto)",
            "Seen Pooled EER\n(F5 + Omni)",
            "F5-TTS EER\n(1.125 mẫu)",
            "OmniVoice EER\n(1.120 mẫu)",
            "minDCF\n(Pooled)",
            "APCER@0 / BPCER@0\n(Ngưỡng cố định 0,0)",
        ],
        rows=[
            ("V7 Best (Seen: F5 + VieNeu)", "13,72%", "6,17%", "19,88% (Unseen ở V7)", "0,9601", "12,78% / 15,10%"),
            ("V8.0 Legacy (Bán phần CFM)", "6,79%", "2,23%", "8,84%", "0,3067", "9,67% / 4,12%"),
            ("VieTrueVoice v0.9.4 (Chính thức)", "5,61% (5,63%*)", "2,81%", "7,95%", "0,3844", "4,99% / 6,71%"),
        ],
        col_widths=[1.65, 0.95, 0.95, 1.05, 0.75, 1.35],
        highlight_row_pred=lambda idx, _: idx == 2,
    )
    add_styled_paragraph(
        doc,
        "*Ghi chú kỹ thuật:* `5,61%` tính từ bản chuẩn hóa WAV kho `Voice_Final` (`v094_fair_benchmark_protocol.json`), khớp `5,63%` của `v8_1_test_indomain_15980.json` (sai khác `0,02%` do nội suy biên điểm rời rạc).",
        font_size=9.2,
        italic=True,
        color_rgb=(75, 85, 99),
    )

    # 8.3 Table 8.2 — AASIST Table 1 Style Matrix (3 Engines x 5 Codecs on P2)
    add_heading_section(doc, "8.3 Ma Trận Ngang Hàng 3 Động Cơ × 5 Codecs Trên P2 (Chuẩn AASIST Table 1)")
    add_styled_paragraph(
        doc,
        "Bảng 8.2 đặt ngang hàng **2 động cơ Seen** (`F5-TTS`, `OmniVoice CFM`) và **1 động cơ Unseen** (`VieNeu-TTS v3 Turbo`) trên **cùng 15 người nói Test held-out và cùng 13.735 mẫu thật** qua đủ 5 cấu hình kênh nén:",
    )
    add_styled_table(
        doc,
        headers=[
            "Động cơ TTS\n(Trên 13.735 Bona · 15 SPK)",
            "Clean\n16kHz",
            "Zalo AAC\n76k",
            "Zalo Opus\n24k",
            "G.711\n8kHz",
            "AMR-NB\n8kHz",
            "Pooled EER\n[95% CI]",
            "minDCF /\nROC-AUC",
            "APCER@0\n(Chặn%)",
        ],
        rows=[
            ("F5-TTS (Seen · 1.125)", "2,76%", "2,90%", "3,01%", "2,67%", "2,67%", "2,81%\n[1,16–4,96]", "0,3062 /\n0,9901", "1,51%\n(98,49%)"),
            ("OmniVoice (Seen · 1.120)", "7,59%", "7,35%", "8,93%", "8,48%", "6,48%", "7,95%\n[4,21–12,18]", "0,4407 /\n0,9701", "8,48%\n(91,52%)"),
            ("Seen Pooled (2.245)", "5,52%", "5,79%", "6,02%", "6,11%", "4,88%", "5,61%\n[2,98–8,62]", "0,3844 /\n0,9801", "4,99%\n(95,01%)"),
            ("VieNeu-TTS (Unseen · 1.120)", "10,94%", "13,05%", "11,16%", "12,13%", "11,61%", "11,82%\n[7,11–17,14]", "0,6317 /\n0,9481", "21,16%\n(78,84%)"),
        ],
        col_widths=[1.35, 0.56, 0.62, 0.64, 0.56, 0.60, 0.85, 0.74, 0.78],
        highlight_row_pred=lambda idx, _: idx in (2, 3),
    )

    # 8.4 Table 8.3 — Isolated 5-Speaker Acceptance (P4: Pooled + Macro + Per-Speaker)
    add_heading_section(doc, "8.4 Ma Trận Nghiệm Thu Độc Lập 5 Tình Nguyện Viên (P4 — 1.545 Tệp, Slice-by-Speaker)")
    add_styled_table(
        doc,
        headers=[
            "Người nói / Tổng hợp\n(Cô lập 100% Train/Dev)",
            "Bonafide Pass@0\n(BPCER@0)",
            "F5-TTS Seen\nChặn@0 / EER",
            "OmniVoice Seen\nChặn@0 / EER",
            "VieNeu Unseen\nChặn@0 / EER",
        ],
        rows=[
            ("SPK_0003 (100 bona · Trầm)", "81,00% (19,00%)", "100,0% / 2,67%", "100,0% / 8,00%", "100,0% / 3,00%"),
            ("SPK_0004 (70 bona)", "98,57% (1,43%)", "100,0% / 0,00%", "100,0% / 0,00%", "74,7% / 10,00%"),
            ("SPK_0005 (100 bona)", "100,00% (0,00%)", "100,0% / 0,00%", "78,7% / 14,67%", "100,0% / 0,00%"),
            ("SPK_0006 (50 bona)", "100,00% (0,00%)", "100,0% / 0,00%", "85,3% / 0,00%", "94,7% / 0,00%"),
            ("SPK_0007 (100 bona · Dải trung)", "98,00% (2,00%)", "100,0% / 1,00%", "53,3% / 18,00%", "93,3% / 5,33%"),
            ("Pooled 5 SPK (420 / 375×3)", "94,76% (5,24%)", "100,0% / 2,67%\n[0,0–4,8] · DCF 0,123", "83,47% / 11,82%\n[5,9–15,8] · DCF 0,530", "92,53% / 6,90%\n[2,0–11,2] · DCF 0,352"),
            ("Macro TB 5 người nói", "95,51% (4,49%)", "EER TB: 0,73%", "EER TB: 8,13%", "EER TB: 3,67%"),
        ],
        col_widths=[1.65, 1.15, 1.30, 1.30, 1.30],
        highlight_row_pred=lambda idx, _: idx >= 5,
    )

    add_figure(
        doc,
        figs["fig8"],
        "Hình 8.1: (A) Tiến hóa V7 → V8.0 → v0.9.4 qua 5 codecs trên P2 (15.980 mẫu); "
        "(B) Phân rã từng người nói (slice-by-slice) trên Bộ Nghiệm thu Độc lập P4 (5 SPK · 1.545 tệp).",
    )

    # 8.5 Quantitative Error Analysis & ML Technical Debt (wav2vec 2.0 App E + Sculley + SHAP)
    add_heading_section(doc, "8.5 Phân Tích Lỗi Định Lượng & Kiểm Soát Nợ Kỹ Thuật ML")
    add_bullet_item(
        doc,
        "Ở `P2`, `EER` của Unseen `VieNeu-TTS` là `11,82%` (`θ_EER = +6,81`), nhưng tại ngưỡng vận hành cố định `θ = 0,0`, `APCER` tăng lên `21,16%` (còn `BPCER` giữ thấp ở `6,71%`). Đây chính là bài toán *Fixed Thresholds in Dynamic Systems* (Sculley et al.): ngưỡng cố định ưu tiên bảo vệ người thật trước giọng lạ khi chưa hiệu chuẩn riêng.",
        "1. Độ lệch ngưỡng θ_EER vs. θ = 0,0",
    )
    add_bullet_item(
        doc,
        "Phân rã lát cắt bộc lộ đúng 2 điểm nóng: `SPK_0003` có `BPCER = 19,00%` (giọng trầm sát biên) và `SPK_0007` có `OmniVoice` lọt `46,7%` tại `θ = 0,0` (`EER = 18,00%`). Trên `P2`, người khó nhất với Unseen VieNeu là `VIVOSDEV11` (`EER = 17,62%`).",
        "2. Phân hóa theo người nói (Slice-by-Speaker)",
    )
    add_bullet_item(
        doc,
        "Trên `P2` Unseen VieNeu, `Zalo AAC 76k` (`13,05%`) và `G.711` (`12,13%`, chặn `75,00%`) khó hơn `Clean` (`10,94%`) và `AMR-NB` (`11,61%`) do lượng tử hóa MDCT/băng hẹp che mờ một phần nhiễu RVQ.",
        "3. Suy giảm theo kênh truyền",
    )
    add_bullet_item(
        doc,
        "Mọi phản hồi API/Web xuất kèm điểm từng cửa sổ thời gian (*Window Risk Attribution*), hồ sơ băng thông (`8 kHz` vs `16 kHz`), `F0` và đường cong `Platt Scaling` (tinh thần *SHAP* về minh bạch dự đoán), giúp người dùng không phải tin mù vào 1 nhãn đen.",
        "4. Minh bạch giải thích & Giảm >6 lần lỗi so với tai người",
    )

    # =========================================================================
    # CHƯƠNG 9
    # =========================================================================
    add_heading_chapter(
        doc,
        "Chương 9",
        "Triển Khai Hệ Thống, Kiến Trúc Docker 0 VNĐ & Bảo Mật Sinh Trắc Học",
    )

    add_heading_section(doc, "9.1 Kiến Trúc C4 Mức 2, Hai Chế Độ Web Lab & Telegram Bot")
    add_bullet_item(doc, "**FastAPI Backend (`src/app/server.py`):** 3 endpoint chính (`POST /api/v1/predict`, `POST /api/v1/clone-and-audit`, `GET /api/v1/samples`), nạp Singleton model `out/v0.9.4/best_model.pt` và xử lý 100% in-memory.", "API Suy luận")
    add_bullet_item(doc, "**Web Forensics UI (`/`):** Chế độ 1 (kiểm định đơn bản tải file/thu mic `< 1s` kèm Mel-Spectrogram & rủi ro cửa sổ) và Chế độ 2 (Live Zero-Shot OmniVoice CFM đối chiếu thời gian thực).", "Giao diện Web")
    add_bullet_item(doc, "**Telegram Bot (`src/app/bot.py`):** Tiếp nhận tin nhắn thoại ghi âm trực tiếp (`message.voice`, `OGG/Opus`) hoặc tệp tải lên (`message.audio`), giải mã trên RAM (`io.BytesIO`), áp dụng micro comfort dither `0,0012` (`-58 dBFS`) riêng cho `message.voice` để chống cổng khử nhiễu micro điện thoại (iOS/Android ANS) mà giữ nguyên `100%` chặn F5/OmniVoice/VieNeu, ghi log ẩn danh `SHA-256` kèm `window_scores` và trả nhãn + độ tin cậy hiệu chuẩn (`T = 6,0`).", "Bot Telegram")

    add_heading_section(doc, "9.2 Vận Hành Docker Cục Bộ 0 VNĐ & Áp Dụng Chuẩn AWS Gói A")
    add_styled_paragraph(
        doc,
        "Hệ thống đóng gói bằng `Dockerfile` (non-root `appuser`, Python 3.12-slim, FFmpeg) và `docker-compose.yml` gồm 2 container (`VieTrueVoice-api` cổng 8000 có `HEALTHCHECK`, volume checkpoint chỉ đọc `:ro`; `VieTrueVoice-bot` nối mạng nội bộ Docker Bridge, tách bí mật qua `.env`). Cấu hình sẵn sàng triển khai lên AWS EC2/ECR kèm chính sách S3 Lifecycle 1 ngày và IAM Least Privilege (`deploy/aws/`).",
    )

    add_heading_section(doc, "9.3 Bảo Mật Sinh Trắc Học Theo Luật 91/2025/QH15 & An Ninh STRIDE")
    add_styled_table(
        doc,
        headers=["Yêu cầu pháp lý / Mối đe dọa", "Biện pháp kỹ thuật triển khai trong VieTrueVoice"],
        rows=[
            ("Luật 91/2025/QH15 (Zero-Persistence)", "Đọc luồng byte trực tiếp trên RAM (`io.BytesIO`), xóa hủy tệp tạm ngay trong `finally`, không lưu audio thô."),
            ("Ẩn danh hóa nhật ký (PII)", "Toàn bộ `benchmarks/latency_log.json` chỉ ghi mã băm `SHA-256` của âm thanh, không lưu tên tệp hay User ID."),
            ("Giả mạo tệp đầu vào (Tampering)", "Kiểm tra Magic Bytes, giới hạn dung lượng/thời lượng, chặn đổi đuôi tệp độc hại."),
            ("Lạm dụng tài nguyên (DoS)", "Cố định tối đa 5 cửa sổ/lượt, Rate Limiting, non-root container và tắt debug ở production."),
        ],
        col_widths=[2.20, 4.50],
    )

    add_figure(
        doc,
        figs["fig9"],
        "Hình 9.1: Kiến trúc Docker Compose cục bộ 0 VNĐ (2 container non-root) và luồng xử lý Zero-Persistence trên RAM.",
    )
