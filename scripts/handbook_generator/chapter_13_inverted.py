"""
Chapter 13: Inverted Generalization Experiment (V7 vs V8.0 vs v0.9.4) & 5 Advanced Defense Q&As (Q23-Q27).
Concise, direct, zero verbose filler, synchronized 100% with P2/P3/P4 fair benchmark JSON.
"""

from __future__ import annotations

from scripts.handbook_generator.styles import (
    add_bullet_item,
    add_callout_box,
    add_defense_qa,
    add_foundation_primer,
    add_heading_chapter,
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
)


def add_chapter_13_inverted(doc, figs: dict) -> None:
    """Render Part VII / Chapter 13 concisely with exact fair P2/P3/P4 numbers."""
    add_heading_part(doc, "PHẦN VI: THỰC NGHIỆM HOÁN ĐỔI HAI CHIỀU (V7 vs. V8.0 vs. v0.9.4)")

    add_heading_chapter(
        doc,
        "Chương 13",
        "Thí Nghiệm Hoán Đổi Đối Xứng Seen/Unseen & 5 Câu Phản Biện Nâng Cao (Câu 23–27)",
    )

    # 13.1
    add_heading_section(doc, "13.1 Thiết Kế Hoán Đổi Hai Chiều V7 (Thuận) vs. v0.9.4 (Nghịch)")
    add_foundation_primer(
        doc,
        process_name="Kiểm chứng tính tổng quát hóa bất biến theo kiến trúc TTS",
        why_needed="Chứng minh hệ thống không phụ thuộc may rủi vào một động cơ Unseen duy nhất bằng cách đảo vai trò giữa họ Continuous Flow Matching (CFM) và họ Discrete Neural Codec (RVQ).",
        core_points=[
            "**Chiều thuận (V7 Best):** `Seen = {F5-TTS, VieNeu-TTS}` → `Unseen = OmniVoice CFM` (kết quả trên P2: OmniVoice bị lọt nặng, `EER = 19,88%`).",
            "**Chiều nghịch (`v0.9.4` Chính thức):** `Seen = {F5-TTS, OmniVoice CFM (6.445 tệp)}` → `Unseen = VieNeu-TTS v3 Turbo` (`EER = 11,82%` trên P2 ngang hàng, `12,00%` trên P3, `6,90%` trên P4).",
        ],
    )

    add_styled_table(
        doc,
        headers=["Cấu hình", "Seen TTS (Train/Dev)", "Unseen TTS (H2)", "Seen EER (P2)", "Unseen EER (P2 ngang hàng)", "Kết luận H2"],
        rows=[
            ("V7 Best (Thuận)", "F5-TTS + VieNeu-TTS", "OmniVoice CFM", "6,17% (F5)", "19,88% (1.120 Omni)", "Không đạt trên P2"),
            ("V8.0 Legacy (Bán phần)", "F5 + 1.000 OmniVoice", "VieNeu-TTS v3", "6,79% (Pooled)", "11,40% (P3 Dev)", "Đạt nhưng thiếu đối xứng"),
            ("v0.9.4 (Nghịch đối xứng)", "F5 + 6.445 OmniVoice", "VieNeu-TTS v3", "5,61% (Pooled)", "11,82% (1.120 VN) · P4: 6,90%", "ĐẠT TOÀN DIỆN (≤ 15%)"),
        ],
        col_widths=[1.25, 1.25, 1.05, 0.90, 1.25, 1.00],
        highlight_row_pred=lambda idx, _: idx == 2,
    )

    # 13.2
    add_heading_section(doc, "13.2 Cơ Chế Toán Học Gây Bất Đối Xứng Giữa CFM (ODE) và RVQ")
    add_heading_subsection(doc, "13.2.1 Quỹ đạo dòng liên tục (CFM ODE) của OmniVoice CFM")
    eq_ode = (
        omml_frac(omml_r("d", normal=True) + omml_sub(omml_r("x"), omml_r("t")), omml_r("dt", normal=True))
        + omml_r(" = ", normal=True)
        + omml_sub(omml_r("v"), omml_r("θ"))
        + omml_delim(omml_sub(omml_r("x"), omml_r("t")) + omml_r(", t, c", normal=True))
    )
    add_omml_equation(
        doc,
        "Phương trình vi phân dòng liên tục (Continuous Flow Matching ODE)",
        eq_ode,
        [("v_θ(x_t, t, c)", "Trường vận tốc liên tục sinh phổ mượt không có bước nhảy lượng tử → rất khó phát hiện nếu chưa từng xuất hiện trong tập Train (gây 19,88% EER ở V7).")],
    )

    add_heading_subsection(doc, "13.2.2 Sai số lượng tử hóa phần dư (RVQ) của VieNeu-TTS v3 Turbo")
    eq_rvq = (
        omml_r("e_RVQ = z − ", normal=True)
        + omml_r("Σ ", normal=True)
        + omml_sub(omml_r("q"), omml_r("k"))
        + omml_delim(omml_sub(omml_r("r"), omml_r("k−1")))
        + omml_r(" ≠ 0", normal=True)
    )
    add_omml_equation(
        doc,
        "Sai số lượng tử hóa phần dư đa tầng trong bộ mã hóa rời rạc (RVQ)",
        eq_rvq,
        [("q_k(r_{k-1})", "Mã lượng tử rời rạc ở tầng thứ k của NeuCodec 48 kHz; để lại vi nhiễu rời rạc có cấu trúc giúp mạng đã học CFM vẫn nhận ra miễn dịch chéo ở 11,82% EER (P2) và 6,90% EER (P4).")],
    )

    # 13.3
    add_heading_section(doc, "13.3 Huấn Luyện 2-Run & Chọn Trọng Số head_blend_a0.75")
    add_styled_table(
        doc,
        headers=["Biến thể V8.1", "Tập Train", "P3 Unseen VieNeu EER", "P4 5-SPK Bonafide Pass", "Ghi chú lựa chọn"],
        rows=[
            ("Run 1 (Public-Only)", "54.225 dòng (không SPK_0001)", "12,46%", "66,67% (84 gốc)", "Biên dịch âm mạnh trên giọng thu âm thực."),
            ("Run 2 (With SPK_0001)", "54.400 dòng (+175 SPK_0001)", "13,19%", "Cải thiện giọng trầm", "Giữ biểu diễn sâu nhưng vẫn lệch biên nhẹ."),
            ("v0.9.4 (head_blend_a0.75)", "Run 2 + Stage 3 Calib (α=0,75)", "12,00% (P2: 11,82%)", "94,76% (420 tệp 5 codecs)", "CHỌN PHÁT HÀNH CHÍNH THỨC."),
        ],
        col_widths=[1.45, 1.55, 1.15, 1.25, 1.30],
        highlight_row_pred=lambda idx, _: idx == 2,
    )

    add_callout_box(
        doc,
        "**Tóm tắt thực nghiệm hoán đổi:** Đưa 6.445 mẫu `OmniVoice CFM` vào tập Train giảm tương đối **`58,97%` EER toàn cục trên P2** (`13,72% → 5,61%`), "
        "hạ EER của OmniVoice từ `19,88%` xuống **`7,95%`** (chặn `91,52%`), đồng thời vẫn bảo toàn khả năng bắt Unseen `VieNeu-TTS` ở **`11,82%` EER (`P2`)** và **`6,90%` EER (`P4`)**.",
        title="GIÁ TRỊ KHOA HỌC CỦA THÍ NGHIỆM HOÁN ĐỔI HAI CHIỀU",
    )

    # 13.4 5 Advanced Q&As (Q23-Q27)
    add_heading_section(doc, "13.4 Năm Câu Hỏi Phản Biện Nâng Cao Về Hoán Đổi Hai Chiều (Câu 23 – Câu 27)")
    adv_qa = [
        (23, "Tại sao V7 học VieNeu nhưng thất bại trước OmniVoice (19,88%), còn v0.9.4 học OmniVoice lại bắt được VieNeu (11,82%)?",
         "Kiểm tra chiều sâu lý giải bất đối xứng toán học.",
         "Vì không gian dấu vết của CFM (liên tục, ít rác phổ) khó hơn và bao hàm bài toán tổng quát chặt hơn RVQ rời rạc.",
         "Mạng học trên RVQ chỉ dựa vào lỗi lượng tử hóa rời rạc nên bị mù trước quỹ đạo ODE trơn của CFM; ngược lại, mạng buộc phải học cấu trúc pha tinh vi của CFM vẫn dễ phát hiện nhiễu rời rạc của RVQ.",
         "Trên cùng P2 (15 Test SPK): V7 bị OmniVoice 19,88% EER, còn v0.9.4 hạ OmniVoice về 7,95% và giữ Unseen VieNeu ở 11,82% (P4: 6,90%)."),
        (24, "Đưa 6.445 mẫu OmniVoice vào huấn luyện có làm mất cân bằng dữ liệu không?",
         "Kiểm tra tính đối xứng dữ liệu.",
         "Không — 6.445 mẫu OmniVoice khớp tỷ lệ 1:1 với 6.170 F5-TTS và 6.445 VieNeu-TTS.",
         "Phân bổ đều cả 3 nguồn (VIVOS 4.795, CommonVoice 1.225, SPK 425) và 5 codecs, đảm bảo không có động cơ nào lấn át gradient.",
         "Kết quả P2 cân bằng giữa cả hai Seen: F5 EER = 2,81%, OmniVoice EER = 7,95%, Pooled = 5,61%."),
        (25, "Pha trộn head_blend_a0.75 có phải là chỉnh tay kết quả trên tập Test không?",
         "Kiểm tra nghiêm ngặt chống Test-set overfitting.",
         "Tuyệt đối không — hệ số α = 0,75 được quét chọn 100% trên tập Dev độc lập (12.405 mẫu).",
         "Tập Test P2 (15.980 mẫu) và Bộ 5 SPK P4 (1.545 tệp) chỉ chạy đánh giá 1 lần sau khi đã khóa cứng checkpoint v0.9.4.",
         "Minh chứng: P4 hoàn toàn chưa từng lộ mặt vẫn đạt 94,76% Bonafide Pass và 6,90% EER trên Unseen VieNeu."),
        (26, "Tại sao APCER@0 của Unseen VieNeu trên P2 là 21,16% dù EER là 11,82%?",
         "Kiểm tra hiểu biết giữa ngưỡng EER và ngưỡng vận hành cố định.",
         "Do phân phối điểm của động cơ lạ dịch sang phải một chút (θ_EER = +6,81) so với ngưỡng cố định θ = 0,0.",
         "Theo *Hidden Technical Debt §7*, luôn phải báo cáo song song EER (năng lực phân tách) và APCER@0 (vận hành thực tế).",
         "Trên hệ thống thực tế, dải điểm [0, +8] được gắn cờ Vùng Biên (Borderline) để nhắc người dùng xác minh chéo thay vì kết luận chủ quan."),
        (27, "Nếu xuất hiện động cơ TTS thế hệ mới hơn nữa sau đồ án, hệ thống nâng cấp ra sao?",
         "Kiểm tra khả năng bảo trì và mở rộng dài hạn.",
         "Chỉ cần sinh bổ sung mẫu qua pipeline lọc 4 cổng + 5 codecs và chạy tinh chỉnh Giai đoạn 3 (hoặc Pha 2 nhẹ) mà không phải xây lại hệ thống.",
         "Kiến trúc tách rời giữa dữ liệu manifest 19 cột, backbone Wav2Vec2 và đầu phân loại head_blend giúp cập nhật nhanh ít chi phí GPU.",
         "Quy trình tự động hóa hoàn chỉnh kèm 395/395 unit tests và bộ đo chuẩn P1–P4 giúp kiểm tra hồi quy chỉ trong vài phút."),
    ]
    for q_num, q_txt, intent, s1, s2, s3 in adv_qa:
        add_defense_qa(doc, q_num, q_txt, intent, s1, s2, s3)
