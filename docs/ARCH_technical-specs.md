# ARCH_technical-specs — Đặc Tả Kiến Trúc Hệ Thống & Kỹ Thuật

---

## 1. Bảng Tổng Quan Kiến Trúc Pipeline Kỹ Thuật (4 Chặng)

VieTrueVoice là hệ thống phân loại nhị phân độc lập từng mẫu âm thanh tiếng Việt nhằm phân biệt giữa **Giọng thật (`Bona fide` - nhãn `1`)** và **Giọng giả (`Spoof` - nhãn `0`)** truyền qua kênh thoại viễn thông và mạng xã hội bị nén suy hao (Opus, AMR-NB, G.711 A-law, lọc băng tần $8\text{ kHz}$).

Mốc vận hành hiện hành là v0.9.4. API và Bot ưu tiên `out/v0.9.4/best_model.pt` qua [bộ phân giải checkpoint](../src/app/server.py). WebGL nhận kết quả từ FastAPI. [Suy luận đa cửa sổ](LOGIC_preprocessing.md#v094-pooling) tạo điểm gộp và nhãn. Bảng bốn chặng bên dưới lưu các mốc kiến trúc W3–W8.

```mermaid
graph TD
    RawAudio[File Âm thanh / Luồng Byte RAM] --> Preprocess[Tiền xử lý: 16kHz Mono + EBU R128/Z-score + P20 Trimming + Repeat Pad 64k]
    Preprocess --> FeatureExt[Front-End: Wav2Vec 2.0 / SincConv]
    FeatureExt --> GraphModule[Back-End: Đồ thị Chú ý Không đồng nhất HS-GAL]
    GraphModule --> Classifier[Phân loại Tuyến tính: 2 Logits]
    Classifier --> Decision[Gộp điểm cửa sổ và áp dụng ngưỡng]
    Decision --> Output[Kết quả: Bona fide / Spoof + Độ tin cậy + Log SHA-256]
```

| Chặng Kỹ Thuật | Đầu Vào (Input) | Xử Lý Cốt Lõi (Core Process) | Đầu Ra (Output) |
| :--- | :--- | :--- | :--- |
| **1. Tạo & Chuẩn bị Dữ liệu (Must #1 - W3, W4)** | Dữ liệu khoa học VIVOS (65 spk) & Common Voice 8.0 (419 spk) + Bộ nghiệm thu độc lập 5 tình nguyện viên `SPK_0003`..`SPK_0007` (84 clips x 5 codecs = 420 clips + 375 clips Unseen VoiceStudio CFM Spoof cô lập 100% khỏi train/dev/test) + Văn bản kịch bản | Phân hoạch V12/V14/V20; clip đơn 3.5–7.5s (`allow_stitching=False`); sinh kép `DUAL_OUTPUT` (F5-TTS & VieNeu-TTS v3 Turbo); lọc 4 cổng (Gate 1–4 Label-Free Prosody); Hard Text-Disjoint; TelephonyCompressor | $\ge 1.000$ mẫu Bona fide + $\ge 2.000$ mẫu Spoof (độc lập $\approx 2:1$) + Manifests 18 cột (`pre_codec`), Paired Triplets 1:1:1 cho Eval |
| **2. Tiền xử lý & Augmentation (W4, W5)** | File âm thanh thô đa định dạng (24kHz / 48kHz / 16kHz, Stereo/Mono) | Chuyển Mono, Resample 16kHz, chuẩn hóa EBU R128 (-23 LUFS) / Z-score, cắt khoảng lặng (20th percentile), Cắt/Đệm 4s (64.000 mẫu), RawBoost + Nén Opus/AMR-NB/G.711/lọc 8kHz | Tensor Waveform chuẩn hóa $(1, 64000)$ mô phỏng lệch miền (domain shift) qua Zalo/PSTN/GSM |
| **3. Huấn luyện & Đối chứng (Must #2 - W5)** | Batch Tensor Waveform $(1, 64000)$ + Nhãn (`0`: Spoof, `1`: Bona fide) | Huấn luyện Baseline LFCC+GMM (`scripts/eval_gmm.py`) và 3 nhánh SSL-AASIST trên Kaggle GPU (`train_kaggle.ipynb`): Nhánh A (Clean, 4+60ep), Nhánh B0 (Codec, 4+20ep), Nhánh B (VieTrueVoice: Codec+RawBoost, 4+20ep). Weighted CE động $w_c = \frac{N}{2 \cdot N_c}$ (tập Train Dual-Seen ở v0.4.7+ bao gồm cả F5-TTS và VieNeu-TTS v3 Turbo, cô lập 100% Unseen VoiceStudio CFM). | Checkpoint `best_model_{A,B0,B}.pt` + Bảng đối chứng `h1_comparison.csv` ($\Delta\text{EER} \ge 30\%$) & `h2_unseen_tts.csv` ($\text{EER} \le 15\%$) |
| **4. Đánh giá, Triển khai & Kiểm chứng (Must #2, #3 - W5–W9)** | Đoạn thoại nghi ngờ (5–10s) từ Brutalist WebGL UI (`/`) hoặc chuyển tiếp qua Bot Telegram | Suy luận qua FastAPI / Docker + Log ẩn danh SHA-256; kiểm thử TDD CI xanh 100%, bộ AI Eval $\ge 30$ ca, đối chứng P1–P4 và 3 seed toàn tập (không thực hiện Pilot ngoài) | Giảm $\ge 30\%$ EER tập nén (H1), EER Unseen TTS $\le 15\%$ (H2), Trung vị độ trễ $\le 3$ giây (30 lần đo) |

---

## 2. Các Chỉ Số Nghiệm Thu Đích (Target KPIs & Giả Thuyết)

| Chỉ số | Mục tiêu KPI | Phương pháp & Bằng chứng nghiệm thu |
|--------|--------------|-----------------------------------|
| **Độ bền nén kênh thoại (CH1 / Giả thuyết H1)** | `Giảm >= 30% EER tương đối` trên tập nén | So sánh mô hình B (VieTrueVoice) với mô hình A (không tăng cường) trên G.711 A-law & AMR-NB; script `scripts/compare_h1.py` xuất `out/comparison_A_B/h1_comparison.csv` |
| **Độ bền công cụ lạ (CH2 / Giả thuyết H2)** | `EER <= 15%` trên Unseen TTS | Đánh giá mô hình B_zalo V7 trên công cụ Unseen TTS thuần Zero-Shot Voice Cloning là `VoiceStudio (OmniVoice CFM)` (cô lập 100% khỏi Train/Dev); đạt EER = **14.67%** $\le 15.0\%$ (PASS). Báo cáo chi tiết tại `docs/BENCHMARK_seen_vs_unseen_degradation.md` (kết quả khảo sát ban đầu trên VieNeu-TTS ở W05 lưu tại `out/comparison_A_B/h2_unseen_tts.csv`). |
| **Bóc tách đóng góp RawBoost (CH1 bổ trợ)** | Định lượng $\Delta\text{EER}$ và `ci_overlap` | So sánh mô hình B (Codec + RawBoost) với mô hình B0 (chỉ Codec) qua `scripts/compare_h1.py` |
| **Độ chính xác nội bộ (In-domain EER)** | `EER <= 8%` | Đánh giá trên tập kiểm thử nội bộ người nói chưa từng thấy (`test_indomain.csv`) |
| **Thời gian phản hồi (Latency - NFR1)** | `<= 3,0 giây (trung vị 30 lần)` | Đo độ trễ suy luận 30 lần liên tiếp trên đoạn thoại 5–10s; log ẩn danh SHA-256 lưu `benchmarks/latency_log.json` và bảng `benchmarks/latency_benchmark.csv` |

---

## 3. Kiến Trúc Huấn Luyện Hybrid & Môi Trường Đám Mây AWS

### Kiến Trúc Hybrid (Local Code <-> Kaggle GPU)
[Đợt kiểm chứng toàn tập ba seed](LOGIC_models.md#v094-full-training) chạy trên RTX 3050 Laptop GPU cục bộ. [Kết quả Test 15.980 tệp](STANDARDS_api-benchmarks.md#v094-full-retraining) là mốc đánh giá offline của đợt này.

1. **Máy Local**: Quản lý kho mã nguồn Git, viết kịch bản TDD bằng `pytest` (310/310 unit tests xanh 100%), đóng gói mã nguồn và kiểm soát ranh giới split.
2. **Kaggle GPU & Google Colab GPU (Tesla T4 16GB VRAM)**:
   - Kernel sinh dữ liệu: `nguyenthanhtai1959/vietrue-model-training` (V22) tạo ra `VieTrueVoice_data_processed.zip` (3.26 GB).
   - Kernel huấn luyện: `nguyenthanhtai1959/vietrue-ssl-training` nạp dữ liệu qua `kernel_sources: ["nguyenthanhtai1959/vietrue-model-training"]`.
   - Kernel fine-tuning Zalo: `deploy_zalo_train/train_zalo.ipynb` hỗ trợ triển khai kép tự động (Kaggle và Google Colab), đồng bộ mã nguồn qua Git clone (0% Base64), stream tải tệp dữ liệu 3.26 GB qua `ApiDownloadKernelOutputRequest` trực tiếp không phân trang, tiền sinh offline 500 mẫu bona fide trầm ($F_0 < 120$ Hz) và huấn luyện AM-Softmax $m=0.35$.
   - Tải kết quả về máy Local: `python manage_kaggle.py output` (lưu vào `./out/`).

### Hạ Tầng Đám Mây AWS & 2 Biện Pháp Bảo Mật (Course Package A)
- **Kiến trúc triển khai**: Container Docker trên **Amazon EC2** (G4dn/T3), lưu image trên **Amazon ECR**, lưu log ẩn danh trên **Amazon S3**, giám sát qua **AWS CloudWatch**.
- **Bộ tệp cấu hình triển khai hoàn chỉnh**:
  - `Dockerfile` & `docker-compose.yml`: Container hóa chuẩn Python 3.12-slim, non-root `appuser`, FFmpeg in-memory audio decoding (2 container cho môi trường Local/EC2).
  - `Dockerfile.deploy`, `docker-compose.deploy.yml`, `requirements-deploy.txt` & `scripts/run_vps.py`: Gói triển khai **VPS Free 24/7** đơn tiến trình (CPU PyTorch `whl/cpu`, chia sẻ 1 model duy nhất giữa FastAPI Web UI và Telegram Bot, dùng `src/models/wav2vec2_vn_config.json` + `torch.device("meta")` + `assign=True` tránh tải `1.44 GB` từ HuggingFace Hub, khóa mặc định `VTV_ENABLE_LIVE_CLONE=false`, `MALLOC_ARENA_MAX=2`).
  - `Dockerfile.hf`, `scripts/deploy_hf.py`, `vercel.json` & `src/app/static/js/config.js`: Cấu hình **Triển khai Công khai 0đ 3 Tầng**: (1) Private HF Model Hub giữ `best_model.pt` (`SHA-256` xác thực khi boot) và 5 mẫu `.wav`; (2) Public HF Spaces Docker (`UID 1000`, port `7860`, 16 GB RAM) chạy hợp nhất FastAPI + Telegram Bot qua `scripts/run_vps.py` với `VTV_CORS_ORIGINS` và `VTV_ENABLE_LIVE_CLONE=false` (`403`); (3) Vercel Static Frontend phục vụ WebGL UI, **ẩn hoàn toàn `CASE 03` và Chức năng 2 Clone giọng trực tiếp**, chỉ hiển thị `CASE 01`/`CASE 02` và Chức năng 1 Kiểm định giọng nói.
  - `scripts/aws_deploy_ec2.sh`: Script tự động cài đặt Docker, NVIDIA Container Toolkit, pull image từ Amazon ECR và khởi chạy.
  - `deploy/aws/s3_lifecycle_policy.json`: Cấu hình S3 Lifecycle tự động hủy vĩnh viễn tệp âm thanh tạm sau 1 ngày (Luật 91/2025/QH15).
  - `deploy/aws/iam_policy.json`: IAM Policy quyền tối thiểu (Least Privilege) cho EC2 Instance Role.
  - `deploy/aws/pricing_calculator_w08.md`: Dự toán chi phí AWS Pricing Calculator cho 100 / 1.000 / 10.000 users/ngày (Bảng 3.4).
- **2 Biện pháp Bảo mật bắt buộc (CP7 - W7)**:
  1. **Mã hóa truyền tải & Tự động xóa file tạm**: Cấu hình HTTPS/TLS và Server-Side Encryption kèm quy tắc **Amazon S3 Lifecycle** tự động xóa hủy vĩnh viễn dữ liệu thoại tạm ngay sau khi suy luận hoàn tất.
  2. **Quản lý quyền tối thiểu & Chống lạm dụng API**: Áp dụng **IAM Least Privilege**, giới hạn tần suất gọi API (**Rate Limiting**), kiểm tra nghiêm ngặt định dạng MIME và kích thước tệp đầu vào.
- **Ước tính chi phí vận hành**: Chi tiết tại `deploy/aws/pricing_calculator_w08.md`.

---

## 4. Phạm Vi Đánh Giá Độc Lập (Không Thực Hiện Pilot Ngoài)

- **Quyết định phạm vi (chốt 11/12/2026)**: Hạng mục **Thử nghiệm Pilot & Nghiệm thu độc lập với đơn vị bên ngoài (CLB An toàn thông tin HUTECH)** được chính thức **không thực hiện**.
- **Phương án đánh giá thay thế đã hoàn tất**: Đánh giá thực nghiệm trên 4 giao thức công bằng `P1–P4` (trong đó `P4` gồm 5 tình nguyện viên `SPK_0003`..`SPK_0007` cô lập khỏi Train/Dev), kiểm chứng huấn luyện toàn tập 3 seed (`42, 137, 2718`), kiểm thử đầu cuối Web UI / API / Bot Telegram và bộ đánh giá AI Eval 30 tình huống.

---

## 5. Quản Trị Đạo Đức Dữ Liệu & Bảo Mật Sinh Trắc Học

Tuân thủ nghiêm ngặt Luật Bảo vệ dữ liệu cá nhân 91/2025/QH15 và Nghị định 356/2025/NĐ-CP:
1. **Triệt tiêu PII**: Tuyệt đối không lưu tên thật, số điện thoại hoặc dữ liệu cá nhân định danh. Bắt buộc dùng mã ẩn danh `SPK_XXXX`.
2. **Xử lý trực tiếp trên RAM**: Đọc dữ liệu qua stream bộ đệm RAM (`io.BytesIO`) và xóa hủy file tạm ngay sau khi trả kết quả; ngăn chặn nguy cơ rò rỉ giọng nói sinh trắc học.
3. **Băm ẩn danh SHA-256**: Mọi bản ghi trong `benchmarks/latency_log.json` bắt buộc băm SHA-256 nội dung âm thanh thay cho tên file hoặc ID người dùng.
4. **Cam kết xóa hủy**: Xóa hủy vĩnh viễn toàn bộ dữ liệu sinh trắc học nguyên bản sau khi nghiệm thu bảo vệ đồ án (tháng 12/2026).

---

## 6. Mô Hình Đe Dọa & Giới Hạn Đã Biết (Threat Model & Known Limitations)

1. **Lỗ hổng tấn công hạ pitch sâu (Adversarial Pitch Shift Vulnerability)**:
   - Khi kẻ tấn công sử dụng thuật toán phase-vocoder hạ pitch sâu ($-6\text{ st}$), điểm của spoof F5-TTS bị đẩy từ $-30.81$ lên $+11.87$, làm ROC-AUC giảm từ $0.9895$ xuống $0.6717$, EER tăng lên $43.00\%$ và FAR đạt $62.0\%$. Mô hình hiện tại bị điểm mù trước dạng can thiệp pha này.
2. **Độ mong manh theo người nói trước biến đổi tín hiệu (Speaker-Dependent Fragility)**:
   - Mô hình nhạy cảm với các biến đổi pitch nhẹ ($\pm 2\text{ st}$), và có sự phân hóa cực đoan: trong khi 3 người nói đối chứng duy trì EER tốt ($4.0\% - 6.8\%$), thì `SPK_0007` sụp đổ toàn bộ $20/20$ clip xuống vùng điểm âm (Mean $-25$ đến $-29$).
3. **Độ nhạy cao với phân bổ phổ dị biệt (Spectral Outlier Fragility)**:
   - Tỷ lệ từ chối sai (FRR) rất cao trên các ca có phổ lệch cực đoan: lệch dải trầm như `SPK_0001` (FRR 73.3%, 95% Wilson CI: [48.0% – 89.1%], $e_{\text{low}} = 54.9\%$) hoặc lệch dải trung như `SPK_0007` ($e_{\text{mid}} = 84.3\%$).
4. **Giới hạn cỡ mẫu & Phạm vi kiểm định**:
   - Dữ liệu giọng trầm dựa trên 1 người ($N=1$, 15 clip) và 4 người đối chứng ($N=4$, 64 clip), chưa đủ để suy diễn thống kê toàn dân số. Toàn bộ thực nghiệm pitch-shift mới đo trên F5-TTS, chưa kiểm chứng trên VieNeu-TTS.
   - Thống nhất giải quyết bài toán độ bền vững ở Pha 5 bằng Data Augmentation 2 chiều (bộ lọc ngẫu nhiên + pitch/phase perturbation) thuần thuật toán, không thu thập thêm giọng tình nguyện viên.

---

*v0.4.7 — 2026-11-11*
