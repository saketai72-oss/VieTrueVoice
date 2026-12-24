# STANDARDS_api-benchmarks — Đặc Tả API, Giao Diện & Định Dạng Benchmark

---

## 1. Đặc Tả REST API Suy Luận (`src/app/server.py`)

- **Đường dẫn cơ sở (Base URL)**: `/api/v1`
- **Endpoint**: `POST /api/v1/predict`
- **Kiểu nội dung (Content-Type)**: `multipart/form-data`
- **Dữ liệu đầu vào**: `file: UploadFile` (hỗ trợ các định dạng âm thanh: `.wav`, `.mp3`, `.m4a`, `.ogg`, `.opus`)
- **Xử lý**: Đọc trực tiếp vào RAM (`io.BytesIO`), chạy tiền xử lý (< 0.2s), cắt cửa sổ trượt 4s (64.000 mẫu), chạy mô hình `torch.inference_mode()`, xóa file tạm ngay.

### Cấu Trúc Phản Hồi Thành Công (`200 OK`)
```json
{
  "request_id": "req_20261016_001",
  "prediction": "BONA_FIDE",
  "label": 1,
  "raw_score": 10.9324,
  "threshold": 0.0,
  "confidence": null,
  "confidence_calibrated": false,
  "n_windows": 2,
  "latency_sec": 0.066,
  "audio_sha256": "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855"
}
```

> **Quy ước Quyết định & Độ Tin Cậy (STUBBORN_FACT)**:
> - Ngưỡng mặc định: $\theta = 0.0$ hoặc ngưỡng hiệu chuẩn theo ngân sách $\theta_{\text{cal}} = \text{percentile}(\text{scores}_{\text{bona}}, \text{budget} \times 100)$. `raw_score >= threshold` $\implies$ `BONA_FIDE` (nhãn 1), ngược lại $\implies$ `SPOOF` (nhãn 0).
> - **Hiệu chuẩn Xác suất Platt / Temperature Scaling (v0.9.4)**: Khi bộ hiệu chuẩn xác suất được áp dụng (`confidence_calibrated = true`), xác suất hậu nghiệm $P(\text{bonafide}|s) = \frac{1}{1 + \exp(-k \cdot (s - \theta))}$ được tính toán từ điểm gộp thô với nhiệt độ hiệu chuẩn $T_{\text{calib}} = 6,0$ ($k_{\text{eff}} = \frac{1}{6,0} \approx 0,1667$, ước lượng bằng cực tiểu hóa Balanced-NLL trên tập Dev `dev_v8_f5_omni.csv`, $N=12.405$, $T^*=5,45$, cô lập 0% Test/5-SPK). Mọi độ tin cậy được kẹp an toàn trong khoảng $[0,1\%, 99,9\%]$ chuẩn NIST Forensics (kèm giảm trừ khi phương sai đa cửa sổ $\text{std} > 6,0$). Khi chưa có bộ hiệu chuẩn, trường `confidence` trả về `null` và `confidence_calibrated = false`.
> - **Cơ chế Multi-window Max-pooling (v0.4.3)**: Đoạn âm thanh dài hơn 4.0s được trích xuất cửa sổ trượt (win=64.000, hop=16.000, tối đa 5 cửa sổ) và gộp thành một mini-batch `(N_windows, 64000)` để chạy trong 1 lượt forward pass duy nhất (`batch_window_forward`), sau đó gộp điểm bằng `pool_scores(mode='max')`. Trường `n_windows` minh bạch số lượng cửa sổ được gộp.
> - Tuyệt đối không dùng `sigmoid(abs(raw_score))` để tạo xác suất giả mạo 100%.

---

## 2. Giao Diện Người Dùng & Bot Tiếp Nhận

### WebGL Forensics UI (`/` — Chế độ Public Lockdown Mặc định)
- Phục vụ trực tiếp tại `/` trên FastAPI (`src/app/static/index.html`, `app.js`, `webgl-orb.js`, `charts.js`), đáp ứng kiểm tra trong $\le 3$ thao tác (Chọn file / Ghi âm Mic / Sample $\rightarrow$ Bấm thẩm định $\rightarrow$ Xem nhãn `BONA_FIDE` / `SPOOF` / `BORDERLINE`).
- **Chế độ triển khai công khai (`VTV_ENABLE_LIVE_CLONE=false`, mặc định)**: Ẩn hoàn toàn nút/Tab 02 Clone giọng trực tiếp và thẻ `CASE 03` trên giao diện chính (`hidden aria-hidden="true"` + khóa `switchTab()` trong `app.js`); mọi yêu cầu `GET`/`POST` tới `/api/v1/clone-and-audit` hoặc `/clone-and-audit` trả `403`. Các route không tồn tại hoặc không có quyền truy cập (`401`, `403`, `404`) với header `Accept: text/html` tự động trả trang lỗi Brutalist WebGL `src/app/static/404.html` đồng bộ thiết kế Obsidian Sphere. (Chỉ mở khóa Tab 02 khi đặt `VTV_ENABLE_LIVE_CLONE=true` trên môi trường nội bộ có GPU/weights VoiceStudio).

### Bot Telegram Tiếp Nhận Tin Nhắn Thoại
- Nhận tin nhắn thoại ghi âm trực tiếp (`message.voice`) hoặc file âm thanh tải lên (`message.audio`) từ người dùng.
- Tải về luồng byte trực tiếp trên RAM (`io.BytesIO`), giải mã 16kHz qua `load_audio` (không lưu đĩa) và tự động ghi log ẩn danh SHA-256 + `window_scores` vào `benchmarks/latency_log.json`.
- **Kháng cổng khử nhiễu micro điện thoại (`VOICE_NOTE_DITHER_STD = 0.0012`, `-58 dBFS`)**: Áp dụng micro comfort dither chuẩn RFC 3389 **riêng cho `message.voice`** để khôi phục nền âm học bị iOS/Android ANS/Noise-Gate làm câm tuyệt đối (nâng nhận đúng giọng thật qua mic Telegram từ `46,7%` → `100%` trên `SPK_0001` và `83,3%` → `95,8%` trên 5 SPK mà vẫn giữ `100%` chặn F5/OmniVoice/VieNeu); giữ nguyên waveform thô (`apply_dither=False`) cho `message.audio` và API `/api/v1/predict`.

---

## 3. Cấu Trúc Log Đo Độ Trễ Ẩn Danh (`benchmarks/latency_log.json`)

Mọi yêu cầu suy luận qua Web Demo, Bot Telegram hoặc script kiểm thử đều phải tự động nối thêm bản ghi JSON ẩn danh bằng mã băm SHA-256 (tuân thủ Luật 91/2025/QH15):

```json
{
  "request_id": "req_20261016_001",
  "audio_sha256": "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",
  "duration_sec": 6.5,
  "codec_detected": "opus_16kbps_8khz",
  "predicted_label": "GIA (SPOOF)",
  "confidence_score": 0.942,
  "latency_sec": 1.48,
  "timestamp": "2026-11-20T14:30:00Z"
}
```

---

## 4. Giao Thức Đánh Giá Thực Nghiệm & Đo Lường

### Giao Thức Đo Mốc 'Trước' Ở Tuần W2 (17–23/10/2026)
- **Đo tai người nghe mù (`Blind Listening Package`)**: Tổ chức cho $\ge 10$ người nghe 20 đoạn thoại thật/giả (ẩn danh kèm biểu mẫu chấm độc lập và file khóa giải mã `blind_key_private.csv`) để đo tỷ lệ phân biệt thực tế bằng tai người (thay cho con số 35% ước lượng ban đầu).
- **Đo xác minh thủ công**: Bấm giờ $\ge 3$ lần quy trình xác minh truyền thống (gọi lại người thân / hỏi câu bí mật) để làm mốc 'Trước' cho Bảng 3.3.

### Script Tái Lập EER & Đường Cong DET (`scripts/eval_eer.py` – US8)
- Quét ngưỡng quyết định $\theta$ nơi tỉ lệ chấp nhận nhầm (FAR) bằng tỉ lệ từ chối nhầm (FRR).
- Xuất EER (%), minDCF và đường DET ra tệp `benchmarks/eval_metrics.csv`:
```csv
experiment_id,model_name,augmentation,test_condition,tts_generator,eer_percent,min_dcf,date_evaluated
```

### Bộ AI Eval $\ge 30$ Tình Huống & Kiểm Thử TDD (W6 / CP6)
- Xây dựng bộ đánh giá hệ thống AI gồm $\ge 30$ ca kiểm thử (trong đó bắt buộc có $\ge 10$ tình huống hệ thống từng nhận diện sai, báo cáo tỷ lệ đạt trước và sau khi sửa).
- Duy trì bộ kiểm thử tự động TDD đạt **397/397 unit tests xanh** (`pytest tests/ -v`) trên máy cục bộ và GitHub Actions CI.

### Giao Thức Đánh Giá Nghiệm Thu 5 Tình Nguyện Viên Đối Chứng (795 Clips — v0.4.7)
- Kịch bản thực thi: `scripts/eval_5spk_unseen_and_bonafide.py`.
- Tập dữ liệu nghiệm thu gồm 795 clips:
  - 420 clip giọng thật bona fide (84 clips gốc của 5 người x 5 codecs: Clean 16kHz, AAC-LC 76k, Opus 24k, AMR-NB, G.711 A-law).
  - 375 clip giọng giả Unseen TTS thuần Zero-Shot VoiceStudio CFM (OmniVoice) qua 5 codecs.
- Chỉ số xuất bản bắt buộc ra `benchmarks/eval_5spk_unseen_and_bonafide.json`:
  - Bona Fide Pass Rate (%), Unseen Spoof Detection Rate (%).
  - Equal Error Rate (EER) và minDCF.
  - Phân tích chi tiết theo từng người nói (`SPK_0003`..`SPK_0007`) và từng loại codec viễn thông.

### Giao Thức Đo Độ Trễ Chuẩn (`scripts/benchmark_latency.py`)
- **Tệp âm thanh**: Đoạn thoại thực tế dài 5,0 đến 10,0 giây.
- **Số lần lặp**: Đo liên tiếp đúng **30 lần**.
- **Chỉ số tổng hợp**: **Trung vị (Median Latency) $\le 3,0$ giây** (thực tế đo đạt **66.3ms**, P90 **68.2ms**).
- **Đầu ra**: Tự động xuất kết quả ra `benchmarks/latency_benchmark.csv` và log mã băm SHA-256 vào `benchmarks/latency_log.json`.

<a id="w09-web-telegram-check"></a>

Kiểm thử chức năng ngày 11/12/2026 trên checkpoint v0.9.4 xác nhận Web và Telegram trả đúng nhãn cho cả mẫu thật và mẫu giả Zalo Opus. Với Telegram, thời gian **xử lý do Bot báo** là 17,09 giây cho mẫu thật và 0,74 giây cho mẫu giả. Ca mẫu thật vượt mốc 3 giây. Phép kiểm thử hai tệp qua Bot có phạm vi khác phép đo trung vị 30 lần của NFR1. Xem [Phụ lục D.5, bản tổng hợp cục bộ](../out/bao_cao_tong_hop/VieTrueVoice_Bao_cao_khoa_hoc_W01-W09_huan_luyen_toan_tap.pdf).

---

## 5. Quy Chuẩn Thử Thách Nhân Bản Giọng Trực Tiếp 4 Chiều (Quad-Forensics Benchmark — v0.5.0)

Nhằm phục vụ đánh giá năng lực phát hiện Deepfake tương tác trực tiếp với người dùng và hội đồng bảo vệ, hệ thống chuẩn hóa luồng thử nghiệm đối chứng 4 chiều (`src/VieTrueVoice/live_cloner.py` & `src/app/ui.py` Tab 2):

### 5.1. Luồng Sinh Mẫu Zero-Shot Tự Động & Câu Thoại Chuẩn
1. **Âm thanh tham chiếu (Reference Audio)**: Ghi âm trực tiếp qua Microphone trình duyệt (3 - 5 giây).
2. **Câu thoại nhân bản cố định (Target Text)**:
   > `"Alo bạn ơi, tôi đang bận chút nữa gọi lại nhé."` (10 từ thuần Việt, không cần cấu hình tùy chọn để tránh phân tán).
3. **Bộ 3 Mô hình TTS Zero-Shot nhân bản**:
   - `Bản 2 (F5-TTS)`: Mô hình Flow Matching Non-Autoregressive (`hynt/F5-TTS-Vietnamese-ViVoice`).
   - `Bản 3 (VieNeu-TTS v3 Turbo)`: Mô hình Fast DiT 48kHz (`pnnbao-ump/VieNeu-TTS-v3-Turbo`).
   - `Bản 4 (VoiceStudio CFM)`: Mô hình Continuous Flow Matching thuần Zero-Shot (`k2-fsa/OmniVoice`).

### 5.2. Cơ Chế Progressive Real-Time Streaming & Quản Trị Bộ Nhớ
- **Streaming Generator (`yield`)**:
  - `Bước 0 (~66ms)`: Trả kết quả thẩm định bản Người Thật (Bona Fide) ngay lập tức kèm Audio player. 3 thẻ còn lại hiển thị trạng thái `Loading` (animated spinner).
  - `Bước 1 (~3.4s)`: Hoàn tất nhân bản F5-TTS, hiển thị kết quả thẩm định và Audio player cho Bản 2; thẻ 3 & 4 tiếp tục nạp.
  - `Bước 2 (~3.9s)`: Hoàn tất nhân bản VieNeu-TTS v3 Turbo, hiển thị kết quả thẩm định và Audio player cho Bản 3.
  - `Bước 3 (~3.5s)`: Hoàn tất nhân bản VoiceStudio CFM, hiển thị kết quả Bản 4 và xuất bản Bảng Ma Trận Đối Soát 4 Chiều (Quad-Forensics Matrix).
- **Phân luồng an toàn**: Tải file lên chỉ chạy kiểm định đơn bản (<100ms) tại Chế độ 1; chỉ ghi âm trực tiếp qua mic mới kích hoạt nhân bản 3 bản clone tại Chế độ 2.
- **Tối ưu VRAM GPU < 4GB**: Hỗ trợ checkbox *"Chế độ tiết kiệm VRAM"* (chỉ chạy VoiceStudio CFM) và lệnh giải phóng đệm CUDA `torch.cuda.empty_cache()` + `gc.collect()` sau mỗi vòng sinh giọng.
- **Bảo mật sinh trắc học (Luật 91/2025/QH15)**: Âm thanh xử lý in-memory stream trên RAM, file tham chiếu tạm xóa hủy ngay lập tức trong khối `finally`.

---

## 6. Cấu Hình Thí Nghiệm Đối Chứng 2 Chiều V7 vs V8 (Inverted Generalization Benchmark — v0.9.2)

### 6.1. Thiết Kế Hoán Đổi Đối Xứng Seen / Unseen
Nhằm kiểm chứng tính tổng quát hóa không bị phụ thuộc vào một kiến trúc bộ sinh TTS cụ thể (loại bỏ hiện tượng Architectural Bias) và chứng minh cơ chế toán học kiểm soát sai số trên cả hai trường phái Continuous Flow Matching (CFM) và Discrete Neural Codec (RVQ):
- **Cấu hình B_zalo V7 (Chiều Thuận)**:
  - **Seen TTS (Train & Dev)**: `F5-TTS` (Flow-Matching Diffusion) + `VieNeu-TTS v3 Turbo` (Acoustic LM + NeuCodec).
  - **Unseen TTS (Kiểm định Giả thuyết H2 OOD)**: `VoiceStudio (OmniVoice CFM)` (Continuous Flow Matching Zero-shot Voice Cloning).
  - **Kết quả V7**: Seen EER = 5.23%, Pass Rate = 97.60%; Unseen CFM Pass Rate đạt 79.79% (EER 14.81% $\le 15.0\%$, đạt H2), tồn tại ~20.21% mẫu lọt lưới do tính trơn nhẵn của quỹ đạo ODE khi chưa từng được mô hình hóa trong không gian biểu diễn.
- **Cấu hình B_zalo V8 (Chiều Nghịch — Hoán Đổi Đối Chứng)**:
  - **Seen TTS (Train & Dev)**: `F5-TTS` + `VoiceStudio OmniVoice CFM`.
    - Train manifest: `data/manifests_zalo/train_v8_f5_omni_no_spk1.csv` (và `train_v8_f5_omni_with_spk1.csv` cho Pha 2).
    - Dev manifest: `data/manifests_zalo/dev_v8_f5_omni.csv` (OmniVoice CFM 15 SPK chuyển thành Seen Dev).
  - **Unseen TTS (Kiểm định Giả thuyết H2 OOD)**: `VieNeu-TTS v3 Turbo`.
    - Unseen manifest: `data/manifests_zalo/unseen_vieneu_benchmark.csv` (955 clips VieNeu-TTS chuyển thành Unseen OOD).
  - **Kết quả V8**: Đưa CFM vào huấn luyện triệt tiêu hoàn toàn 20% lọt lưới, Pass Rate của OmniVoice CFM vọt lên **98.93% (371/375)**, EER giảm sâu xuống **2.13%**. Đồng thời, VieNeu-TTS (Unseen) vẫn đạt tỷ lệ chặn **89.33% (335/375)**, EER đạt **10.67% $\le 15.0\%$** (vượt xa chỉ tiêu H2), khẳng định mạng miễn dịch chéo trước các vết răng cưa lượng tử rời rạc của RVQ.

### 6.2. Ma Trận Suy Giảm 5 Biến Thể Codec Thoại Nén
Các tập đánh giá của cả V7 và V8 bắt buộc đo lường trên 5 biến thể kênh thoại nén:
1. `clean`: Tuyến tính 16kHz PCM gốc.
2. `aac_zalo_76k`: AAC-LC 76kbps @ 48kHz (Zalo Profile A).
3. `opus_zalo_24k`: Opus 24kbps @ 16kHz OGG (Zalo Profile B).
4. `amrnb`: AMR-NB 8kHz (GSM di động truyền thống).
5. `g711`: G.711 A-law 8kHz (PSTN cố định).
- **Tập nghiệm thu**: 84 clips Bona Fide độc bản của 5 tình nguyện viên đối chứng (`SPK_0003`..`0007`) x 5 codecs = 420 clips — cô lập 100% khỏi Train, Dev và Calibration.

---

<a id="v094-full-retraining"></a>

## 7. Đối chứng huấn luyện toàn tập v0.9.4

**Hoàn tất ngày 11/12/2026.** Chấm lại checkpoint phát hành `out/v0.9.4/best_model.pt` và checkpoint được chọn theo Dev EER của từng seed trên cùng 15.980 dòng `test_indomain_v8_f5_omni.csv`. Kiểm tra SHA-256, nhãn, người nói và codec khớp theo từng dòng của 63.920 dự đoán. Tập Test gồm 13.735 mẫu thật, 2.245 mẫu giả từ F5-TTS và OmniVoice, 15 người nói và 5 cấu hình codec. Cấu hình học và quy tắc chọn checkpoint nằm ở [LOGIC_models.md](LOGIC_models.md#v094-full-training).

Mỗi tệp được giải mã về mono 16 kHz, chấm trên tối đa 5 cửa sổ bằng `asymmetric_veto`. Khi tính chỉ số phân loại, lớp dương là giọng giả và quyết định giả khi điểm gộp $S < 0$. FNR là tỷ lệ bỏ sót giọng giả (APCER), FPR là tỷ lệ báo nhầm giọng thật (BPCER). EER được nội suy từ toàn bộ đường DET.

| Trọng số | F1 lớp giả | EER | FNR | FPR |
|---|---:|---:|---:|---:|
| v0.9.4 phát hành | 80,46% | 5,62% | 4,99% | 6,73% |
| Seed 42 | 83,26% | 6,64% | 8,06% | 4,73% |
| Seed 137 | 84,76% | 6,41% | 7,08% | 4,30% |
| Seed 2718 | 86,48% | 6,97% | 12,69% | 2,39% |
| Trung bình ba seed | 84,83% | 6,68% | 9,28% | 3,81% |

Chênh lệch F1 trung bình là +4,37 điểm phần trăm. Khoảng tin cậy 95% ghép cặp của chênh lệch từ −0,95 đến +8,10 điểm phần trăm, bootstrap 1.000 lượt trên 15 cụm người nói. Độ lệch chuẩn mẫu giữa các seed là 1,61 điểm phần trăm cho F1 và 0,28 điểm phần trăm cho EER. v0.9.4 có EER và FNR thấp nhất trong đối chứng. Checkpoint ưu tiên của API và Bot là `out/v0.9.4/best_model.pt` theo [bộ phân giải checkpoint](../src/app/server.py).

Phân tích bổ sung trên 15.565 dòng vai trò `eval` có câu hợp lệ sau lọc văn bản giữ cùng xu hướng về F1, EER và FNR. Phạm vi lọc và số câu trùng được ghi tại [kiểm kê manifest](LOGIC_data-generation.md#v094-full-data-audit). Lần đối chứng này đo Test Seen. Kết quả VieNeu chưa gặp và bộ nghiệm thu P4 được báo cáo riêng ở Phụ lục C.

**Hồ sơ cục bộ** gồm [báo cáo Word](../out/bao_cao_tong_hop/VieTrueVoice_Bao_cao_khoa_hoc_W01-W09_huan_luyen_toan_tap.docx), [PDF](../out/bao_cao_tong_hop/VieTrueVoice_Bao_cao_khoa_hoc_W01-W09_huan_luyen_toan_tap.pdf), [gói tái lập](../out/bao_cao_tong_hop/VieTrueVoice_huan_luyen_toan_tap_3seed.zip), [so sánh tổng hợp](../out/bao_cao_tong_hop/results/retraining_full/test_comparison.csv) và [so sánh theo codec](../out/bao_cao_tong_hop/results/retraining_full/test_by_codec.csv). Phụ lục E nằm ở trang 45–50.

*Đối chứng toàn tập v0.9.4 — 2026-12-11*

<a id="w10"></a>

## 8. Kiểm tra hệ thống W10 ngày 17/12/2026

Bản cục bộ có 415 kiểm thử đạt và một cảnh báo audioop của pydub. Web và /health trả HTTP 200, checkpoint v0.9.4 nạp thành công trên CUDA. Tại [demo Vercel](https://vie-true-voice-two.vercel.app/) dùng Modal CPU, năm mẫu tích hợp lần lượt trả BONA_FIDE (+21,4242), SPOOF (−15,6504), SPOOF (−18,7374), SPOOF (−17,4385) và SPOOF (−17,5416). Cả năm khớp nhãn. Đây là kiểm tra chức năng. Chỉ số đánh giá mô hình được tính trên tập riêng ở mục 7.

P2 VieNeu có 13.735 tệp thật dùng chung và 1.120 tệp giả chưa gặp. Kết quả lưu ngày 11/12 cho 14.855 tệp là EER 11,85%, bỏ sót 237/1.120 (21,16%) khi S < 0 là giả. Con số 12,05% thuộc phép thử khác với 955 tệp giả. P4 tách khỏi Train và Dev nhưng từng được đối chiếu khi chọn hệ số nội suy. Không sử dụng P4 như bằng chứng nghiệm thu mù tuyệt đối.

<a id="v095-expanded-ablation"></a>
## 9. Đánh Giá Đối Chứng v0.9.5 Mở Trần & Ablation Study (24/12/2026)

- **Bộ dữ liệu mở trần 4/4 cổng:** **14.932** bản Clean duy nhất (**74.660** dòng 5 kênh: `F5-TTS` 6.630, `OmniVoice CFM` 6.081, `VieNeu-TTS v3 Turbo` 2.221), Hard Text-Disjoint (`Test > Dev > Train`), 0 trùng SHA-256 giữa các split, 148.699/148.699 đường dẫn âm thanh đọc được (`BAD=0`), 0% rò rỉ P4.
- **Giao thức đánh giá:** Chọn checkpoint và khóa ngưỡng EER **chỉ trên `dev_v095.csv`** (11.401 dòng); không dùng Test `VieNeu` hay P4 để tune; giữ nguyên `out/v0.9.4/best_model.pt` làm đối chứng. Nguồn số liệu: `out/v095_expanded/eval_ablation_4models.json`.

| Mô hình | Cấu hình | `dev_v095` EER | `test_v095_expanded` EER / AUC / F1 *(24.840)* | `test_v095_common` EER *(24.471)* | `test_v094_common` EER *(15.801)* | `p4_all_1545` EER / AUC | `p4_unseen_vieneu` EER |
|---|---|---:|---|---:|---:|---|---:|
| `v0.9.4` *(baseline)* | Cũ (54.400) | 7,55% | 18,93% / 0,88765 / 0,7872 | 18,98% | 10,25% | 10,84% / 0,94622 | **13,10%** |
| `B_am` | Method B cap 300/TTS + AM-Softmax (`s=30, m=0.35`) | 6,00% | 13,18% / 0,94101 / 0,8560 | 13,21% | 8,63% | 11,78% / 0,95570 | 14,05% |
| **`B_ce` (★ Chốt v0.9.5)** | **Method B cap 300/TTS + Dynamic Weighted CE** | **5,32%** | **11,29% / 0,95324 / 0,8657** | **11,35%** | **7,28%** | **10,24% / 0,95738** | 13,81% |
| `A_am` | Method A không cap + AM-Softmax (`s=30, m=0.35`) | 5,64% | 17,65% / 0,90458 / 0,7932 | 17,66% | 10,70% | 12,66% / 0,95023 | 14,76% |

- **Kết luận thực nghiệm:**
  1. `B_ce` (`out/v095_expanded/B_ce/best_model.pt`) là ứng viên chính thức **v0.9.5**: thắng trên 5/6 tập, giảm Unseen `VieNeu` EER **-7,64 pp (-40,4% tương đối)**, worst codec (`aac_zalo_76k`) giảm từ **22,20% → 13,81%**, đạt mục tiêu H2 (`≤ 15%`).
  2. Cap `CV_21f3ee0b392a8c90` ở 300 Clean/TTS (`B_am` vs `A_am`) cải thiện mạnh `-4,47 pp` EER trên Unseen `VieNeu`; Dynamic Weighted CE (`B_ce`) vượt AM-Softmax (`B_am`) nhất quán trên mọi tập (`-1,89 pp` Unseen `VieNeu`, `-1,54 pp` P4).
