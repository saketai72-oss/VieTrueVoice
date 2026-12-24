window.VTV_MAP_DATA = {
  "meta": {
    "title": "Bản đồ học tập VieTrueVoice",
    "version": "v1.0 (B_ce) • W10+",
    "updated": "24/12/2026",
    "branch": "main @ tag v1.0.0 (v1.0 B_ce đang phục vụ live)",
    "checkpoint_sha256": "1768bc6b73e7da03ad5af8cc45ee87ee1d29ccb1d29a742b8c4e74d7f439df1e"
  },
  "fundamentals": [
    {
      "topic": "Âm thanh số & Phổ",
      "concept": "Tần số lấy mẫu (Sample Rate) & Định lý Nyquist",
      "level": "Cơ bản",
      "intuition": "Số lần đo biên độ sóng âm mỗi giây. Theo Nyquist, tần số cao nhất giữ được chỉ bằng một nửa sample rate (16 kHz → giữ tới 8 kHz; 8 kHz → giữ tới 4 kHz).",
      "formula": "f_max = fs / 2",
      "where_in_vtv": "Chuẩn hóa mọi đầu vào về 16.000 Hz Mono để giữ đầy đủ hài âm tiếng nói mà vẫn khớp tensor đầu vào của Wav2Vec 2.0 (64.000 mẫu = 4,0 giây)."
    },
    {
      "topic": "Âm thanh số & Phổ",
      "concept": "STFT & Mel-Spectrogram",
      "level": "Cơ bản",
      "intuition": "Chia tín hiệu theo thời gian thành các khung ngắn (cửa sổ trượt), biến đổi Fourier từng khung để biết tần số nào mạnh ở thời điểm nào. Thang Mel nén tần số theo cách tai người cảm nhận.",
      "formula": "X(m, k) = Σ x[n]·w[n - mH]·e^(-j2πkn/N)",
      "where_in_vtv": "Hiển thị trực quan trên Web UI (src/app/forensics.py) để lộ rõ vết cắt băng thông 3,4 kHz của AMR-NB và dấu hiệu năng lượng cao giả tạo."
    },
    {
      "topic": "Âm thanh số & Phổ",
      "concept": "Tần số cơ bản (F0), Formant (F1–F3) & YIN",
      "level": "Trung bình",
      "intuition": "F0 là độ cao giọng nói (trầm/bổng do dây thanh rung). Formant là các đỉnh cộng hưởng của khoang miệng tạo nên nguyên âm. Thuật toán YIN ước lượng F0 ổn định theo tự tương quan.",
      "formula": "d_t(τ) = Σ (x[j] - x[j+τ])²",
      "where_in_vtv": "Gate 4 (dialect_evaluator.py, commit 47a4f3f): kiểm tra lệch F0 ≤ 30%, |ΔCV_F0| ≤ 0,12 và jump_excess = max(0, synth_jumps - ref_jumps) ≤ 0,18 (tương đối theo người nói thật, nâng tỷ lệ đạt từ 13,3% → 76–86%)."
    },
    {
      "topic": "Âm thanh số & Phổ",
      "concept": "Chuẩn hóa độ to EBU R128 (LUFS) & Z-score",
      "level": "Cơ bản",
      "intuition": "Nếu mẫu thật to hơn mẫu giả, mô hình sẽ học mẹo 'to = thật, nhỏ = giả' (shortcut). Đưa cùng độ to (-23 LUFS) hoặc Z-score buộc mạng phải học đặc trưng giọng nói.",
      "formula": "x_norm = (x - μ) / (σ + 10^-8)",
      "where_in_vtv": "Chống học lệch (Anti-Shortcut) trong tiền xử lý (src/preprocessing/audio_processor.py) và chuẩn hóa đầu vào Wav2Vec 2.0."
    },
    {
      "topic": "Âm thanh số & Phổ",
      "concept": "Repeat Padding thay Zero-Padding",
      "level": "Cơ bản",
      "intuition": "Đệm số 0 vào cuối clip ngắn tạo ra một đoạn 'chết lặng tuyệt đối' khiến bộ lọc CNN/Transformer hiểu nhầm là cắt ghép. Nối lặp giữ tín hiệu liên tục hơn.",
      "formula": "np.tile(wav, ceil(64000 / len(wav)))[:64000]",
      "where_in_vtv": "STUBBORN_FACT bắt buộc trong toàn bộ pipeline Train/Eval/API khi độ dài clip < 64.000 mẫu (4,0 giây)."
    },
    {
      "topic": "Âm thanh số & Phổ",
      "concept": "Magic Bytes & Giải mã In-Memory",
      "level": "Cơ bản",
      "intuition": "Không tin đuôi tệp (.wav, .m4a) vì người dùng/ứng dụng có thể đổi tên sai. Kiểm tra vài byte đầu (RIFF, OggS, fLaC, ftyp, #!AMR) rồi giải mã trực tiếp trên RAM qua ống pipe.",
      "formula": "ffmpeg -i pipe:0 -f wav -ar 16000 -ac 1 pipe:1",
      "where_in_vtv": "src/preprocessing/audio_loader.py: xử lý an toàn mọi định dạng và không ghi giọng nói nhạy cảm ra ổ đĩa (Luật 91/2025/QH15)."
    },
    {
      "topic": "Codec & Kênh thoại",
      "concept": "Băng hẹp 8 kHz (G.711 A-law, AMR-NB)",
      "level": "Trung bình",
      "intuition": "Đường dây điện thoại truyền thống PSTN/GSM chỉ giữ dải 300–3.400 Hz, xóa sạch mọi thông tin trên 3,4 kHz nơi nhiều vocoder AI thường lộ khuyết điểm.",
      "formula": "AMR-NB: 12,2 kbps • G.711 A-law: 64 kbps (8 kHz)",
      "where_in_vtv": "Kênh nén làm giảm d' (5,21 → 3,89–4,02) và gây Narrowband Upward Shift. Tăng cường nén trong Train giúp giảm 40,46%–47,55% EER trên tập nội bộ (H1 PASS)."
    },
    {
      "topic": "Codec & Kênh thoại",
      "concept": "Codec VoIP Zalo (AAC-LC 76k & Opus 24k)",
      "level": "Trung bình",
      "intuition": "AAC-LC dùng biến đổi MDCT (48 kHz mono ~76 kbps cho file đính kèm); Opus dùng lai SILK+CELT (24 kbps cho voice note). Cả hai nén có mất mát nhưng giữ băng thông rộng hơn 8 kHz.",
      "formula": "Profile A: aac_zalo_76k • Profile B: opus_zalo_24k",
      "where_in_vtv": "data/manifests_zalo/ ghép cặp theo base_utt bảo toàn split. Trên test_v095_expanded (v1.0 B_ce): AAC-LC 76k 13,81% EER, Opus 24k 12,53% EER (v0.9.4 cùng tập: worst codec AAC 22,20%)."
    },
    {
      "topic": "Codec & Kênh thoại",
      "concept": "RawBoost (LnL, ISD, SSI)",
      "level": "Nâng cao",
      "intuition": "Kỹ thuật mô phỏng nhiễu phần cứng và đường truyền ngay trên sóng âm thời gian thực: nhiễu lọc tuyến/phi tuyến (LnL), nhiễu xung phụ thuộc tín hiệu (ISD), nhiễu cộng không phụ thuộc (SSI).",
      "formula": "p = 0,5 (áp dụng online trong DataLoader)",
      "where_in_vtv": "src/preprocessing/rawboost.py: bóc tách đối chứng B0 vs B cho thấy RawBoost giảm thêm 13,79% (AMR-NB) đến 22,06% (G.711) EER."
    },
    {
      "topic": "Codec & Kênh thoại",
      "concept": "Comfort Noise Dither (RFC 3389)",
      "level": "Trung bình",
      "intuition": "Trình duyệt/điện thoại hay bật khử nhiễu (ANS/Noise-Gate) ép khoảng lặng về số 0 tuyệt đối, trông giống artifact ghép nối. Thêm nhiễu Gauss siêu nhỏ khôi phục nền âm học tự nhiên.",
      "formula": "x' = x + N(0, σ²)",
      "where_in_vtv": "Bot Telegram dùng σ = 0,0012 (-58 dBFS) RIÊNG cho message.voice; giữ apply_dither=False cho message.audio và /api/v1/predict để không làm mờ dấu vết spoof."
    },
    {
      "topic": "Bài toán & TTS",
      "concept": "Phân biệt ASR, ASV và Audio Anti-Spoofing",
      "level": "Cơ bản",
      "intuition": "ASR: 'Đang nói chữ gì?'. ASV: 'Có đúng người A không?'. Anti-Spoofing: 'Âm thanh này là người thật hay máy tạo ra?'. Một bản clone giống hệt giọng A vẫn qua được ASV nhưng phải bị Anti-Spoofing chặn.",
      "formula": "BONA_FIDE ≠ Xác nhận danh tính người gửi",
      "where_in_vtv": "Định vị cốt lõi của VieTrueVoice: phát hiện dấu vết tổng hợp AI; không thay thế bước xác minh danh tính độc lập."
    },
    {
      "topic": "Bài toán & TTS",
      "concept": "Flow Matching (F5-TTS) vs Continuous Flow Matching (OmniVoice)",
      "level": "Nâng cao",
      "intuition": "Cả hai học một trường vận tốc biến nhiễu trắng thành biểu diễn âm thanh mượt theo phương trình vi phân (ODE), tạo giọng tự nhiên và ít răng cưa hơn kiểu cũ. Vocos tái tạo waveform nhanh.",
      "formula": "dx/dt = v_θ(x_t, t | ref, text)",
      "where_in_vtv": "Trong v1.0 (cũng như v0.9.4), F5-TTS và OmniVoice CFM là hai bộ sinh Seen (Train/Dev). Ở V7 trước đó, OmniVoice từng là Unseen và đạt 14,67% EER."
    },
    {
      "topic": "Bài toán & TTS",
      "concept": "Autoregressive LLM + RVQ Codec (VieNeu-TTS v3 Turbo)",
      "level": "Nâng cao",
      "intuition": "Chuyển âm thanh thành chuỗi mã rời rạc (token) bằng bộ lượng tử hóa vector dư (RVQ / NeuCodec), rồi dùng mô hình ngôn ngữ (Qwen LLM) đoán token tiếp theo.",
      "formula": "p(c_1:T) = Π p(c_t | c_<t, ref, text)",
      "where_in_vtv": "Bộ sinh Unseen H2. Trên bộ mở rộng v1.0 (24.840 tệp, 2.221 Clean đạt 4/4): v0.9.4 đạt 18,93% EER, còn v1.0 B_ce kéo giảm còn 11,29% (-7,64 pp, đạt H2 ≤ 15%)."
    },
    {
      "topic": "Bài toán & TTS",
      "concept": "Vì sao loại Kokoro-TTS khỏi nghiệm thu Zero-Shot?",
      "level": "Trung bình",
      "intuition": "Zero-Shot Voice Cloning phải nhái đúng giọng của một người lạ từ clip ngắn 3–8 giây. Kokoro-TTS chỉ chọn giọng mẫu cố định có sẵn (preset multi-speaker).",
      "formula": "Loại khỏi tập nghiệm thu zero-shot (STUBBORN_FACT)",
      "where_in_vtv": "Đã ghi nhận trong AGENTS.md và tài liệu v0.4.7+; dữ liệu khảo sát cũ của Kokoro chỉ giữ ở tài liệu lịch sử BENCHMARK_unseen_tts_multimodel.md."
    },
    {
      "topic": "Bài toán & TTS",
      "concept": "Speaker-Disjoint & Hard Text-Disjoint",
      "level": "Cơ bản",
      "intuition": "Không để cùng một người nói (hoặc cùng một câu chữ) xuất hiện ở cả Train và Test, nếu không mô hình chỉ 'học thuộc lòng' giọng hoặc câu đó thay vì học phát hiện giả mạo.",
      "formula": "Test (giữ nguyên) → Dev (lọc trùng) → Train (lọc trùng)",
      "where_in_vtv": "V8 gốc còn trùng 15/38/3 khóa câu; sang v1.0 (23/12/2026) đã lọc triệt để Hard Text-Disjoint Test > Dev > Train, xác minh 0 trùng speaker/text/SHA-256 và 148.699/148.699 tệp đọc được (BAD=0)."
    },
    {
      "topic": "Mô hình & Huấn luyện",
      "concept": "Học biểu diễn tự giám sát (SSL) — Wav2Vec 2.0",
      "level": "Trung bình",
      "intuition": "Mạng Transformer đã tự học cấu trúc ngữ âm tiếng Việt từ hàng trăm giờ ghi âm không nhãn (che một phần âm thanh và đoán lại). Khi fine-tune cho anti-spoofing, ta tận dụng tri thức này.",
      "formula": "nguyenvulebinh/wav2vec2-base-vietnamese-250h (bỏ lm_head)",
      "where_in_vtv": "Front-end của SSL-AASIST (src/models/ssl_aasist.py). Dùng kèm wav2vec2_vn_config.json (2,17 KB) + meta device để nạp offline không cần tải 1,44 GB."
    },
    {
      "topic": "Mô hình & Huấn luyện",
      "concept": "AASIST & Đồ thị Chú ý Không đồng nhất (HS-GAL)",
      "level": "Nâng cao",
      "intuition": "Biến đặc trưng âm thanh thành các đỉnh đồ thị theo cả thời gian và tần số. Lớp HS-GAL học mối tương quan chéo giữa hai trục rồi gom về một Master Node để phát hiện vết giả cục bộ.",
      "formula": "s = z_bonafide - z_spoof",
      "where_in_vtv": "Back-end gọn nhẹ của SSL-AASIST; quy ước điểm dương nghiêng về giọng thật (BONA_FIDE), điểm âm nghiêng về giọng giả (SPOOF)."
    },
    {
      "topic": "Mô hình & Huấn luyện",
      "concept": "Baseline LFCC + GMM",
      "level": "Cơ bản",
      "intuition": "Cách cổ điển không dùng deep learning: trích đặc trưng tần số tuyến tính (LFCC 60 chiều) rồi khớp 2 mô hình trộn Gauss riêng cho thật và giả để tính tỷ lệ log-likelihood.",
      "formula": "s(X) = (1/T) Σ [log P(x_t|bona) - log P(x_t|spoof)]",
      "where_in_vtv": "src/models/baseline_gmm.py — mốc cơ sở so sánh cổ điển trên CPU (512 thành phần Gauss)."
    },
    {
      "topic": "Mô hình & Huấn luyện",
      "concept": "Dynamic Weighted Cross-Entropy",
      "level": "Trung bình",
      "intuition": "Khi số mẫu thật và giả lệch nhau (ví dụ 47.000 thật vs 7.400 giả), loss không cân trọng số sẽ thiên về lớp đông. Tính trọng số nghịch đảo tần suất giúp phạt cân bằng hai lớp.",
      "formula": "w_c = N / (2 · N_c)  (KHÔNG dùng chung WeightedRandomSampler)",
      "where_in_vtv": "src/training/losses.py (`loss_weights_from_counts`). Trong Ablation v1.0 (24/12/2026), B_ce [0.472947, 0.527053] thắng AM-Softmax (B_am) nhất quán trên mọi tập: Unseen VieNeu 11,29% vs 13,18%."
    },
    {
      "topic": "Mô hình & Huấn luyện",
      "concept": "Huấn luyện 2 pha (Warm-up & Joint Fine-tuning)",
      "level": "Trung bình",
      "intuition": "Đóng băng backbone Wav2Vec 2.0 ở vài epoch đầu để phần đồ thị HS-GAL học ổn định trước, tránh gradient nhiễu phá hỏng tri thức tiếng Việt đã tiền huấn luyện.",
      "formula": "P1: Freeze SSL, lr=1e-4 | P2: Unfreeze, lr_ssl=1e-6, lr_head=1e-5",
      "where_in_vtv": "src/training/trainer.py & scripts/train.py; xuất metrics/training_history.csv, đồ thị loss/acc/lr theo từng epoch."
    },
    {
      "topic": "Mô hình & Huấn luyện",
      "concept": "AM-Softmax, Layer-Wise Grafting & head_blend_a0.75",
      "level": "Nâng cao",
      "intuition": "AM-Softmax thêm biên góc m đẩy hai lớp thật–giả tách xa hơn. Layer-Wise Grafting trộn trọng số tầng dưới/trên khác nhau; head_blend nội suy giữa bản full và bản chỉ tinh chỉnh đầu.",
      "formula": "head_blend_a0.75 = 0,25·Run2_P2 + 0,75·P2_HeadOnly",
      "where_in_vtv": "Checkpoint phát hành v1.0 là out/v095_expanded/B_ce/best_model.pt (Dynamic Weighted CE, 2 pha, không dùng head_blend). head_blend_a0.75 chỉ là kỹ thuật tạo baseline v0.9.4 (out/v0.9.4/best_model.pt)."
    },
    {
      "topic": "Mô hình & Huấn luyện",
      "concept": "Consensus Asymmetric Veto (Gộp đa cửa sổ)",
      "level": "Trung bình",
      "intuition": "Đoạn dài được cắt tối đa 5 cửa sổ 4s (bước 1s). Nếu mọi cửa sổ đều ổn thì lấy Max (bảo vệ người thật). Nếu có cửa sổ bị nghi giả nặng (< -12), chỉ tha bổng khi có đồng thuận mạnh ở cửa sổ khác.",
      "formula": "min≥-12 → max | len≥3 & s[-2]≥6 → s[-2] | khác → trimmed mean",
      "where_in_vtv": "src/preprocessing/pooling.py (`mode='asymmetric_veto'`). Giảm mạnh bỏ sót spoof so với Max-Pooling thuần túy."
    },
    {
      "topic": "Chỉ số & Hiệu chuẩn",
      "concept": "EER, APCER (FNR), BPCER (FPR) & minDCF",
      "level": "Cơ bản",
      "intuition": "APCER/FNR: bỏ sót giọng giả (nguy hiểm tài chính). BPCER/FPR: báo nhầm người thật (khó chịu UX). EER: điểm mà hai tỷ lệ lỗi bằng nhau khi quét ngưỡng θ. minDCF tính chi phí có trọng số.",
      "formula": "EER: FAR(θ*) = FRR(θ*)",
      "where_in_vtv": "src/evaluation/metrics.py. Mục tiêu đề tài: In-domain EER ≤ 8% (v1.0 B_ce đạt 5,32% trên Dev và 7,28% trên test_v094_common_disjoint); Unseen H2 EER ≤ 15% (đạt 11,29% trên VieNeu test_v095_expanded)."
    },
    {
      "topic": "Chỉ số & Hiệu chuẩn",
      "concept": "Temperature / Platt Scaling & Vùng Borderline",
      "level": "Trung bình",
      "intuition": "Raw logit của AM-Softmax có biên độ rất lớn (±30 đến ±50). Nếu dùng sigmoid thường, mọi điểm đều bão hòa 99,9%. Chia cho nhiệt độ T giúp xác suất phản ánh đúng độ chắc chắn thực tế.",
      "formula": "P(bona|s) = 1 / (1 + exp(-(s - θ) / T)),  T = 6,0",
      "where_in_vtv": "src/app/decision.py: T=6,0 tối ưu Balanced-NLL trên Dev v0.9.4 (N=12.405), giữ nguyên cho v1.0 (chưa fit lại cho B_ce), kẹp [0,1%; 99,9%], cảnh báo BORDERLINE khi |s - θ| ≤ 8,0."
    },
    {
      "topic": "Chỉ số & Hiệu chuẩn",
      "concept": "Cluster Bootstrap CI 95% & Wilson CI",
      "level": "Trung bình",
      "intuition": "Không chỉ báo 1 con số duy nhất. Bootstrap lấy mẫu lại theo cụm người nói (1.000 lần) cho biết khoảng dao động tin cậy của EER/F1; Wilson CI dùng cho tỷ lệ nhị phân cỡ mẫu nhỏ.",
      "formula": "CI 95%: [p_2.5%, p_97.5%]",
      "where_in_vtv": "Ví dụ: tai người nghe mù sai 25/72 lượt = 34,72% (Wilson CI [24,75%; 46,24%]). Chênh lệch F1 3 seed vs v0.9.4: +4,37 đpt, CI [-0,95; +8,10]."
    }
  ],
  "modules": [
    {
      "code": "MOD-DATA",
      "name": "Sinh dữ liệu & Lọc 4 cổng",
      "kind": "Pipeline dữ liệu",
      "purpose": "Sinh giọng giả từ F5-TTS, VieNeu-TTS v3 Turbo, OmniVoice CFM và kiểm soát chất lượng âm thanh.",
      "paths": "src/vitruevoice/{pipeline,batch_processor,evaluator,dialect_evaluator,speaker_profiler,text_utils}.py, adapters/*",
      "key_functions": "VieTrueVoiceDualPipeline, MultiGateEvaluator (G1–G4), normalize_for_eval, _fix_tone_token",
      "depends_on": "F5-TTS, VieNeu, OmniVoice, ECAPA, Wav2Vec2 ASR, YIN",
      "status": "Đã có",
      "note": "Đã mở trần hoàn tất 14.932 bản Clean 4/4 (74.660 dòng 5 kênh: F5 6.630, OmniVoice 6.081, VieNeu 2.221), vá G4 jump_excess <= 0.18 & normalize_omnivoice_text(), 0% rò rỉ."
    },
    {
      "code": "MOD-PREP",
      "name": "Tiền xử lý & Kênh thoại",
      "kind": "Lõi tín hiệu",
      "purpose": "Giải mã đa định dạng trên RAM, chuẩn hóa 16 kHz, Repeat Padding 64k, RawBoost, Codec & Pooling.",
      "paths": "src/preprocessing/{audio_loader,audio_processor,codec_simulator,rawboost,pooling}.py",
      "key_functions": "load_audio (magic bytes), preprocess_audio, extract_window_batch, pool_scores(asymmetric_veto)",
      "depends_on": "FFmpeg pipe, soundfile, librosa, numpy, torch",
      "status": "Đã có",
      "note": "Khớp bit-exact pipeline cũ; kiểm thử TDD đầy đủ."
    },
    {
      "code": "MOD-MOD",
      "name": "Kiến trúc mô hình",
      "kind": "Lõi AI",
      "purpose": "Baseline LFCC+GMM và mô hình chủ lực SSL-AASIST (Wav2Vec 2.0 + HS-GAL) nạp ngoại tuyến.",
      "paths": "src/models/{baseline_gmm,ssl_aasist}.py, wav2vec2_vn_config.json",
      "key_functions": "SSLAASIST, load_sslaasist_checkpoint (meta device + assign=True), LFCCGMMBaseline",
      "depends_on": "torch, transformers, scikit-learn (lazy import)",
      "status": "Đã có",
      "note": "Không cần tải 1,44 GB từ HF Hub khi phục vụ nhờ config 2,17 KB."
    },
    {
      "code": "MOD-TRN",
      "name": "Huấn luyện & Xuất kết quả",
      "kind": "Lõi AI",
      "purpose": "Dataset, Dynamic Weighted CE, AM-Softmax, vòng lặp 2 pha, xuất CSV/đồ thị theo epoch.",
      "paths": "src/training/{dataset,augment,losses,trainer,result_export}.py, scripts/train.py",
      "key_functions": "loss_weights_from_counts, freeze_ssl/unfreeze_ssl, training_history.csv",
      "depends_on": "MOD-PREP, MOD-MOD, torch AMP",
      "status": "Đã có",
      "note": "Đã hoàn tất 3 seed v0.9.4 (11/12) và Ablation Study 4 mô hình v1.0 (B_am, B_ce, A_am) trên RTX 3050 (24/12/2026); chốt ứng viên v1.0 là B_ce."
    },
    {
      "code": "MOD-EVAL",
      "name": "Đánh giá & Đối chứng",
      "kind": "Kiểm định",
      "purpose": "Tính EER, minDCF, ROC-AUC, Bootstrap CI, đo mốc nghe mù và độ trễ 30 lần.",
      "paths": "src/evaluation/{metrics,human_metrics}.py, scripts/{eval_ssl_aasist,eval_gmm,compare_h1,benchmark_latency}.py",
      "key_functions": "cluster_bootstrap_ci, compute_eer, benchmark_latency",
      "depends_on": "numpy, scipy, pandas",
      "status": "Đã có",
      "note": "Đã chấm chung v0.9.4 vs B_am vs B_ce vs A_am trên 6 tập (dev, test_v095_expanded 24.840, common disjoint, P4 1.545) — ngưỡng khóa chặt chỉ trên dev_v095.csv."
    },
    {
      "code": "MOD-APP",
      "name": "API, Forensics & WebGL UI",
      "kind": "Ứng dụng",
      "purpose": "FastAPI suy luận trên RAM, trích xuất 4 biểu đồ phổ/sóng/veto/Platt, giao diện WebGL khóa công khai.",
      "paths": "src/app/{server,decision,forensics,zalo_webhook}.py, src/app/static/{index.html,404.html,css/,js/}",
      "key_functions": "POST /api/v1/predict, GET /health, GET /api/v1/samples, resolve_default_checkpoint, classify_score",
      "depends_on": "MOD-PREP, MOD-MOD, FastAPI, Three.js, GSAP, Canvas",
      "status": "Đã có",
      "note": "Khóa cứng VTV_ENABLE_LIVE_CLONE=false (HTTP 403); ẩn CASE 03 & Tab Clone công khai."
    },
    {
      "code": "MOD-BOT",
      "name": "Telegram Bot",
      "kind": "Ứng dụng",
      "purpose": "Nhận tin nhắn thoại chuyển tiếp, thêm micro-dither cho voice note, trả nhãn và log SHA-256.",
      "paths": "src/app/bot.py, scripts/{run_bot,setup_telegram_webhook}.py",
      "key_functions": "handle_voice_message, VOICE_NOTE_DITHER_STD=0.0012, webhook secret verification",
      "depends_on": "MOD-APP, python-telegram-bot, httpx",
      "status": "Đã có",
      "note": "Hỗ trợ cả polling (VPS/local) và webhook (Modal serverless)."
    },
    {
      "code": "MOD-DEP",
      "name": "Triển khai 0đ & Đóng gói",
      "kind": "Hạ tầng",
      "purpose": "Đóng gói Docker CPU, Private HF Model Hub, Modal Serverless + Vercel Frontend, cấu hình AWS mẫu.",
      "paths": "Dockerfile, Dockerfile.deploy, Dockerfile.hf, deploy/modal_app.py, vercel.json, scripts/{run_vps,deploy_hf}.py",
      "key_functions": "ensure_checkpoint_file, ensure_demo_samples, stage_space_bundle, modal.Volume cache",
      "depends_on": "Docker, Modal, Vercel, huggingface_hub",
      "status": "Đã có",
      "note": "Demo công khai đang chạy Vercel + Modal (do HF Spaces Docker cần PRO)."
    }
  ],
  "features": [
    {
      "mcode": "MOD-DATA",
      "module": "Sinh dữ liệu & Lọc 4 cổng",
      "group": "Dữ liệu",
      "feature": "Thu thập & ẩn danh 5 tình nguyện viên SPK_0003–0007",
      "phase": "W3–W4",
      "status": "Đã có",
      "note": "84 câu thật độc bản × 5 codec = 420 clips; SPK_0001 (175 dòng) đưa vào Train (v0.9.4 và v1.0)."
    },
    {
      "mcode": "MOD-DATA",
      "module": "Sinh dữ liệu & Lọc 4 cổng",
      "group": "Dữ liệu",
      "feature": "Tích hợp VIVOS (65 spk) & Common Voice 8.0 (419 spk)",
      "phase": "W4",
      "status": "Đã có",
      "note": "Đúng giấy phép CC BY-NC-SA 4.0 (VIVOS) và CC0 (Common Voice)."
    },
    {
      "mcode": "MOD-DATA",
      "module": "Sinh dữ liệu & Lọc 4 cổng",
      "group": "Dữ liệu",
      "feature": "Sinh mẫu giả F5-TTS, OmniVoice CFM & VieNeu 4/4 cổng (v0.9.4: 6.445 WAV đối xứng; v1.0: 14.932 bản Clean)",
      "phase": "v0.9.4–v1.0",
      "status": "Đã có",
      "note": "v1.0: Train 98.918 (Method B cap 300/TTS) / Dev 11.401 / Test 24.840 dòng, 14.932 bản Clean 4/4 → 74.660 dòng 5 kênh. (v0.9.4 cũ: Train 54.400 / Dev 12.405 / Test 15.980.)"
    },
    {
      "mcode": "MOD-DATA",
      "module": "Sinh dữ liệu & Lọc 4 cổng",
      "group": "Dữ liệu",
      "feature": "Chuẩn hóa văn bản tách rời normalize_for_eval",
      "phase": "W4",
      "status": "Đã có",
      "note": "Chỉ dùng cho Gate 1 WER/CER và lọc trùng; prompt TTS giữ nguyên văn bản thô."
    },
    {
      "mcode": "MOD-DATA",
      "module": "Sinh dữ liệu & Lọc 4 cổng",
      "group": "Dữ liệu",
      "feature": "Ràng buộc Hard Text-Disjoint nghiêm ngặt trên V8 gốc",
      "phase": "v1.0",
      "status": "Đã có",
      "note": "Manifest v1.0 lọc sạch Test > Dev > Train (loại 105 spoof, 217 bona Train, 49 Dev), 0 trùng SHA-256 clean_16khz giữa mọi cặp split."
    },
    {
      "mcode": "MOD-DATA",
      "module": "Sinh dữ liệu & Lọc 4 cổng",
      "group": "Dữ liệu",
      "feature": "Mở trần 14.932 bản Clean đạt 4/4 cổng (74.660 dòng 5 kênh)",
      "phase": "v1.0",
      "status": "Đã có",
      "note": "F5 6.630 (Colab+Kaggle), OmniVoice 6.081 & VieNeu 2.221 (RTX 3050 2 pha); 0 exception, 100% 5/5 codec."
    },
    {
      "mcode": "MOD-DATA",
      "module": "Sinh dữ liệu & Lọc 4 cổng",
      "group": "Dữ liệu",
      "feature": "Siết chặt mã kiểm tra G1–G4 (CER, ECAPA 4 enroll, CV/dF0)",
      "phase": "v1.0",
      "status": "Đã có",
      "note": "Commit e082dec + 47a4f3f: strict G1–G4 (CER≤8%, ECAPA tâm 4 enroll, dur≥1s, G4 jump_excess≤0,18)."
    },
    {
      "mcode": "MOD-PREP",
      "module": "Tiền xử lý & Kênh thoại",
      "group": "Tín hiệu",
      "feature": "Nạp âm thanh in-memory theo magic bytes (FFmpeg pipe)",
      "phase": "v0.4.1",
      "status": "Đã có",
      "note": "Hỗ trợ WAV, M4A, AAC, MP3, OGG/Opus, FLAC, AMR, WebM; không ghi đĩa."
    },
    {
      "mcode": "MOD-PREP",
      "module": "Tiền xử lý & Kênh thoại",
      "group": "Tín hiệu",
      "feature": "Chuẩn hóa 16 kHz Mono, EBU R128, P20 Trim, Repeat Padding 64k",
      "phase": "W4",
      "status": "Đã có",
      "note": "Nối lặp np.tile thay vì zero-padding (STUBBORN_FACT)."
    },
    {
      "mcode": "MOD-PREP",
      "module": "Tiền xử lý & Kênh thoại",
      "group": "Tín hiệu",
      "feature": "Mô phỏng 5 kênh nén (Clean, AAC 76k, Opus 24k, G.711, AMR-NB)",
      "phase": "W4–v0.4.1",
      "status": "Đã có",
      "note": "Liên kết đồng bộ qua base_utt trong manifest."
    },
    {
      "mcode": "MOD-PREP",
      "module": "Tiền xử lý & Kênh thoại",
      "group": "Tín hiệu",
      "feature": "RawBoost online (LnL, ISD, SSI)",
      "phase": "W5",
      "status": "Đã có",
      "note": "Giảm thêm 13,79%–22,06% EER trên kênh băng hẹp."
    },
    {
      "mcode": "MOD-PREP",
      "module": "Tiền xử lý & Kênh thoại",
      "group": "Tín hiệu",
      "feature": "Đa cửa sổ trượt & Consensus Asymmetric Veto",
      "phase": "v0.4.3–v1.0",
      "status": "Đã có",
      "note": "Tối đa 5 cửa sổ 4s/bước 1s, batch 1 forward pass."
    },
    {
      "mcode": "MOD-MOD",
      "module": "Kiến trúc mô hình",
      "group": "Mô hình",
      "feature": "Baseline cổ điển LFCC (60 chiều) + GMM (512)",
      "phase": "W5",
      "status": "Đã có",
      "note": "Chạy CPU đối chứng với học sâu."
    },
    {
      "mcode": "MOD-MOD",
      "module": "Kiến trúc mô hình",
      "group": "Mô hình",
      "feature": "SSL-AASIST (Wav2Vec2-VN + HS-GAL) & nạp offline meta device",
      "phase": "W5–v1.0",
      "status": "Đã có",
      "note": "wav2vec2_vn_config.json 2,17 KB loại bỏ hoàn toàn việc tải 1,44 GB."
    },
    {
      "mcode": "MOD-TRN",
      "module": "Huấn luyện & Xuất kết quả",
      "group": "Huấn luyện",
      "feature": "Dynamic Weighted CE & cấm dùng chung WeightedRandomSampler",
      "phase": "W5",
      "status": "Đã có",
      "note": "w_c = N / (2·N_c) qua loss_weights_from_counts."
    },
    {
      "mcode": "MOD-TRN",
      "module": "Huấn luyện & Xuất kết quả",
      "group": "Huấn luyện",
      "feature": "Huấn luyện 2 pha + AM-Softmax + head_blend_a0.75",
      "phase": "v0.9.4",
      "status": "Đã có",
      "note": "Baseline v0.9.4: out/v0.9.4/best_model.pt. Checkpoint phát hành v1.0: out/v095_expanded/B_ce/best_model.pt (Dynamic Weighted CE, Dev EER 5,32%)."
    },
    {
      "mcode": "MOD-TRN",
      "module": "Huấn luyện & Xuất kết quả",
      "group": "Huấn luyện",
      "feature": "Tái lập toàn tập 3 seed (42, 137, 2718) & xuất lịch sử epoch",
      "phase": "W9",
      "status": "Đã có",
      "note": "F1 TB 84,83% / EER 6,68% vs v0.9.4 F1 80,46% / EER 5,62%."
    },
    {
      "mcode": "MOD-EVAL",
      "module": "Đánh giá & Đối chứng",
      "group": "Đánh giá",
      "feature": "Đo mốc trước: nghe mù 72 lượt (sai 34,72%, TV 5,31s)",
      "phase": "W2",
      "status": "Đã có",
      "note": "benchmarks/human_baseline_metrics.csv."
    },
    {
      "mcode": "MOD-EVAL",
      "module": "Đánh giá & Đối chứng",
      "group": "Đánh giá",
      "feature": "Đối chứng H1 (nén kênh), H2 (Unseen TTS) & Bootstrap CI",
      "phase": "W5–v1.0",
      "status": "Đã có",
      "note": "H1 PASS nội bộ (+40,46% / +47,55%); v1.0 B_ce: Unseen VieNeu EER 11,29% (v0.9.4: 18,93% trên cùng bộ mở rộng, 11,85% trên P2 cũ)."
    },
    {
      "mcode": "MOD-EVAL",
      "module": "Đánh giá & Đối chứng",
      "group": "Đánh giá",
      "feature": "Đo độ trễ 30 lần cục bộ (trung vị 1,1014s ≤ 3,0s)",
      "phase": "W6–W10",
      "status": "Đã có",
      "note": "benchmarks/latency_benchmark.csv (không gồm mạng Telegram/cold start)."
    },
    {
      "mcode": "MOD-EVAL",
      "module": "Đánh giá & Đối chứng",
      "group": "Đánh giá",
      "feature": "Thử nghiệm Pilot & Nghiệm thu ngoài (CLB ATTT HUTECH)",
      "phase": "W8",
      "status": "Không làm",
      "note": "Chốt ngày 11/12/2026: không triển khai Pilot ngoài."
    },
    {
      "mcode": "MOD-APP",
      "module": "API, Forensics & WebGL UI",
      "group": "Ứng dụng",
      "feature": "POST /api/v1/predict + log ẩn danh SHA-256",
      "phase": "W6–v1.0",
      "status": "Đã có",
      "note": "Tuân thủ Zero-Persistence & Luật 91/2025/QH15."
    },
    {
      "mcode": "MOD-APP",
      "module": "API, Forensics & WebGL UI",
      "group": "Ứng dụng",
      "feature": "Hiệu chuẩn xác suất Temperature Scaling (T=6,0) & Borderline",
      "phase": "v0.9.4–v1.0",
      "status": "Đã có",
      "note": "Cảnh báo hổ phách khi |s - θ| ≤ 8,0. Bản live v1.0 dùng θ = −11,5357 (khóa trên Dev)."
    },
    {
      "mcode": "MOD-APP",
      "module": "API, Forensics & WebGL UI",
      "group": "Ứng dụng",
      "feature": "WebGL UI công khai chỉ hiện CASE 01–02 & Tab Kiểm định",
      "phase": "v0.9.4–v1.0",
      "status": "Đã có",
      "note": "Ẩn CASE 03 & Tab Clone; /api/v1/clone-and-audit trả HTTP 403."
    },
    {
      "mcode": "MOD-APP",
      "module": "API, Forensics & WebGL UI",
      "group": "Ứng dụng",
      "feature": "5 mẫu demo công khai VIVOS (không dùng tình nguyện viên)",
      "phase": "12/12",
      "status": "Đã có",
      "note": "Xác nhận cả 5 trả đúng nhãn trên Vercel/Modal."
    },
    {
      "mcode": "MOD-BOT",
      "module": "Telegram Bot",
      "group": "Ứng dụng",
      "feature": "Phân tích voice note kèm micro-dither RFC 3389 (σ=0,0012)",
      "phase": "v0.9.4–v1.0",
      "status": "Đã có",
      "note": "Cải thiện pass rate mic điện thoại; hỗ trợ cả polling & webhook."
    },
    {
      "mcode": "MOD-APP",
      "module": "API, Forensics & WebGL UI",
      "group": "Ứng dụng",
      "feature": "Zalo Webhook Simulator & xác thực HMAC-SHA256",
      "phase": "v0.4.1–W7",
      "status": "Một phần",
      "note": "Đã có simulator và router API; chưa kết nối OA thương mại thật."
    },
    {
      "mcode": "MOD-DEP",
      "module": "Triển khai 0đ & Đóng gói",
      "group": "Hạ tầng",
      "feature": "Demo công khai Vercel + Modal Serverless + Private HF Hub",
      "phase": "W10",
      "status": "Đã có",
      "note": "Chuyển từ HF Spaces Docker sang Modal do Spaces Docker cần PRO."
    },
    {
      "mcode": "MOD-DEP",
      "module": "Triển khai 0đ & Đóng gói",
      "group": "Hạ tầng",
      "feature": "Đóng gói hồ sơ W10 (PDF 49 trang, 12 slide HUTECH, video 3p28s)",
      "phase": "17–18/12",
      "status": "Đã có",
      "note": "Còn chờ sinh viên nộp LMS và mang bản gốc BM2 cho GVHD ký."
    },
    {
      "mcode": "MOD-DEP",
      "module": "Triển khai 0đ & Đóng gói",
      "group": "Hạ tầng",
      "feature": "Gắn tag Git v1.0 & cập nhật giấy phép LICENSE riêng cho repo",
      "phase": "Sau W10",
      "status": "Chưa có",
      "note": "Mốc hồ sơ W10 và tag Git là hai trạng thái riêng."
    },
    {
      "mcode": "MOD-TRN",
      "module": "Huấn luyện & Xuất kết quả",
      "group": "Huấn luyện",
      "feature": "Ablation Study 4 mô hình v1.0 (chốt B_ce)",
      "phase": "v1.0",
      "status": "Đã có",
      "note": "B_ce (cap 300/TTS + Dynamic Weighted CE) đạt 11,29% Unseen VieNeu (-7,64 pp vs v0.9.4), Dev 5,32%, P4 10,24%. 416 pytest đạt."
    }
  ],
  "timeline": [
    {
      "code": "W1–W2",
      "name": "Đề cương, nghe mù & mốc trước",
      "start": 1,
      "end": 2,
      "status": "Hoàn tất",
      "note": "Đo 72 lượt nghe mù: 34,72% sai, TV 5,31s"
    },
    {
      "code": "W3–W4",
      "name": "Must #1: Dữ liệu kép & 4 cổng lọc",
      "start": 3,
      "end": 4,
      "status": "Hoàn tất",
      "note": "VIVOS, CV 8.0, 5 SPK, Kaggle V22 (49.038 mẫu)"
    },
    {
      "code": "W5",
      "name": "Must #2: Baseline & nhánh A/B0/B",
      "start": 5,
      "end": 5,
      "status": "Hoàn tất",
      "note": "H1 PASS (+40,46% / +47,55%), RawBoost +13,8–22,1%"
    },
    {
      "code": "W6",
      "name": "Must #3: API, Web Demo, Bot Telegram",
      "start": 6,
      "end": 6,
      "status": "Hoàn tất",
      "note": "FastAPI in-memory, log SHA-256, AI Eval ≥30 ca"
    },
    {
      "code": "W7",
      "name": "Dual-Seen, Unseen 15 SPK, AWS & DevSecOps",
      "start": 7,
      "end": 7,
      "status": "Hoàn tất",
      "note": "V7 H2 EER 14,67%, Asymmetric Veto, 3 chứng chỉ AWS"
    },
    {
      "code": "W8",
      "name": "V8 đảo chiều, WebGL UI & hiệu chuẩn",
      "start": 8,
      "end": 8,
      "status": "Hoàn tất",
      "note": "v0.9.4 (head_blend_a0.75), T=6,0, dừng Pilot ngoài"
    },
    {
      "code": "W9",
      "name": "Tái lập 3 seed toàn tập & BM3/BM4",
      "start": 9,
      "end": 9,
      "status": "Hoàn tất",
      "note": "54.400 Train / 12.405 Dev / 15.980 Test; PDF 64 trang"
    },
    {
      "code": "W10",
      "name": "Deploy công khai 0đ, video & slide HUTECH",
      "start": 10,
      "end": 10,
      "status": "Hoàn tất cục bộ",
      "note": "Vercel + Modal, 415 test, 12 slide (18/12), chờ nộp LMS"
    },
    {
      "code": "v1.0",
      "name": "Mở trần 14.932 clone & Ablation 4 mô hình",
      "start": 11,
      "end": 11,
      "status": "Hoàn tất",
      "note": "24/12: chốt B_ce (Unseen VieNeu 11,29%, Dev 5,32%, P4 10,24%), 416 pytest"
    }
  ],
  "qna": [
    {
      "cat": "Nền tảng",
      "q": "Tại sao không dùng độ chính xác (Accuracy) làm chỉ số chính mà dùng EER?",
      "a": "Vì dữ liệu mất cân bằng nặng (trong Test Seen v0.9.4 có 13.735 giọng thật nhưng chỉ 2.245 giọng giả; trên test_v095_expanded của v1.0 là 13.735 thật / 11.105 giả). Nếu mô hình luôn đoán 'thật', Accuracy vẫn đạt 86% (v0.9.4) hoặc 55,3% (v1.0) dù bỏ sót 100% lừa đảo! EER không phụ thuộc ngưỡng chọn sẵn và cân bằng trực tiếp lỗi bỏ sót giả (APCER/FNR) với lỗi báo nhầm thật (BPCER/FPR)."
    },
    {
      "cat": "Nền tảng",
      "q": "Kết luận BONA_FIDE có nghĩa là 'chắc chắn người thân đang gọi' không?",
      "a": "Không. VieTrueVoice giải bài toán Anti-Spoofing (phát hiện dấu vết tổng hợp AI), KHÔNG phải xác thực danh tính người nói (ASV). Nhãn BONA_FIDE chỉ cho biết ít dấu hiệu tổng hợp AI; kẻ gian vẫn có thể là người thật giả mạo bằng cách khác hoặc dùng kịch bản lừa đảo."
    },
    {
      "cat": "Dữ liệu",
      "q": "Vì sao bắt buộc dùng Repeat Padding (np.tile) thay vì Zero-Padding cho clip ngắn hơn 4 giây?",
      "a": "Zero-padding tạo khoảng lặng số học tuyệt đối (x[n]=0), làm gãy tính liên tục phổ-thời gian khiến Wav2Vec 2.0 và AASIST học nhầm đoạn lặng thành dấu hiệu cắt ghép/giả mạo. Repeat Padding giữ năng lượng và phổ tự nhiên cho đủ 64.000 mẫu (4,0s ở 16 kHz)."
    },
    {
      "cat": "Dữ liệu",
      "q": "Vì sao không dùng normalize_for_eval cho văn bản đầu vào (prompt) của TTS?",
      "a": "normalize_for_eval xóa dấu câu và hạ chữ thường để so khớp WER/CER và lọc trùng. Nếu đưa chuỗi đó vào TTS, mô hình mất thông tin ngắt nghỉ và ngữ điệu gốc. Do đó prompt TTS bắt buộc giữ văn bản thô."
    },
    {
      "cat": "Mô hình",
      "q": "Dynamic Weighted Cross-Entropy hoạt động thế nào và tại sao cấm dùng chung WeightedRandomSampler?",
      "a": "Trọng số lớp tính động theo công thức w_c = N / (2 · N_c) từ số lượng thực tế của Train. Nếu dùng thêm WeightedRandomSampler để lặp lại mẫu lớp ít, mô hình bị bù trừ hai lần (double penalty), dễ học vẹt và lệch xác suất."
    },
    {
      "cat": "Mô hình",
      "q": "Tại sao phải đổi từ Max-Pooling sang Consensus Asymmetric Veto?",
      "a": "Max-Pooling thuần túy chỉ cần 1/5 cửa sổ lọt qua ngưỡng 0 là tha bổng cả clip, làm tăng bỏ sót spoof. Consensus Asymmetric Veto giữ lợi thế bảo vệ giọng thật khi mọi cửa sổ an toàn (min ≥ -12 → lấy max), nhưng khi có cửa sổ nghi giả sâu (< -12) thì siết lại bằng trung bình hoặc điểm cao nhì (nếu ≥ 6)."
    },
    {
      "cat": "Thực nghiệm",
      "q": "Tại sao v0.9.4 được giữ làm checkpoint phục vụ (trước khi thay bằng v1.0 B_ce) dù F1 trung bình 3 seed cao hơn (84,83% vs 80,46%)?",
      "a": "Vì bài toán phòng chống lừa đảo ưu tiên hạn chế bỏ sót giọng giả (FNR/APCER). v0.9.4 có EER thấp nhất (5,62% vs 6,68%) và FNR thấp hơn gần một nửa (4,99% vs 9,28%). Ngoài ra chênh lệch F1 ghép cặp có KTC 95% là [-0,95; +8,10] đpt (chứa 0), chưa đủ ý nghĩa thống kê để thay thế."
    },
    {
      "cat": "Thực nghiệm",
      "q": "Hạn chế lớn nhất của bộ dữ liệu v0.9.4 và lý do có kế hoạch sau W10 là gì?",
      "a": "Kiểm kê 11/12 phát hiện V8 gốc còn trùng câu (15/38/3), OmniVoice có điểm gán sẵn và G1–G4 chưa chặt. Sang v1.0 (24/12/2026) đã khắc phục hoàn toàn: vá G1–G4 (G4 jump_excess ≤ 0,18), vá lỗi chữ IN HOA VIVOS cho OmniVoice, sinh mới 14.932 bản Clean 4/4 (74.660 dòng 5 kênh), xác minh 0 trùng SHA-256 và 148.699/148.699 tệp đọc được."
    },
    {
      "cat": "Triển khai",
      "q": "Hệ thống bảo vệ dữ liệu sinh trắc học người dùng theo Luật 91/2025/QH15 như thế nào?",
      "a": "Mọi âm thanh upload/ghi âm được nhận diện bằng magic bytes và giải mã trực tiếp trên RAM (io.BytesIO + FFmpeg pipe:0 → pipe:1), hủy ngay sau suy luận. Nhật ký latency_log.json chỉ lưu mã băm SHA-256 thay cho tên file hay ID người dùng."
    },
    {
      "cat": "Triển khai",
      "q": "Vì sao bản demo công khai dùng Modal Serverless thay vì Hugging Face Spaces Docker?",
      "a": "Hugging Face Spaces yêu cầu gói trả phí HF PRO cho container Docker/Gradio. Giải pháp 0đ là giữ trọng số best_model.pt và 5 mẫu công khai VIVOS trong Private HF Model Hub, chạy FastAPI + Telegram Webhook trên Modal Serverless (cache bằng modal.Volume), còn giao diện WebGL đặt trên Vercel CDN."
    },
    {
      "cat": "Thực nghiệm",
      "q": "Vì sao v1.0 chọn Dynamic Weighted CE (B_ce) thay vì AM-Softmax (B_am) và vì sao phải cap CV_21f3ee0b392a8c90?",
      "a": "Ablation Study 4 mô hình trên cùng giao thức (khóa ngưỡng chỉ trên Dev) chứng minh: (1) Cap CV_21f3ee0b392a8c90 về 300 Clean/TTS (giảm từ 22,56% → 5,75% Spoof Train) giúp B_am giảm Unseen VieNeu EER từ 17,65% → 13,18% (-4,47 pp); (2) Với cùng dữ liệu B, Dynamic Weighted CE (B_ce) thắng AM-Softmax (B_am) trên mọi tập (Unseen VieNeu 11,29% vs 13,18%, Dev 5,32% vs 6,00%, P4 10,24% vs 11,78%, FNR 3,76% vs 5,82%)."
    },
    {
      "cat": "Dữ liệu",
      "q": "Khi mở trần OmniVoice trên VIVOS, lỗi gì đã khiến G1 sập về 0,6% và đã sửa thế nào?",
      "a": "Văn bản VIVOS viết IN HOA toàn bộ làm tokenizer của OmniVoice đọc sai nghiêm trọng (G1=0,6%, Pass 0,54%), trong khi CV8 chữ thường đạt G1=72,7%. Chuẩn hóa riêng đầu vào OmniVoice qua normalize_omnivoice_text() (NFC → chữ thường → viết hoa đầu câu + dấu chấm cuối câu, giữ nguyên text gốc khi chấm G1) đã kéo Pass 4/4 của OmniVoice VIVOS lên 77,90% (4.575/5.873)."
    }
  ],
  "benchmarks": [
    {
      "exp": "v1.0 B_ce (★ Chốt ứng viên)",
      "protocol": "test_v095_expanded (24.840)",
      "eer": "11,29%",
      "fnr": "3,76%",
      "fpr": "24,27%",
      "f1": "86,57%",
      "note": "AUC 0,95324; worst AAC 13,81% (giảm -7,64 pp vs v0.9.4); đạt H2 ≤ 15%"
    },
    {
      "exp": "v1.0 B_ce (Dev / Common / P4)",
      "protocol": "dev 11.401 · common · P4 1.545",
      "eer": "5,32% / 7,28% / 10,24%",
      "fnr": "5,32% / 3,76% / 10,95%",
      "fpr": "5,32% / 14,20% / 9,42%",
      "f1": "85,80% / 89,56% / 88,09%",
      "note": "Ngưỡng khóa trên Dev (-11,536); P4 AUC 0,95738"
    },
    {
      "exp": "v1.0 B_am (Ablation Loss)",
      "protocol": "test_v095_expanded (24.840)",
      "eer": "13,18%",
      "fnr": "5,82%",
      "fpr": "23,94%",
      "f1": "85,60%",
      "note": "Method B cap 300/TTS + AM-Softmax (s=30, m=0,35); P4 11,78%"
    },
    {
      "exp": "v1.0 A_am (Ablation Cap)",
      "protocol": "test_v095_expanded (24.840)",
      "eer": "17,65%",
      "fnr": "6,47%",
      "fpr": "35,80%",
      "f1": "79,32%",
      "note": "Method A không cap (CV_21f3 chiếm 22,56% spoof) + AM-Softmax"
    },
    {
      "exp": "v0.9.4 (đối chứng trên bộ mở rộng)",
      "protocol": "test_v095_expanded (24.840)",
      "eer": "18,93%",
      "fnr": "6,46%",
      "fpr": "36,97%",
      "f1": "78,72%",
      "note": "AUC 0,88765; worst AAC 22,20%; P4 gộp 10,84%"
    },
    {
      "exp": "Tai người nghe mù (W2)",
      "protocol": "72 lượt nghe",
      "eer": "34,72% (tỷ lệ lỗi)",
      "fnr": "—",
      "fpr": "—",
      "f1": "—",
      "note": "Wilson CI 95% [24,75%; 46,24%]; trung vị 5,31 giây"
    },
    {
      "exp": "v0.9.4 phát hành (Test Seen)",
      "protocol": "15.980 tệp • veto",
      "eer": "5,62%",
      "fnr": "4,99%",
      "fpr": "6,73%",
      "f1": "80,46%",
      "note": "Baseline phục vụ trước v1.0; EER và FNR thấp nhất trong đợt 3 seed"
    },
    {
      "exp": "Seed 42 (Toàn tập)",
      "protocol": "15.980 tệp • veto",
      "eer": "6,64%",
      "fnr": "8,06%",
      "fpr": "4,73%",
      "f1": "83,26%",
      "note": "Cùng cấu hình & manifest với v0.9.4"
    },
    {
      "exp": "Seed 137 (Toàn tập)",
      "protocol": "15.980 tệp • veto",
      "eer": "6,41%",
      "fnr": "7,08%",
      "fpr": "4,30%",
      "f1": "84,76%",
      "note": "Cùng cấu hình & manifest với v0.9.4"
    },
    {
      "exp": "Seed 2718 (Toàn tập)",
      "protocol": "15.980 tệp • veto",
      "eer": "6,97%",
      "fnr": "12,69%",
      "fpr": "2,39%",
      "f1": "86,48%",
      "note": "FPR thấp nhất nhưng bỏ sót spoof cao hơn"
    },
    {
      "exp": "Trung bình 3 seed",
      "protocol": "15.980 tệp • veto",
      "eer": "6,68% ± 0,28%",
      "fnr": "9,28%",
      "fpr": "3,81%",
      "f1": "84,83% ± 1,61%",
      "note": "ΔF1 vs v0.9.4 = +4,37 đpt, CI [-0,95; +8,10]"
    },
    {
      "exp": "v0.9.4 (P2 Unseen VieNeu)",
      "protocol": "14.855 tệp (1.120 giả)",
      "eer": "11,85%",
      "fnr": "21,16% (237/1.120)",
      "fpr": "—",
      "f1": "—",
      "note": "Kiểm định H2 ≤ 15%; phép thử riêng 955 tệp giả ghi 12,05%"
    },
    {
      "exp": "Độ trễ cục bộ (NFR1)",
      "protocol": "30 lần lặp",
      "eer": "—",
      "fnr": "—",
      "fpr": "—",
      "f1": "—",
      "note": "Trung vị 1,1014 giây ≤ 3,0s (thử Bot mạng: 17,09s và 0,74s)"
    }
  ],
  "glossary": [
    [
      "Anti-Spoofing",
      "Bài toán phát hiện âm thanh thật (Bona fide) hay giả do AI/TTS/VC tạo ra (Spoof)."
    ],
    [
      "APCER / FNR",
      "Tỷ lệ chấp nhận nhầm / bỏ sót giọng giả — lỗi rủi ro nhất trong phòng chống lừa đảo."
    ],
    [
      "BPCER / FPR",
      "Tỷ lệ từ chối nhầm / báo nhầm giọng người thật thành giọng giả."
    ],
    [
      "EER",
      "Equal Error Rate — tỷ lệ lỗi khi quét ngưỡng sao cho FAR = FRR (càng thấp càng tốt)."
    ],
    [
      "minDCF",
      "Minimum Detection Cost Function — hàm chi phí phát hiện có trọng số theo xác suất tấn công."
    ],
    [
      "Logit (s)",
      "Điểm thô của mô hình: s = z_bonafide − z_spoof. Với ngưỡng θ=0, s ≥ 0 là thật, s < 0 là giả."
    ],
    [
      "Borderline",
      "Vùng nghi vấn |s − θ| ≤ 8,0 trên UI/API — cảnh báo hổ phách khuyến nghị xác minh bổ sung."
    ],
    [
      "Seen / Unseen TTS",
      "Seen: bộ sinh đã có trong Train/Dev (F5, OmniVoice ở v0.9.4 và v1.0). Unseen: chưa từng gặp (VieNeu ở v0.9.4 và v1.0)."
    ],
    [
      "base_utt",
      "Mã gốc của phát ngôn để gom nhóm cùng câu qua 5 biến thể codec mà không rò rỉ split."
    ],
    [
      "Repeat Padding",
      "Nối lặp chính sóng âm (np.tile) cho đủ 64.000 mẫu thay vì đệm số 0."
    ],
    [
      "RawBoost",
      "Kỹ thuật tăng cường nhiễu phần cứng & đường truyền trên miền thời gian (LnL, ISD, SSI)."
    ],
    [
      "HS-GAL",
      "Heterogeneous Stacking Graph Attention Layer — lớp đồ thị chú ý của AASIST."
    ],
    [
      "Temperature Scaling",
      "Chia logit cho T=6,0 trước sigmoid để xác suất phản ánh đúng độ chắc chắn thực tế."
    ],
    [
      "Zero-Persistence",
      "Xử lý âm thanh 100% trên RAM, không lưu trữ bản ghi thô trên ổ đĩa."
    ],
    [
      "Magic Bytes",
      "Vài byte đầu tiên của tệp dùng nhận diện định dạng thật, bỏ qua đuôi tệp bị đổi tên."
    ]
  ],
  "stubborn_facts": [
    [
      "SF-01",
      "Repeat Padding (np.tile) cho đủ 64.000 mẫu (4,0s @ 16 kHz); cấm đệm số 0."
    ],
    [
      "SF-02",
      "Weighted CE tính động w_c = N / (2·N_c); cấm dùng chung WeightedRandomSampler."
    ],
    [
      "SF-03",
      "Hard Text-Disjoint theo thứ tự Test → Dev → Train và tách ref/enroll khỏi eval."
    ],
    [
      "SF-04",
      "Phân loại Seen/Unseen theo phiên bản: v0.9.4 và v1.0 (Seen: F5, OmniVoice | Unseen: VieNeu); loại Kokoro."
    ],
    [
      "SF-05",
      "normalize_for_eval chỉ dùng cho Gate 1 & lọc trùng; prompt TTS giữ văn bản thô."
    ],
    [
      "SF-06",
      "Log latency_log.json bắt buộc băm SHA-256 thay tên file/ID (Luật 91/2025/QH15)."
    ],
    [
      "SF-07",
      "API/Bot xử lý âm thanh 100% in-memory trên RAM, hủy tệp tạm ngay lập tức."
    ],
    [
      "SF-08",
      "Nhận diện định dạng qua magic bytes + FFmpeg pipe; không tin phần mở rộng tệp."
    ],
    [
      "SF-09",
      "Cô lập 5 tình nguyện viên SPK_0003–0007 khỏi Train/Dev; SPK_0001 ở Train (v0.9.4 và v1.0)."
    ],
    [
      "SF-10",
      "Kênh Zalo Dual Profile: aac_zalo_76k & opus_zalo_24k liên kết bằng base_utt."
    ],
    [
      "SF-11",
      "Mọi commit do AI tạo bắt buộc có tiền tố [AI]; không tự commit/push/tag/nộp LMS."
    ],
    [
      "SF-12",
      "Luôn đồng bộ tài liệu (AGENTS, PLAN, howtorun, docs/) khi có thay đổi kỹ thuật."
    ]
  ]
};
