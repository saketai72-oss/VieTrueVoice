"""Telegram bot for VieTrueVoice anti-spoofing voice verification."""

from __future__ import annotations
import asyncio
import hashlib
import hmac
import inspect
import io
import os
import time
from pathlib import Path
from typing import Any, Callable

from fastapi import APIRouter, HTTPException, Request
import numpy as np
import torch
from telegram import Update
from telegram.ext import Application, CommandHandler, ContextTypes, MessageHandler, filters
from telegram.request import HTTPXRequest

from src.app.decision import classify_score, platt_calibrator
from src.app.server import (
    DEFAULT_CHECKPOINT,
    TARGET_SAMPLE_COUNT,
    _append_latency_log,
    _default_model_loader,
    _load_audio_in_memory,
)
from src.preprocessing.pooling import extract_window_batch, pool_scores

# RFC 3389 micro comfort dither (-58 dBFS) applied ONLY to live Telegram voice notes
# (message.voice) to counteract smartphone OS noise-gating/ANS without blurring TTS artifacts.
VOICE_NOTE_DITHER_STD: float = 0.0012


async def start_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if update.message:
        await update.message.reply_text(
            "🛡️ *Chào mừng bạn đến với VieTrueVoice Bot!*\n\n"
            "Hãy chuyển tiếp (forward) hoặc gửi một *tin nhắn thoại* hoặc *file âm thanh* nghi ngờ vào đây. "
            "Hệ thống AI sẽ phân tích trực tiếp trên RAM và phản hồi kết quả trong vòng 1-2 giây.\n\n"
            "🔒 *Bảo mật*: Mọi âm thanh được xóa hủy ngay sau khi suy luận, tuân thủ Luật 91/2025/QH15.",
            parse_mode="Markdown",
        )


async def handle_voice_message(
    update: Update,
    context: ContextTypes.DEFAULT_TYPE,
    model: Any = None,
    checkpoint_path: Path | str = DEFAULT_CHECKPOINT,
    device: str = "cpu",
    threshold: float = 0.0,
    calibrator: Any = platt_calibrator,
    latency_log_path: Path | str | None = None,
) -> None:
    if not update.message:
        return

    message = update.message
    is_voice_note = message.voice is not None
    voice_target = message.voice or message.audio
    if not voice_target:
        await message.reply_text("⚠️ Vui lòng gửi một tin nhắn thoại hoặc tệp âm thanh hợp lệ.")
        return

    # Check model
    active_model = model
    if active_model is None:
        active_model = _default_model_loader(checkpoint_path, device)
        if active_model is None:
            await message.reply_text("❌ Lỗi: Hệ thống chưa nạp được mô hình kiểm định.")
            return

    t0 = time.perf_counter()

    try:
        try:
            if message.chat:
                await message.chat.send_action("typing")
        except Exception:
            pass

        try:
            file_obj = await voice_target.get_file(read_timeout=30.0)
        except TypeError:
            file_obj = await voice_target.get_file()

        buf = io.BytesIO()
        try:
            download_res = file_obj.download_to_memory(buf, read_timeout=30.0)
        except TypeError:
            download_res = file_obj.download_to_memory(buf)

        if inspect.isawaitable(download_res):
            await download_res
        raw_bytes = buf.getvalue()

        if not raw_bytes:
            await message.reply_text("❌ Không thể tải nội dung âm thanh.")
            return

        full_sha256 = hashlib.sha256(raw_bytes).hexdigest()
        audio_hash = full_sha256[:16]
        t_infer = time.perf_counter()
        audio_data = _load_audio_in_memory(raw_bytes)
        # Multi-window extraction (STUBBORN_FACT: repeat padding <64k, single batched forward pass)
        # Apply micro comfort dither ONLY on live Telegram voice notes (message.voice) to compensate
        # for forced smartphone OS noise gating/ANS; keep raw waveform for uploaded audio files.
        windows_batch = extract_window_batch(
            audio_data,
            win=TARGET_SAMPLE_COUNT,
            hop=16000,
            max_windows=5,
            apply_dither=is_voice_note,
            dither_std=VOICE_NOTE_DITHER_STD,
            dense_slicing=True,
        ).to(device)
        n_windows = int(windows_batch.shape[0])

        with torch.inference_mode():
            score_tensor = active_model.score(windows_batch)
            if isinstance(score_tensor, torch.Tensor):
                scores_np = score_tensor.squeeze(-1).float().cpu().numpy()
            else:
                scores_np = np.asarray(score_tensor)
            if scores_np.ndim == 0:
                scores_np = np.array([float(scores_np)])
            raw_score = float(pool_scores(scores_np, mode="asymmetric_veto"))

        latency_infer = time.perf_counter() - t_infer
        latency_total = time.perf_counter() - t0
        decision = classify_score(
            raw_score,
            threshold=threshold,
            calibrator=calibrator,
            window_scores=scores_np,
        )

        # Anonymous SHA-256 logging (STUBBORN_FACT: no PII, no audio stored)
        win_scores_list = [round(float(s), 4) for s in scores_np.reshape(-1)]
        src_kind = "telegram_voice" if is_voice_note else "telegram_audio"
        print(
            f"[BOT] {src_kind} sha256={audio_hash} label={decision.prediction} "
            f"score={raw_score:+.4f} conf={(decision.confidence or 0.0)*100:.1f}% "
            f"wins={win_scores_list} dur={len(audio_data)/16000:.2f}s infer={latency_infer:.2f}s",
            flush=True,
        )
        if latency_log_path is not None:
            from datetime import datetime, timezone
            import uuid
            _append_latency_log(
                Path(latency_log_path),
                {
                    "request_id": f"tg_{uuid.uuid4().hex[:12]}",
                    "source": src_kind,
                    "audio_sha256": full_sha256,
                    "predicted_label": decision.prediction,
                    "raw_score": round(raw_score, 4),
                    "window_scores": win_scores_list,
                    "threshold": round(float(threshold), 4),
                    "confidence_score": round(float(decision.confidence), 4) if decision.confidence is not None else None,
                    "latency_sec": round(latency_infer, 4),
                    "n_windows": n_windows,
                    "timestamp": datetime.now(timezone.utc).isoformat(),
                },
            )

        if decision.confidence_calibrated and decision.confidence is not None:
            conf_str = f"`{decision.confidence * 100:.1f}%` (Đã hiệu chuẩn Platt Scaling)"
        else:
            conf_str = "Chưa hiệu chuẩn xác suất phần trăm"

        if decision.is_bonafide:
            reply = (
                f"🛡️ *KẾT QUẢ: GIỌNG NÓI THẬT (BONAFIDE)*\n\n"
                f"• *Điểm phân định (Raw score)*: `{raw_score:+.4f}` (Ngưỡng: `{threshold:+.4f}`)\n"
                f"• *Phân tích đa cửa sổ*: `{n_windows}` cửa sổ trượt (Asymmetric Veto)\n"
                f"• *Độ tin cậy*: {conf_str}\n"
                f"• *Thời gian xử lý*: `{latency_infer:.2f}s` (Mạng Telegram: `{latency_total:.2f}s`)\n"
                f"• *Mã băm kiểm định*: `{audio_hash}...`\n\n"
                f"✅ *Đánh giá*: Âm thanh tự nhiên, không phát hiện dấu vết công nghệ tổng hợp giọng nói AI."
            )
        else:
            reply = (
                f"🚨 *CẢNH BÁO LỪA ĐẢO: ĐÂY LÀ GIỌNG NÓI GIẢ MẠO (SPOOF)*\n\n"
                f"• *Điểm phân định (Raw score)*: `{raw_score:+.4f}` (Ngưỡng: `{threshold:+.4f}`)\n"
                f"• *Phân tích đa cửa sổ*: `{n_windows}` cửa sổ trượt (Asymmetric Veto)\n"
                f"• *Độ tin cậy phát hiện*: {conf_str}\n"
                f"• *Thời gian xử lý*: `{latency_infer:.2f}s` (Mạng Telegram: `{latency_total:.2f}s`)\n"
                f"• *Mã băm kiểm định*: `{audio_hash}...`\n\n"
                f"⚠️ *KHUYẾN CÁO KHẨN CẤP*:\n"
                f"1. Tuyệt đối *KHÔNG* chuyển tiền hoặc cung cấp mã OTP.\n"
                f"2. Hãy gọi điện trực tiếp lại cho người thân bằng số điện thoại di động thông thường để xác minh danh tính."
            )

        await message.reply_text(reply, parse_mode="Markdown")

    except Exception as exc:
        await message.reply_text(f"❌ Lỗi khi phân tích âm thanh: {exc}\n\n👉 Vui lòng thử gửi lại một lần nữa.")


def build_bot_app(
    token: str,
    model: Any = None,
    device: str = "cpu",
    threshold: float = 0.0,
    calibrator: Any = platt_calibrator,
    latency_log_path: Path | str | None = Path("benchmarks/latency_log.json"),
) -> Application:
    request_cfg = HTTPXRequest(
        connection_pool_size=16,
        read_timeout=30.0,
        write_timeout=30.0,
        connect_timeout=20.0,
        pool_timeout=10.0,
    )
    app = Application.builder().token(token).request(request_cfg).build()
    app.add_handler(CommandHandler("start", start_command))
    app.add_handler(CommandHandler("help", start_command))

    async def _on_voice(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
        await handle_voice_message(
            update,
            context,
            model=model,
            device=device,
            threshold=threshold,
            calibrator=calibrator,
            latency_log_path=latency_log_path,
        )

    app.add_handler(MessageHandler(filters.VOICE | filters.AUDIO, _on_voice))
    return app


def create_telegram_webhook_router(
    token: str,
    model: Any,
    device: str = "cpu",
    threshold: float = 0.0,
    latency_log_path: Path | str | None = Path("benchmarks/latency_log.json"),
    webhook_secret: str | None = None,
    bot_app_factory: Callable[..., Any] | None = None,
) -> APIRouter:
    """Create FastAPI webhook router dispatching Telegram updates to a shared model instance."""
    factory = bot_app_factory or build_bot_app
    bot_app = factory(
        token=token,
        model=model,
        device=device,
        threshold=threshold,
        latency_log_path=latency_log_path,
    )
    expected_secret = (
        webhook_secret if webhook_secret is not None else os.environ.get("TELEGRAM_WEBHOOK_SECRET", "")
    ).strip()

    router = APIRouter(prefix="/api/v1/telegram", tags=["telegram"])
    init_lock = asyncio.Lock()
    initialized = False

    @router.post("/webhook")
    async def telegram_webhook(request: Request) -> dict[str, bool]:
        nonlocal initialized
        if expected_secret:
            provided = request.headers.get("x-telegram-bot-api-secret-token", "")
            if not hmac.compare_digest(provided, expected_secret):
                raise HTTPException(status_code=403, detail="Invalid Telegram webhook secret")

        try:
            payload = await request.json()
        except Exception as exc:
            raise HTTPException(status_code=400, detail="Invalid Telegram update payload") from exc

        if not isinstance(payload, dict):
            raise HTTPException(status_code=400, detail="Invalid Telegram update payload")

        if not initialized:
            async with init_lock:
                if not initialized:
                    await bot_app.initialize()
                    initialized = True

        update = Update.de_json(payload, bot_app.bot)
        if update is not None:
            await bot_app.process_update(update)
        return {"ok": True}

    return router


def main() -> None:
    import argparse
    import os

    try:
        from dotenv import load_dotenv
        load_dotenv()
    except ImportError:
        pass

    parser = argparse.ArgumentParser(description="Khởi chạy VieTrueVoice Telegram Bot")
    parser.add_argument("--token", default=os.getenv("TELEGRAM_BOT_TOKEN"),
                        help="Telegram Bot Token từ @BotFather (hoặc đặt biến môi trường TELEGRAM_BOT_TOKEN)")
    parser.add_argument("--checkpoint", default=str(DEFAULT_CHECKPOINT),
                        help="Đường dẫn file trọng số checkpoint mô hình")
    parser.add_argument("--device", default="cuda" if torch.cuda.is_available() else "cpu",
                        help="Thiết bị suy luận (cuda hoặc cpu)")
    parser.add_argument("--threshold", type=float, default=0.0,
                        help="Ngưỡng phân định (mặc định: 0.0)")
    args = parser.parse_args()

    token = args.token
    if not token:
        print("⏸️ [VieTrueVoice Bot Daemon] Chưa có Telegram Bot Token. Đang tạm dừng chờ cấu hình...")
        print("👉 Hướng dẫn lấy token:")
        print("   1. Mở Telegram, tìm kiếm bot @BotFather (https://t.me/BotFather) và gửi lệnh /newbot")
        print("   2. Sao chép API Token nhận được (dạng: 123456789:ABCdefGhI...)")
        print("   3. Đặt vào file .env: TELEGRAM_BOT_TOKEN=<TOKEN_CỦA_BẠN>")
        print("   4. Khởi động lại bot bằng lệnh: docker compose restart bot")
        try:
            while True:
                time.sleep(3600)
        except (KeyboardInterrupt, SystemExit):
            return

    print("=" * 60)
    print("🛡️ KHỞI ĐỘNG VieTrueVoice TELEGRAM BOT")
    print("=" * 60)
    print(f"📦 Checkpoint: {args.checkpoint}")
    print(f"⚙️ Thiết bị:   {args.device}")
    print(f"🎯 Ngưỡng:     {args.threshold:+.4f}")
    print(f"🌊 Pooling:    Consensus Asymmetric Veto (win=64k, hop=16k, max=5)")
    print("🤖 Đang tải mô hình...")

    loaded_model = _default_model_loader(args.checkpoint, args.device)
    if loaded_model is None:
        print("❌ LỖI: Không thể nạp mô hình từ checkpoint!")
        return

    print("✅ Nạp mô hình thành công!")
    print("🚀 Đang kết nối tới Telegram và bắt đầu lắng nghe tin nhắn thoại...")
    print("   (Nhấn Ctrl+C để dừng bot)")
    print("=" * 60)

    app = build_bot_app(
        token=token,
        model=loaded_model,
        device=args.device,
        threshold=args.threshold,
    )
    app.run_polling()


if __name__ == "__main__":
    main()
