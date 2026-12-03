"""
Chapters 10 to 12: Real-Time Latency Optimization (NFR1), 22 Concise Defense Q&As (v0.9.4), and Research Taxonomy.
Concise, direct, zero verbose filler, synchronized 100% with P1-P4 fair benchmarks.
"""

from __future__ import annotations

from scripts.handbook_generator.styles import (
    add_bullet_item,
    add_defense_qa,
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


def add_chapters_10_to_12(doc, figs: dict) -> None:
    """Render Part V & VI (Chapters 10, 11, 12) concisely."""
    add_heading_part(doc, "PHẦN V: TỐI ƯU ĐỘ TRỄ (NFR1), 22 CÂU PHẢN BIỆN & TỪ KHÓA NGHIÊN CỨU")

    # =========================================================================
    # CHƯƠNG 10
    # =========================================================================
    add_heading_chapter(
        doc,
        "Chương 10",
        "Tối Ưu Độ Trễ Suy Luận Thời Gian Thực (NFR1 ≤ 3,0 Giây)",
    )

    add_heading_section(doc, "10.1 Phân Rã Độ Trễ Toàn Trình & 4 Kỹ Thuật Tối Ưu")
    eq_lat = (
        omml_sub(omml_r("T"), omml_r("total", normal=True))
        + omml_r(" = ", normal=True)
        + omml_sub(omml_r("T"), omml_r("decode", normal=True))
        + omml_r(" + ", normal=True)
        + omml_sub(omml_r("T"), omml_r("dsp", normal=True))
        + omml_r(" + ", normal=True)
        + omml_sub(omml_r("T"), omml_r("gpu_batch", normal=True))
        + omml_r(" + ", normal=True)
        + omml_sub(omml_r("T"), omml_r("pool_cal", normal=True))
        + omml_r(" ≤ 3,0 s", normal=True)
    )
    add_omml_equation(
        doc,
        "Phương trình ngân sách độ trễ toàn trình (End-to-End Latency Budget)",
        eq_lat,
        [
            ("T_decode + T_dsp", "Giải mã FFmpeg trên RAM + cắt P20 + trích tối đa 5 cửa sổ 64.000 mẫu."),
            ("T_gpu_batch", "1 lượt forward duy nhất mini-batch (K, 64000) trong torch.inference_mode()."),
        ],
    )

    add_bullet_item(doc, "Khởi tạo mô hình Singleton lúc bật server và chạy 1 tensor giả làm ấm CUDA context, loại bỏ độ trễ khởi động 4–6 giây ở truy vấn đầu tiên.", "1. Singleton & Pre-warming")
    add_bullet_item(doc, "Giải mã đa định dạng trực tiếp qua ống dẫn RAM (`io.BytesIO` / FFmpeg pipe), triệt tiêu I/O đọc ghi ổ đĩa.", "2. In-Memory FFmpeg Pipe")
    add_bullet_item(doc, "Gộp tối đa 5 cửa sổ thành 1 batch `(5, 64000)` chạy song song GPU thay vì vòng lặp tuần tự 5 lần.", "3. Mini-Batch Vectorization")
    add_bullet_item(doc, "Dùng Compact AASIST (`d_graph = 64`, ~0,45M tham số) + `torch.inference_mode()` giải phóng đồ thị đạo hàm.", "4. Compact Graph & Inference Mode")

    add_heading_section(doc, "10.2 Kết Quả Thực Đo Độ Trễ Hệ Thống v0.9.4")
    add_styled_table(
        doc,
        headers=["Nguồn đo", "Số lượt", "Trung vị (Median)", "P90 / Trung bình", "Mục tiêu NFR1", "Kết luận"],
        rows=[
            ("Benchmark chuẩn 30 lần (`latency_benchmark.csv`)", "30", "1,101 giây", "1,152 s (P90)", "≤ 3,0 giây", "ĐẠT (nhanh ~2,7×)"),
            ("Log thực tế ẩn danh (`latency_log.json`)", "140", "0,705 giây", "0,790 s (TB)", "≤ 3,0 giây", "ĐẠT (nhanh ~4,3×)"),
            ("Suy luận thuần GPU RTX 3050 (batch 5 cửa sổ)", "30", "0,066 giây", "0,068 s (P90)", "≤ 3,0 giây", "ĐẠT (nhanh ~45×)"),
        ],
        col_widths=[2.15, 0.55, 1.00, 1.00, 0.90, 1.10],
        highlight_row_pred=lambda idx, _: True,
    )

    # =========================================================================
    # CHƯƠNG 11 — 22 CÂU HỎI PHẢN BIỆN NGẮN GỌN, SẮC BÉN (3 BƯỚC)
    # =========================================================================
    add_heading_chapter(
        doc,
        "Chương 11",
        "22 Câu Hỏi Phản Biện Trọng Tâm Trước Hội Đồng (Chuẩn 3 Bước · v0.9.4)",
    )
    add_styled_paragraph(
        doc,
        "Mỗi câu trả lời giữ đúng 3 bước ngắn gọn (**Chốt kết luận → Bản chất kỹ thuật → Bằng chứng số đo `P1`–`P4`**) để trả lời mạch lạc trong 45–60 giây.",
    )

    qa_list = [
        (1, "Vì sao không dùng Accuracy mà dùng EER và minDCF?", "Kiểm tra hiểu biết đo lường sinh trắc học.",
         "Accuracy bị bóp méo nặng khi lớp mất cân bằng (P2 có 86% thật, 14% giả); chuẩn ASVspoof bắt buộc dùng EER và minDCF.",
         "EER đo giao điểm APCER = BPCER độc lập ngưỡng; minDCF phạt bất đối xứng theo xác suất tiên nghiệm P_spoof = 0,05.",
         "v0.9.4 công bố đồng thời cả hai: P2 Seen EER = 5,61%, minDCF = 0,3844, kèm APCER@0 = 4,99% và BPCER@0 = 6,71%."),
        (2, "Huấn luyện tăng cường kênh nén có thực sự giảm EER không? Giảm bao nhiêu?", "Kiểm chứng trực diện Giả thuyết H1 (CH1).",
         "Có — giảm rất mạnh và có ý nghĩa thống kê trên cả hai kênh băng hẹp 8 kHz.",
         "Tăng cường Codec giúp mạng thích nghi mất phổ > 3,4 kHz; RawBoost bổ sung méo phi tuyến và tạp âm đường truyền.",
         "Trên P1 (9.399 mẫu): AMR-NB giảm 40,46% (28,06% → 16,70%) và G.711 giảm 47,55% (28,13% → 14,75%), CI 95% không chồng lấn; v0.9.4 trên P2 đạt 5,61% (5/5 codecs ≤ 6,11%)."),
        (3, "Tập giọng đo Unseen TTS (CH2) gồm những gì và có ngang tập Test In-domain không?", "Soi tính công bằng thiết kế đối chứng H2.",
         "Đồ án đo công bằng ngang hàng 100% trên đúng 15 người nói Test In-domain (P2) bên cạnh 2 mốc bổ trợ P3 (Dev) và P4 (5 SPK).",
         "Dùng chung cùng 13.735 mẫu thật (15 VIVOS Test SPK, 0% Train/Dev) để so ngang 1.120 Unseen VieNeu với 1.125 F5 và 1.120 OmniVoice.",
         "Unseen VieNeu-TTS đạt EER = 11,82% trên P2 (5/5 codecs ≤ 13,05%, Macro 6,71%), 12,00% trên P3 (955 Dev) và 6,90% trên P4 (5 SPK) — đều ĐẠT ≤ 15,0%."),
        (4, "Vì sao bắt buộc dùng Repeat Padding thay cho Zero-Padding?", "Kiểm tra nền tảng DSP.",
         "Zero-Padding tạo vách đứt gãy biên độ về 0 làm sinh hài tần giả trong bộ lọc CNN/Transformer.",
         "Repeat Padding (`np.tile`) duy trì tính liên tục phổ–thời gian đủ 64.000 mẫu (4,0s @ 16 kHz).",
         "Áp dụng nhất quán trên toàn bộ pipeline tiền xử lý và khóa kiểm thử tự động trong 395/395 unit tests."),
        (5, "Tại sao dùng Wav2Vec 2.0 tiếng Việt thay vì XLS-R đa ngôn ngữ hay LFCC+GMM?", "Kiểm tra lựa chọn kiến trúc Front-end.",
         "Wav2Vec 2.0 tiền huấn luyện 250 giờ tiếng Việt nắm chắc 6 thanh điệu bản địa với chi phí VRAM phù hợp GPU 4 GB.",
         "LFCC+GMM sụp đổ khi mất băng tần > 3,4 kHz; XLS-R 300M quá nặng cho mục tiêu suy luận thời gian thực ≤ 3s.",
         "SSL-AASIST v0.9.4 (94,85M tham số) đạt EER 5,61% trên P2 với thời gian GPU chỉ 66 ms/lượt."),
        (6, "Đồ thị dị thể HS-GAL trong AASIST khác gì CNN 2D thông thường?", "Kiểm tra hiểu biết kiến trúc Back-end.",
         "CNN chỉ quét cục bộ theo cửa sổ cố định; HS-GAL mô hình hóa tương quan toàn cục giữa các vùng tần số và thời gian bất kỳ.",
         "Hai đồ thị con G_s (tần số) và G_t (thời gian) nối chéo qua chú ý dị thể và nút chủ Master Node để gom dấu vết vocoder.",
         "Kết hợp Wav2Vec2 + Compact AASIST (0,45M tham số) bắt chặt cả nhiễu rời rạc RVQ (VieNeu) lẫn nhiễu pha liên tục (CFM)."),
        (7, "Vì sao phải huấn luyện 2 pha và phân tầng LR (1e-6 vs 1e-5)?", "Kiểm tra kỹ thuật tối ưu học sâu.",
         "Mở khóa Wav2Vec 2.0 ngay từ đầu với LR lớn sẽ gây quên thảm khốc tri thức âm học tiếng Việt.",
         "Pha 1 đóng băng SSL (lr=1e-4) để làm ấm AASIST; Pha 2 mở toàn mạng với lr_ssl = 1e-6 (nhỏ hơn 10 lần back-end).",
         "Giữ vững tổng quát hóa OOD: EER Unseen VieNeu đạt 11,82% (P2) thay vì overfit trên 20%."),
        (8, "Vì sao cấm dùng WeightedRandomSampler cùng Weighted Cross-Entropy?", "Kiểm tra tránh lỗi huấn luyện kinh điển.",
         "Dùng đồng thời gây bù trừ kép (double penalty), đẩy quá mức sang lớp thiểu số và làm lệch biên quyết định.",
         "Chỉ dùng trọng số lớp động w_c = N / (2·N_c) tính trực tiếp từ tần suất tập Train.",
         "Quy định là STUBBORN_FACT và có unit test kiểm tra trực tiếp công thức `loss_weights_from_counts`."),
        (9, "Cơ chế AM-Softmax (s=30, m=0,20) giúp ích gì so với Cross-Entropy thường?", "Kiểm tra hiểu biết hàm mất mát.",
         "Tạo biên góc phạt cộng tính m = 0,20 ép vector giọng thật và giả tách xa nhau hơn trên siêu cầu đơn vị.",
         "Giảm vùng giao thoa logit quanh 0, hạn chế rò rỉ các mẫu giả chất lượng cao (OmniVoice CFM).",
         "Giảm FAR@0 mạnh ở các thế hệ V4–v0.9.4 và đẩy Seen OmniVoice lên chặn 91,52% trên P2."),
        (10, "head_blend_a0.75 làm gì và tại sao không dùng hẳn Run 2 nguyên bản?", "Kiểm tra hiểu biết kỹ thuật Giai đoạn 3.",
         "Nội suy trọng số đầu phân loại W = 0,25·W_Phase2 + 0,75·W_HeadOnly để khử dịch chuyển biên âm mà không mất sức phân tách.",
         "Đóng băng 100% backbone SSL, chỉ tinh chỉnh head trên 5.100 mẫu cân bằng rồi pha trộn với α = 0,75 chọn trên Dev.",
         "Đưa P2 EER về 5,61% và nâng Bonafide Pass trên 5 SPK độc lập lên 94,76% (giữ Unseen VieNeu 6,90% EER)."),
        (11, "Tại sao thay Max-Pooling bằng Consensus Asymmetric Veto?", "Kiểm tra hiểu biết hậu xử lý suy luận.",
         "Max-Pooling dễ bị đánh lừa khi mẫu giả có 1 cửa sổ im lặng/nhiễu cho điểm dương; Mean-Pooling lại phạt nhầm người thật.",
         "Chỉ phủ quyết khi min(S) < −12,0 VÀ cửa sổ cao nhì s_(K−1) < +6,0 (không đủ 2 cửa sổ đồng thuận giọng thật).",
         "Trên P2 (15.980 mẫu): EER giảm từ 8,33% (Max) và 6,24% (Mean) xuống 5,63%; APCER@0 giảm hơn 2 lần (11,76% → 4,99%)."),
        (12, "Vì sao không giữ ngưỡng EER tối ưu mà khóa cứng θ = 0,0?", "Kiểm tra tư duy vận hành thực tế (Sculley §7).",
         "θ_EER thay đổi theo từng động cơ tấn công (F5: −10,0; Omni: +2,96; VieNeu: +6,81) — không thể biết trước công cụ kẻ tấn công.",
         "Khóa θ = 0,0 kết hợp vùng biên Borderline [−8, +8] giúp quyết định nhất quán, minh bạch và tránh dò ngưỡng trên Test.",
         "Tại θ = 0,0: P2 chặn 95,01% Seen (BPCER 6,71%); P4 Bonafide 94,76%, F5 100%, VieNeu 92,53%."),
        (13, "Platt Scaling (T = 6,0 · k = 0,1667) và kẹp [0,1%, 99,9%] giải quyết vấn đề gì?", "Kiểm tra chuẩn hiệu chuẩn xác suất.",
         "Sigmoid thô biến điểm s = +5 thành 99,3% gây ảo giác chắc chắn tuyệt đối trên các ca biên.",
         "Ước lượng T = 6,0 theo Balanced-NLL trên 12.405 mẫu Dev v0.9.4 (T* = 5,45) và kẹp biên NIST không bao giờ báo 100%.",
         "Đồng bộ trên API, Web UI và Telegram Bot; điển hình s = +15 báo 92,4%, biên |s| ≤ 8 giữ < 80%."),
        (14, "Làm sao đảm bảo 0% rò rỉ dữ liệu giữa Train, Dev, Test và 5 tình nguyện viên?", "Kiểm tra Data Hygiene.",
         "Áp dụng đồng thời 3 rào chắn: Speaker-Disjoint, Hard Text-Disjoint và khóa cặp `base_utt` qua 5 codecs.",
         "Kiểm tra tự động tập giao speaker = 0% và tập giao câu thoại chuẩn hóa = 0% giữa các split; 5 SPK P4 cô lập 100%.",
         "Xác nhận qua `verify_kaggle_output.py` và kiểm toán đối chứng: 0/100 SPK Train trùng Dev, Test P2 hay 5 SPK P4."),
        (15, "Vì sao loại bỏ Kokoro-TTS khỏi tập nghiệm thu Zero-Shot H2?", "Kiểm tra hiểu biết bản chất mô hình TTS.",
         "Kokoro-TTS là multi-speaker preset cố định, không hỗ trợ nhân bản Zero-Shot từ audio tham chiếu của nạn nhân.",
         "Giả thuyết H2 kiểm định kịch bản lừa đảo mạo danh giọng người thân thực thụ (Zero-Shot Voice Cloning).",
         "Đồ án dùng đúng 3 động cơ Zero-Shot: F5-TTS, OmniVoice CFM và VieNeu-TTS v3 Turbo."),
        (16, "Vì sao không đưa 5 tình nguyện viên vào tinh chỉnh để tăng Pass Rate lên 100%?", "Kiểm tra đạo đức nghiên cứu & tránh leakage.",
         "Đưa tập nghiệm thu vào tinh chỉnh sẽ phá hủy giá trị kiểm định độc lập (Data Leakage).",
         "Thử nghiệm LOSO 4 Folds đã chứng minh tinh chỉnh trên nhóm nhỏ làm tăng APCER toàn cục (0/4 Folds đạt an toàn).",
         "5 SPK `SPK_0003..0007` được giữ sạch 100% (1.545 tệp P4); chỉ SPK_0001 dư ngoài danh sách tham gia Train Run 2."),
        (17, "Điểm yếu lớn nhất hiện tại của mô hình v0.9.4 là gì?", "Kiểm tra tính trung thực khoa học (Error Analysis).",
         "Ba hạn chế chính: (1) dịch cao độ −6 st bằng phase-vocoder, (2) lệch ngưỡng θ=0 trên Unseen VieNeu, (3) phân hóa cá nhân.",
         "Khi hạ −6 st, phổ bị bẻ pha làm ROC-AUC tụt mạnh; trên P4, `SPK_0003` (giọng trầm) có BPCER 19% và `SPK_0007` lọt 46,7% OmniVoice.",
         "Tất cả đều được công bố minh bạch trong Chương 7–8 (bảng P4 slice-by-speaker) và hướng khắc phục bằng augmentation pha."),
        (18, "Hệ thống xử lý giọng nói sinh trắc học thế nào để tuân thủ Luật 91/2025/QH15?", "Kiểm tra đạo đức & pháp lý dữ liệu.",
         "Áp dụng kiến trúc Zero-Persistence 100% trên RAM và ẩn danh tuyệt đối bằng SHA-256.",
         "Âm thanh tải qua `io.BytesIO`, giải mã qua FFmpeg pipe, xóa bộ đệm tức thì; không lưu file gốc hay PII trong log.",
         "`benchmarks/latency_log.json` chỉ chứa mã băm SHA-256 và độ trễ; 6 tình nguyện viên đều có Phiếu đồng thuận tách 3 mục đích."),
        (19, "Làm sao đạt độ trễ trung vị 0,7–1,1s (< 3,0s) khi chạy mạng Wav2Vec 2.0 95M tham số?", "Kiểm tra kỹ thuật tối ưu hệ thống.",
         "Nhờ 4 tối ưu: Singleton pre-warming, giải mã RAM không chạm đĩa, gộp batch 5 cửa sổ 1 lượt GPU và `inference_mode`.",
         "Chạy 1 mini-batch `(5, 64000)` tận dụng song song hóa nhân CUDA thay vì gọi tuần tự 5 lần.",
         "Đo chuẩn 30 lần đạt trung vị 1,101s; 140 lượt thực tế đạt 0,705s; suy luận GPU thuần chỉ 66 ms."),
        (20, "Vì sao triển khai Docker cục bộ 0 VNĐ thay vì treo AWS EC2 24/7 trong giai đoạn đồ án?", "Kiểm tra tư duy chi phí & Cloud Architecting.",
         "Tối ưu chi phí sinh viên về 0 VNĐ nhưng vẫn giữ 100% kiến trúc sẵn sàng cloud chuẩn AWS Gói A.",
         "Đóng gói đủ `Dockerfile` non-root, `docker-compose.yml`, IAM Least Privilege, S3 Lifecycle 1 ngày và bảng giá AWS 3 mức tải.",
         "Hệ thống chạy ổn định cục bộ và có thể đẩy lên ECR/EC2 bằng 1 script `scripts/aws_deploy_ec2.sh` khi thương mại hóa."),
        (21, "Chuẩn hóa văn bản tiếng Việt trong Cổng 1 có làm hỏng dấu thanh hay prompt TTS không?", "Kiểm tra chi tiết xử lý ngôn ngữ Việt.",
         "Không — `normalize_for_eval` chỉ đổi dấu thanh ở âm tiết mở (`hoà → hòa`) và KHÔNG BAO GIỜ chạy lên prompt TTS.",
         "Bảo toàn tuyệt đối vần đóng (`toàn`, `hoàng`, `khoảng`) và âm đầu `qu*` (`quý`, `quỳ`); prompt TTS giữ văn bản gốc.",
         "Được khóa cứng thành STUBBORN_FACT và kiểm thử tự động tại `tests/test_paired_triplets.py`."),
        (22, "Kết quả của hệ thống vượt trội thế nào so với tai người bình thường?", "Kiểm tra giá trị thực tiễn của đề tài.",
         "Giảm tỷ lệ sai số hơn 6 lần và rút ngắn thời gian xác minh hơn 5 lần so với thính giác con người.",
         "Tai người dễ bị đánh lừa bởi ngữ điệu tự nhiên của Zero-Shot TTS và chịu áp lực tâm lý trong cuộc gọi khẩn cấp.",
         "Human Baseline (72 lượt nghe mù): EER = 34,72%, TB 5,31s; VieTrueVoice v0.9.4: EER = 5,61% (P2), trung vị 0,705–1,101s."),
    ]
    for q_num, q_txt, intent, s1, s2, s3 in qa_list:
        add_defense_qa(doc, q_num, q_txt, intent, s1, s2, s3)

    # =========================================================================
    # CHƯƠNG 12
    # =========================================================================
    add_heading_chapter(
        doc,
        "Chương 12",
        "Hệ Thống Từ Khóa Nghiên Cứu (7 Trục) & Tài Liệu Nền Tảng",
    )

    add_heading_section(doc, "12.1 Bảng 7 Trục Từ Khóa Nghiên Cứu Cốt Lõi")
    add_styled_table(
        doc,
        headers=["Trục công nghệ", "Từ khóa học thuật trọng tâm"],
        rows=[
            ("1. Anti-Spoofing & ASVspoof", "Audio Deepfake Detection, Logical Access (LA), Countermeasure (CM), ISO/IEC 30107-3"),
            ("2. Self-Supervised Speech", "wav2vec 2.0, HuBERT, XLS-R, Vietnamese Self-Supervised Representations"),
            ("3. Graph Neural Back-end", "AASIST, RawGAT-ST, Heterogeneous Stacking Graph Attention (HS-GAL), Master Node"),
            ("4. Telephony & Augmentation", "RawBoost (LnL/ISD/SSI), Narrowband 8 kHz, G.711 A-law, AMR-NB, Opus, AAC-LC MDCT"),
            ("5. Zero-Shot TTS & Vocoders", "Continuous Flow Matching (CFM), Discrete Neural Codec (RVQ), F5-TTS, OmniVoice, VieNeu-TTS"),
            ("6. Calibration & Metrics", "Equal Error Rate (EER), min t-DCF, Speaker-Cluster Bootstrap CI, Platt Scaling, DET Curve"),
            ("7. ML Systems & Privacy", "Hidden Technical Debt, Slice-by-Slice Evaluation, Zero-Persistence RAM, Biometric Privacy"),
        ],
        col_widths=[1.85, 4.85],
    )

    add_heading_section(doc, "12.2 Năm Tài Liệu Nền Tảng Đã Áp Dụng Trực Tiếp Vào Sổ Tay")
    add_styled_table(
        doc,
        headers=["Tài liệu gốc (Docs/)", "Đóng góp trực tiếp vào VieTrueVoice & Sổ tay"],
        rows=[
            ("Jung et al. (ICASSP 2022) — AASIST", "Kiến trúc HS-GAL + chuẩn trình bày bảng EER/minDCF theo từng tấn công & Ablation."),
            ("Baevski et al. (NeurIPS 2020) — wav2vec 2.0", "Front-end tự giám sát + chuẩn đối sánh ngang hàng (like-for-like) & Error Analysis."),
            ("Sculley et al. (NeurIPS 2015) — Hidden Technical Debt", "Tách ngưỡng cố định θ=0 vs EER, slice-by-slice metrics, kiểm soát tái lập & cấu hình."),
            ("Lundberg & Lee (NeurIPS 2017) — SHAP", "Tư duy minh bạch dự đoán (Window Risk Attribution, Platt Calibration, Human Baseline)."),
            ("Aurélien Géron — Hands-On ML", "Kỷ luật tách sạch Train/Dev/Test (0% leakage) và ước lượng bất định Bootstrap CI."),
        ],
        col_widths=[2.55, 4.15],
    )
