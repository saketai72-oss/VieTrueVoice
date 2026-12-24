# VieTrueVoice

## 1. Tên đề tài
**Phát triển VieTrueVoice: Hệ thống phát hiện giọng nói giả tiếng Việt qua kênh thoại nén dựa trên học biểu diễn tự giám sát**

- **Mã đề tài:** LD-07 (Ngân hàng đề tài)
- **Sinh viên thực hiện:** Nguyễn Thành Tài – MSSV: 2380601959 – Lớp: 23DTHD5
- **Chuyên ngành:** Trí tuệ nhân tạo – Đồ án chuyên ngành CNTT (HK1 2026–2027), HUTECH

---

## 2. Câu định vị

> VieTrueVoice giúp người nhận kiểm tra dấu hiệu giọng nói tổng hợp trong cuộc gọi và tin nhắn thoại tiếng Việt. Mục tiêu là EER không quá 8% trên tập đã gặp bộ sinh và thời gian xử lý cục bộ không quá 3 giây.

**[Mở demo trực tiếp](https://vie-true-voice-two.vercel.app/)** · [Hướng dẫn đầy đủ](howtorun.md) · [Kết quả W10 và giới hạn](docs/STANDARDS_api-benchmarks.md#w10)

Chọn **Kiểm tra giọng nói**, bấm mẫu 01 (VIVOS thật), rồi mẫu 04 (Zalo Opus giả). Trang tự chấm từng mẫu. Máy chủ có thể cần thời gian khởi động. Chỉ dùng tệp được phép chia sẻ. Nhãn giọng thật không xác nhận danh tính người gửi.

**Chạy cục bộ** với Python 3.12 và FFmpeg trong PATH. Từ thư mục gốc sau khi clone, dùng môi trường Python riêng và đặt checkpoint **v1.0.0 (`B_ce`)** được cấp vào `out/v095_expanded/B_ce/best_model.pt` (hoặc `out/v1.0.0/best_model.pt`). Git không chứa trọng số, mẫu WAV hoặc token. Nếu chưa được cấp trọng số, dùng demo công khai ở trên.

```powershell
python -m pip install -r requirements.txt
python -m uvicorn src.app.server:app --host 127.0.0.1 --port 18076
```

Mở [trang kiểm tra](http://127.0.0.1:18076/health), xác nhận `model_loaded=true` và `version="1.0.0"`, rồi [vào ứng dụng](http://127.0.0.1:18076/) và chọn tệp. SHA-256 của checkpoint `v1.0.0` (`B_ce`) là `1768bc6b73e7da03ad5af8cc45ee87ee1d29ccb1d29a742b8c4e74d7f439df1e`. Chạy `pytest tests/ -v` để kiểm thử.

**Nguồn và giấy phép.** [VIVOS](https://zenodo.org/records/7068130) dùng CC BY-NC-SA 4.0. [Common Voice tiếng Việt 8.0](https://common-voice.github.io/common-voice-docs/en/datasets/) dùng CC0. Bộ mã hóa [wav2vec 2.0 tiếng Việt](https://huggingface.co/nguyenvulebinh/wav2vec2-base-vietnamese-250h) kết hợp kiến trúc [AASIST](https://github.com/clovaai/aasist). F5-TTS và OmniVoice là hai bộ sinh đã gặp, VieNeu-TTS v3 Turbo dùng để thử chuyển miền. Các tài nguyên bên thứ ba theo điều khoản của từng nguồn. Repo chưa có tệp LICENSE riêng cho mã dự án. Bản ghi tình nguyện viên và trọng số không được phân phối kèm repo.


---

## 3. Bảng hai chỉ số trước – sau

| Chỉ số | Cách đo | Trước | Sau (mục tiêu) | Ngày đo | Bằng chứng |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **Tỷ lệ lỗi phân loại** | Mốc người nghe dùng tỷ lệ quyết định sai. Mô hình dùng EER trên tập giọng thật và giả có mô phỏng nén. | **34,72%** lỗi nghe mù trên 72 lượt, KTC Wilson 95% `[24,75%; 46,24%]` | Mục tiêu **EER ≤ 8%** trên Test nội bộ và **≤ 15%** với TTS chưa gặp. **`v1.0.0` (`B_ce`)** đạt **5,32% EER** trên `dev_v095`, **11,29% EER** trên `test_v095_expanded` Unseen `VieNeu` (24.840 dòng, giảm **-7,64 pp** so với `v0.9.4` 18,93%, đạt H2), **7,28%** trên `test_v094_common_disjoint` và **10,24%** trên `p4_all_1545`. | 27/10/2026 và 24/12/2026 | [Đo tai người](benchmarks/human_baseline_metrics.csv), [bảng đối chứng v1.0.0 (`B_ce`)](docs/STANDARDS_api-benchmarks.md#v095-expanded-ablation) |
| **Thời gian xử lý đoạn thoại** | Đối chiếu thời gian nghe thủ công với thời gian giải mã, cắt cửa sổ, suy luận và gộp điểm tại máy. | **5,31 giây**, trung vị nghe mù | **1,1014 giây**, trung vị 30 lần chạy cục bộ, mục tiêu **≤ 3 giây**. Thử Bot lần lượt ghi 17,09 và 0,74 giây. | Nghe mù 27/10/2026, thử Bot 11/12/2026, kiểm tra lại CSV 17/12/2026 | [Đo nghe mù](benchmarks/human_baseline_metrics.csv), [30 lần đo](benchmarks/latency_benchmark.csv), [mã đo](scripts/benchmark_latency.py) |

Mốc nghe mù là 25 lỗi trong 72 lượt. EER được tính khi quét ngưỡng trên tập âm thanh khác. Không lấy hiệu hai tỷ lệ để ước lượng lợi ích cho người dùng. Trung vị 30 lần đo cục bộ không bao gồm thời gian đánh thức máy chủ hoặc truyền tin Telegram.
