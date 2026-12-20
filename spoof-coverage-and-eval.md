# Bổ sung bản clone tiếng Việt đạt đủ bốn cổng cho ba mô hình TTS (Mở trần • Google Colab GPU)

**Đề xuất sau W10 · Cập nhật 20/12/2026 · `codex/spoof-coverage-and-eval`**

Mục tiêu đã được chủ dự án mở rộng: **mở trần hoàn toàn không giới hạn** số câu/người và tổng số lượng bản Clean độc lập đạt **4/4 cổng** cho từng TTS trên toàn bộ nguồn công khai hợp lệ, đồng thời **chuyển 100% khâu sinh clone, đánh giá 4 cổng và nén codec sang Google Colab GPU** (không chạy tác vụ nặng trên máy cá nhân).

**Điểm dừng bắt buộc vẫn là bảng số lượng thực đạt để chủ dự án duyệt.** Chỉ lập kế hoạch huấn luyện lại sau khi chủ dự án xác nhận bảng số lượng thực đạt và phân bố người nói.

---

## 1. Phạm vi mở trần & Dự toán hiện có

Mỗi tổ hợp **người gốc × câu chuẩn hóa × TTS** chỉ tính một lần. Bản được tính phải có câu thật tương ứng cùng người, cùng lời, đúng phân hoạch và đủ bằng chứng G1–G4. Đổi seed, ref, pitch hoặc codec không tạo thêm tổ hợp.

| TTS và kho tính chỉ tiêu | Clean cũ trong manifest | Cặp cũ còn khớp sau mô phỏng | Trần cặp cục bộ hiện có (VIVOS + 25 CV cũ) | Mở trần toàn bộ nguồn công khai |
|---|---:|---:|---:|---|
| [F5-TTS · Train Seen](data/manifests_zalo/train_v8_f5_omni_with_spk1.csv) | 742 | 605 | 8.379 | Không giới hạn — khai thác toàn bộ VIVOS Train + toàn bộ Common Voice 8.0 hợp lệ |
| [OmniVoice CFM · Train Seen](data/manifests_zalo/train_v8_f5_omni_with_spk1.csv) | 738 | 610 | 8.379 | Không giới hạn — đồng bộ cặp với F5-TTS trên cùng kho Train |
| [VieNeu-TTS v3 Turbo · Test Unseen](data/manifests_zalo/test_indomain_zalo.csv) | 224 | 220 | 2.624 | Không giới hạn — toàn bộ 15 người Test VIVOS + toàn bộ người Common Voice 8.0 ngoài Train/Dev (và kho mở hợp lệ khác nếu bổ sung) |

**Lưu ý phân bố người nói khi mở trần:**
- Trong 25 người Common Voice cũ ở Train, có 1 người chiếm tới 2.414/2.523 cặp. Khi mở trần không giới hạn, vẫn cho chạy hết toàn bộ cặp hợp lệ để không bỏ phí dữ liệu, **nhưng bắt buộc báo cáo tỷ trọng người đóng góp lớn nhất** trong bảng nghiệm thu cuối để chủ dự án quyết định có cân bằng/lấy mẫu lại ở bước huấn luyện hay không.
- **Chưa xác nhận bản nào đạt đủ 4/4 cổng bằng phép đo mới.** Toàn bộ 738 dòng OmniVoice cũ có điểm gán sẵn trong [generate_omnivoice_v8_full.py](scripts/generate_omnivoice_v8_full.py#L701-L704) nên phải đo lại thật trên Colab.

### Căn cứ của dự toán
- Đã kiểm tra 82.785 đường dẫn trong ba manifest V8 và hash PCM gốc của 18.148 WAV Clean. Chưa thấy trùng PCM giữa các nhóm, nhưng còn [15, 38 và 3 khóa câu giao nhau](docs/LOGIC_data-generation.md#v094-full-data-audit) theo thứ tự Train–Dev, Train–Test và Dev–Test.
- Toàn bộ 420 WAV tình nguyện viên P4 (`SPK_0003`–`SPK_0007`) nằm ngoài dự toán và **tuyệt đối không tải lên Google Drive / Colab**. `SPK_0001` giữ riêng ở Train gốc, không đưa vào đợt mở rộng công khai.

---

## 2. Kiến trúc thực thi 100% trên Google Colab GPU

Máy cá nhân **không chạy sinh TTS hay chấm 4 cổng**, chỉ dùng để quản lý mã nguồn/manifest nhẹ và đồng bộ kết quả cuối. Toàn bộ tính toán nặng chạy trên **Google Colab GPU** theo kiến trúc chịu lỗi ngắt phiên (resumable):

```text
[Máy cục bộ - nhẹ]                         [Google Drive - lưu trữ bền vững]              [Google Colab GPU - xử lý nặng]
Khóa danh sách cặp &           ───►        /MyDrive/VieTrueVoice_Colab_Expansion/  ◄───►  Stage A: Đo lại 4/4 bản Clean cũ
ràng buộc không giao nhau                  ├── inputs/  (VIVOS, CV 8.0, manifests)        Stage B: Sinh bù & mở trần theo TTS
                                           ├── state/   (progress.jsonl, resume)          Stage C: Nén 4 kênh codec + manifest 19 cột
                                           └── outputs/ (wavs + bảng duyệt số lượng)
```

### Nguyên tắc vận hành trên Google Colab
1. **Tách notebook / giai đoạn theo từng TTS (`f5`, `omnivoice`, `vieneu`)**: mỗi lần chỉ nạp 1 TTS + bộ chấm 4 cổng, giải phóng VRAM (`gc.collect()` + `torch.cuda.empty_cache()`) giữa các bước để chạy ổn định ngay cả trên **Colab T4 16 GB** (và nhanh hơn nhiều trên L4 24 GB / A100 40 GB).
2. **Tự động lưu và nối tiếp (Resume-safe)**: ghi nhật ký append-only `progress_<tts>.jsonl` và lưu WAV đạt chuẩn trực tiếp ra Google Drive sau từng lô nhỏ (ví dụ mỗi 25–50 cặp). Nếu Colab ngắt kết nối hoặc hết hạn mức GPU, mở phiên mới chạy lại sẽ tự bỏ qua toàn bộ cặp đã xong.
3. **Đọc nhanh trên đĩa cục bộ Colab (`/content/work`)**: giải nén dữ liệu nguồn (VIVOS / Common Voice) từ Drive sang `/content/work` đầu phiên để đọc I/O nhanh, chỉ đồng bộ file kết quả đạt chuẩn + log JSONL về Google Drive.
4. **Cách ly tuyệt đối dữ liệu riêng tư**: chỉ đưa dữ liệu công khai (VIVOS, Common Voice 8.0) và mã nguồn repo lên Colab/Drive; **0% tệp tình nguyện viên `SPK_xxxx`**.

---

## 3. Lộ trình thực hiện từng bước

### Giai đoạn 1 — Chuẩn bị & Khóa nguồn (Nhẹ, chạy 1 lần)
- [ ] **Bước 1. Khóa danh sách nguồn & tải Common Voice 8.0 đầy đủ lên Drive/Colab.** Khôi phục toàn bộ `validated.tsv` và audio Common Voice tiếng Việt 8.0 (cả phần ngoài 25 người cũ, dùng đầy đủ `client_id` trước khi ẩn danh) cùng VIVOS. Kiểm tra khớp tệp ≥ 95%, `up_votes >= 2`, `down_votes == 0`, câu dài > 10 ký tự, không có chữ số.
- [ ] **Bước 2. Khóa ranh giới chống rò rỉ (Speaker-Disjoint & Hard Text-Disjoint).** Giữ Test → lọc Dev → lọc Train trên toàn bộ người nói, câu chuẩn hóa (`normalize_for_eval`), đường dẫn, hash PCM và `base_utt`. Tách riêng 3 `ref` (3,5–7,5 giây, không ghép), 4 `enroll` và toàn bộ câu còn lại làm `target` (không giới hạn số câu/người). VieNeu chỉ thuộc kho Test Unseen.
- [ ] **Bước 3. Siết chặt mã kiểm tra 4 cổng (TDD trước).** Chuẩn hóa bộ chấm 4 cổng để không còn kẽ hở của [evaluator.py](src/vitruevoice/evaluator.py#L180) và [dialect_evaluator.py](src/vitruevoice/dialect_evaluator.py#L94):

| Cổng theo [đặc tả dữ liệu](docs/LOGIC_data-generation.md) | Bằng chứng bắt buộc trên cùng 1 bản Clean | Xử lý khi trượt |
|---|---|---|
| **G1 · Đúng lời** | `WER ≤ 15%`, `CER ≤ 8%`, `is_catastrophic = False` | Kiểm tra khớp lời ref; giữ nguyên prompt thô, thử seed kế tiếp. |
| **G2 · Đúng người** | Cosine ECAPA với **tâm 4 câu enroll** ≥ ngưỡng riêng `T_spk` ∈ `[0,4905; 0,62]` | Chuyển sang ref dự phòng trong top 3 cùng người. |
| **G3 · Tín hiệu** | Không NaN/Inf, dài `≥ 1,0 s`, `RMS ≥ 0,01`, `Peak ≤ 0,999` | Kiểm tra giải mã / câm / vỡ tiếng trước khi thử lại. |
| **G4 · Ngữ điệu** | YIN `65–400 Hz` hợp lệ, lệch `F0 ≤ 30%`, `|ΔCV_F0| ≤ 0,12`, bước nhảy tăng thêm `jump_excess = max(0, synth_jumps - ref_jumps) ≤ 18%`, điểm `≥ 0,65` | Bắt buộc tính thật (không khởi tạo pass mặc định); đổi ref hoặc seed. |

### Giai đoạn 2 — Chạy trên Google Colab GPU (Sinh & Chấm 4 cổng)
- [ ] **Bước 4 (Colab · Stage A). Đo lại 4/4 toàn bộ Clean cũ còn khớp** (605 F5, 610 OmniVoice, 220 VieNeu) bằng bộ chấm mới. Chia thành 3 nhóm: `đạt 4/4` (giữ lại), `cần sinh lại` và `không đủ điều kiện`.
- [ ] **Bước 5 (Colab · Stage B0). Thử cấu hình trên nhóm kiểm thử nhỏ** (12 người Train × 10 câu cho F5 & OmniVoice; VieNeu khóa cố định `temperature=0,60, top-k=25, top-p=0,90` trừ khi có nhóm thử tách hoàn toàn khỏi Train/Dev/Test/P4). Kiểm tra OmniVoice 16 bước vs 32 bước (`guidance=2,0`) và chất lượng ref.
- [ ] **Bước 6 (Colab · Stage B1–B3). Sinh không giới hạn theo từng TTS + Retry tối đa 3 lượt.**
  - Chạy lần lượt: `Stage B1: F5-TTS (Train)` → `Stage B2: OmniVoice CFM (Train)` → `Stage B3: VieNeu-TTS v3 Turbo (Test Unseen)` (và bổ sung cặp F5/OmniVoice trên Test nếu cần đối chiếu chéo, ghi tách riêng khỏi Train). Danh sách cặp Train sắp luân phiên theo người nói (`pairs_train_rr.csv`, round-robin 54 speaker) để phủ đều toàn bộ tập người nói ngay từ những lô đầu tiên.
  - Mỗi cặp thử tối đa 3 lượt theo lịch cố định (lượt đầu + seed dự phòng `200`, `300`, đổi ref dự phòng khi trượt G2/G4). Chấm đủ 4 cổng từng lượt, giữ bản đầu tiên đạt 4/4. Không dùng điểm SSL-AASIST để chọn clone.
  - Tự động lưu WAV + `progress_<tts>.jsonl` lên Google Drive sau mỗi lô để nối tiếp an toàn giữa các phiên Colab.

### Giai đoạn 3 — Nén 5 kênh & Trình duyệt số lượng thực
- [ ] **Bước 7 (Colab · Stage C). Nén đủ 4 kênh thoại cho cả giọng thật lẫn giọng giả đạt 4/4.** Tạo đủ 5/5 biến thể (`clean_16khz`, `aac_zalo_76k`, `opus_zalo_24k`, `amr_nb`, `g711_alaw`) với cùng `base_utt`, `role`, `split` trong manifest 19 cột; bảo toàn `pre_codec` (MP3 cho Common Voice). Bù luôn các nhóm giọng thật còn thiếu AMR-NB/G.711 ở Train/Dev/Test.
- [ ] **Bước 8. Đối soát sản lượng & Trình bảng số lượng thực (ĐIỂM DỪNG).** Xuất báo cáo ẩn danh gồm SHA-256, cấu hình, seed, tỷ lệ đạt từng cổng, tỷ trọng người đóng góp nhiều nhất, biên bản 0% rò rỉ giữa các split.

| Kho cần duyệt | Cũ đạt lại | Sinh lại đạt | Cặp mới đạt | Tổng 4/4 duy nhất | Đủ 5/5 kênh | Tỷ trọng người lớn nhất |
|---|---:|---:|---:|---:|---:|---:|
| F5-TTS · Train Seen | Chưa đo | Chưa đo | Chưa đo | Chưa đo | Chưa đo | Chưa đo |
| OmniVoice CFM · Train Seen | Chưa đo | Chưa đo | Chưa đo | Chưa đo | Chưa đo | Chưa đo |
| VieNeu · Test Unseen | Chưa đo | Chưa đo | Chưa đo | Chưa đo | Chưa đo | Chưa đo |

**Trạng thái phê duyệt số lượng · Chưa duyệt.** Dừng tại bảng này để chủ dự án xem xét và quyết định bước huấn luyện lại.
