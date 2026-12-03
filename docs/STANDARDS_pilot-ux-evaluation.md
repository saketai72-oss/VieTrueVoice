# STANDARDS_pilot-ux-evaluation — Tiêu Chuẩn Đánh Giá Trải Nghiệm Pilot & Nghiệm Thu UX (W07 & W08)

---

## 1. Bối Cảnh & Mục Tiêu Thử Nghiệm Pilot

Theo đề cương chi tiết môn học CMP436 (Đồ án chuyên ngành CNTT — HUTECH), hệ thống VieTrueVoice phải được đưa vào thử nghiệm thực tế (Pilot) với người dùng thật nhằm:
1. Đánh giá trải nghiệm người dùng (UX) trên giao diện Brutalist WebGL Forensics UI (`/`) và Telegram Bot `@VieTrueVoice_bot`.
2. Kiểm tra năng lực chống deepfake trong môi trường mạng thực tế (nén mất mát qua Zalo / Telegram / GSM) bằng cả file tải lên lẫn thu âm trực tiếp qua Microphone.
3. Thu thập phản hồi người dùng thật và xác nhận của người chủ Pilot vào biểu mẫu [`Bien_Ban_Nghiem_Thu_Va_Khao_Sat_Pilot_VieTrueVoice.docx`](file:///C:/Users/saket/Documents/%C4%90%E1%BB%93%20%C3%A1n%20chuy%C3%AAn%20ng%C3%A0nh/Bien_Ban_Nghiem_Thu_Va_Khao_Sat_Pilot_VieTrueVoice.docx).

---

## 2. Dữ Liệu Thử Nghiệm Thực Tế Đã Ghi Nhận (Verified Telemetry & Benchmarks)

1. **Đo baseline nghe mù bằng tai người (`benchmarks/human_blind_responses.csv`, `benchmarks/human_baseline_metrics.csv`, ngày 26–27/10/2026)**:
   - Quy mô: **6 người tham gia ẩn danh (`P01`..`P06`)** thực hiện **72 lượt nghe mù** trên 12 mẫu âm thanh (`s01..s12`).
   - Kết quả: Tỷ lệ nhận diện sai **34,72% EER** (`25/72` ca sai, 95% Wilson CI `[24,75%, 46,24%]`), thời gian phản hồi trung vị **5,31 giây** (trung bình **5,59 giây**).
2. **Nhật ký vận hành thực tế in-memory (`benchmarks/latency_log.json`, 20/11 – 28/11/2026)**:
   - Tổng số lượt chạy qua API/Web UI: **266 lượt** (100% chỉ lưu mã băm `SHA-256`, 0 byte file audio lưu ổ cứng): `20/11` (1 lượt), `22/11` (66 lượt), `23/11` (13 lượt), `24/11` (60 lượt), `28/11` (126 lượt).
   - Kết quả phân loại: **164 lượt `BONA_FIDE`**, **102 lượt `SPOOF`**.
   - Độ trễ xử lý thực tế: Trung vị **`P50 = 0,5666 giây`** (nhanh hơn ngưỡng trần NFR-1 $\le 3{,}0$s hơn 5 lần).
3. **Các cải tiến UX & vận hành đã sửa trực tiếp qua kiểm thử thực tế (Commits `0c9c59f`..`5cd7b35`)**:
   - Khắc phục lỗi bộ lọc khử ồn Chrome/WebRTC cắt khoảng lặng về `0` khiến mic người thật bị chấm `-25,39` (`SPOOF`), đưa về **`BONA_FIDE` (`+17,11` đến `+22,74`)** bằng thu âm PCM mộc + DSP `silence trim (top_db=25)` + `95% peak norm`.
   - Loại bỏ Gradio/Playground rời rạc, hợp nhất giao diện **Brutalist WebGL Forensics UI (`/`)** với 4 biểu đồ âm học thời gian thực (`Mel-Spectrogram`, `Waveform`, `Consensus Asymmetric Veto`, `Platt Calibration`), sửa nhãn minh bạch (`prob_spoof_pct`, cảnh báo vùng `BORDERLINE` $|s - \theta| \le 8{,}0$).
   - Sửa lỗi Lenis chặn cuộn chuột trong Phòng Lab, cân bằng đối xứng 2 cột ở Tab 2 (`0,00 px` lệch dọc), thêm tải 2 pha (hiển thị phân tích Bản Gốc trước trong lúc chờ OmniVoice CFM), thiết kế logo/favicon riêng và bổ sung `pydub>=0.25.1` để Docker chạy OmniVoice CFM thật thay vì fallback `SPK_0004`.

---

## 3. Trạng Thái Phối Hợp Chủ Pilot & Bảng Thu Thập Khảo Sát (Cần Điền Khi Có Người Thật)

- **Trạng thái hiện tại (29/11/2026)**: Đã có ảnh tin nhắn gửi lời mời phối hợp kiểm thử độc lập ngày `16/10/2026` (`Pilot/Pilot1.jpg`), nhưng **chưa có đơn vị/Chủ Pilot đứng ra ký xác nhận kết quả chính thức** và tệp `Bien_Ban_Nghiem_Thu_Va_Khao_Sat_Pilot_VieTrueVoice.docx` vẫn là biểu mẫu trống.
- **Mẫu ghi nhận kết quả thật khi triển khai Pilot chính thức**:

| STT | Đối tượng / Vai trò thật | Thiết bị & Kênh kiểm thử | Số lượt dùng | Phản hồi / Vướng mắc thực tế | Điểm Likert (1–5) |
|:---:|---|---|---:|---|:---:|
| 1 | *[Điền họ tên & vai trò người dùng thật 1]* | *[VD: Web `/` trên Windows / Chrome]* | *[Số lượt]* | *[Ghi nguyên văn góp ý]* | *[... / 5]* |
| 2 | *[Điền họ tên & vai trò người dùng thật 2]* | *[VD: Telegram Bot trên iOS / 4G]* | *[Số lượt]* | *[Ghi nguyên văn góp ý]* | *[... / 5]* |
| 3 | *[Điền họ tên & vai trò người dùng thật 3]* | *[VD: Desktop Linux / API]* | *[Số lượt]* | *[Ghi nguyên văn góp ý]* | *[... / 5]* |

---

## 4. Trả Lời Câu Hỏi Tư Duy Về Xử Lý Ngoại Lai (OOD / Guardrail)
* **Câu hỏi**: *"Hệ thống hỏng thế nào khi đầu vào khác dữ liệu huấn luyện? Em phát hiện và báo cho người dùng ra sao?"*
* **Trả lời**:
  1. **Hiện tượng hỏng**: Khi gặp người nói có đặc trưng ngoài phân phối chuẩn (như giọng nam rất trầm `SPK_0001`, hoặc micro WebRTC 48kHz có DC offset / triệt ồn về `0`), hay công cụ mới Unseen (`VieNeu-TTS` qua `g711_alaw`), điểm logit bị kéo gần hoặc vượt ranh giới $\theta = 0{,}0$.
  2. **Cách phát hiện tự động**: Tầng quyết định (`src/app/decision.py`) kiểm tra vùng bất định `BORDERLINE` khi $|s - \theta| \le 8{,}0$ và áp dụng guardrail $|offset| > 4 \times \text{IQR}$ trong hiệu chuẩn theo người nói.
  3. **Cách cảnh báo**: Giao diện Web hiển thị trạng thái cảnh báo `BORDERLINE` màu hổ phách kèm giải thích từng cửa sổ `W1..W5` để khuyến nghị người dùng xác minh lại qua kênh liên lạc độc lập.
