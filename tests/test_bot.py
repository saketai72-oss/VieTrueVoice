"""Unit tests for the Telegram bot handlers."""

import asyncio
from unittest.mock import AsyncMock, MagicMock
import pytest

from src.app.bot import build_bot_app, handle_voice_message


class StubModel:
    def __init__(self, score_val=1.5):
        self.score_val = score_val

    def score(self, waveform):
        import torch
        return torch.tensor([self.score_val], device=waveform.device)


@pytest.mark.anyio
async def test_handle_voice_message_bonafide():
    # Make mock update with a voice file
    update = MagicMock()
    context = MagicMock()

    file_mock = AsyncMock()
    # 0.5s of 16kHz sine wave
    import io, wave, numpy as np
    sample_rate = 16000
    samples = (np.sin(2 * np.pi * 220 * np.arange(8000) / sample_rate) * 12000).astype("<i2").tobytes()
    out_buf = io.BytesIO()
    with wave.open(out_buf, "wb") as wf:
        wf.setnchannels(1); wf.setsampwidth(2); wf.setframerate(sample_rate); wf.writeframes(samples)
    raw_wav = out_buf.getvalue()

    async def fake_download_to_memory(out):
        out.write(raw_wav)
        return out

    file_mock.download_to_memory = fake_download_to_memory

    voice_mock = MagicMock()
    voice_mock.get_file = AsyncMock(return_value=file_mock)
    update.message.voice = voice_mock
    update.message.audio = None
    update.message.reply_text = AsyncMock()

    model = StubModel(score_val=2.5)
    await handle_voice_message(update, context, model=model, device="cpu")

    update.message.reply_text.assert_called_once()
    reply = update.message.reply_text.call_args[0][0]
    assert "GIỌNG NÓI THẬT" in reply or "THẬT" in reply
    assert "Độ tin cậy" in reply


@pytest.mark.anyio
async def test_handle_voice_message_spoof():
    update = MagicMock()
    context = MagicMock()

    file_mock = AsyncMock()
    import io, wave, numpy as np
    sample_rate = 16000
    samples = (np.sin(2 * np.pi * 220 * np.arange(8000) / sample_rate) * 12000).astype("<i2").tobytes()
    out_buf = io.BytesIO()
    with wave.open(out_buf, "wb") as wf:
        wf.setnchannels(1); wf.setsampwidth(2); wf.setframerate(sample_rate); wf.writeframes(samples)
    raw_wav = out_buf.getvalue()

    async def fake_download_to_memory(out):
        out.write(raw_wav)
        return out

    file_mock.download_to_memory = fake_download_to_memory

    voice_mock = MagicMock()
    voice_mock.get_file = AsyncMock(return_value=file_mock)
    update.message.voice = voice_mock
    update.message.audio = None
    update.message.reply_text = AsyncMock()

    model = StubModel(score_val=-2.5)
    await handle_voice_message(update, context, model=model, device="cpu")

    update.message.reply_text.assert_called_once()
    reply = update.message.reply_text.call_args[0][0]
    assert "GIẢ MẠO" in reply
    assert "CẢNH BÁO" in reply or "Khuyến cáo" in reply


@pytest.mark.anyio
async def test_handle_voice_message_applies_micro_dither_for_voice_note(tmp_path):
    """Live Telegram voice notes (message.voice) get micro comfort dither (0.0012) & anonymous logging."""
    import io, json, wave, numpy as np, torch
    from src.app.bot import VOICE_NOTE_DITHER_STD

    sample_rate = 16000
    # 1.0s dead-gated silence + 1.0s moderate tone (simulates smartphone OS noise gate)
    silence = np.zeros(sample_rate, dtype=np.float32)
    tone = (np.sin(2 * np.pi * 220 * np.arange(sample_rate) / sample_rate) * 0.25).astype(np.float32)
    sig = np.concatenate([silence, tone])
    pcm = (sig * 32767).astype("<i2").tobytes()
    buf_in = io.BytesIO()
    with wave.open(buf_in, "wb") as wf:
        wf.setnchannels(1); wf.setsampwidth(2); wf.setframerate(sample_rate); wf.writeframes(pcm)
    raw_wav = buf_in.getvalue()

    captured = {}

    class InspectModel:
        def score(self, waveform):
            captured["silence_std"] = float(waveform[0, :sample_rate].std().item())
            captured["max_abs"] = float(waveform.abs().max().item())
            return torch.full((waveform.shape[0],), 15.0, device=waveform.device)

    update = MagicMock()
    context = MagicMock()
    file_mock = AsyncMock()

    async def fake_dl(out):
        out.write(raw_wav)
        return out

    file_mock.download_to_memory = fake_dl
    voice_mock = MagicMock()
    voice_mock.get_file = AsyncMock(return_value=file_mock)
    update.message.voice = voice_mock
    update.message.audio = None
    update.message.reply_text = AsyncMock()

    log_file = tmp_path / "latency_log.json"
    await handle_voice_message(
        update, context, model=InspectModel(), device="cpu", latency_log_path=log_file
    )

    # Dead silence floor gets restored near VOICE_NOTE_DITHER_STD without peak-0.95 amplification
    assert abs(captured["silence_std"] - VOICE_NOTE_DITHER_STD) < 0.0004
    assert captured["max_abs"] < 0.40
    reply = update.message.reply_text.call_args[0][0]
    assert "92.4%" in reply

    entries = json.loads(log_file.read_text(encoding="utf-8"))
    assert len(entries) == 1
    assert entries[0]["source"] == "telegram_voice"
    assert len(entries[0]["audio_sha256"]) == 64
    assert entries[0]["predicted_label"] == "BONA_FIDE"
    assert entries[0]["window_scores"] == [15.0]


@pytest.mark.anyio
async def test_handle_voice_message_skips_dither_for_uploaded_audio_file():
    """Uploaded audio files (message.audio) must NOT receive voice-note comfort dither."""
    import io, wave, numpy as np, torch

    sample_rate = 16000
    silence = np.zeros(sample_rate, dtype=np.float32)
    tone = (np.sin(2 * np.pi * 220 * np.arange(sample_rate) / sample_rate) * 0.25).astype(np.float32)
    pcm = (np.concatenate([silence, tone]) * 32767).astype("<i2").tobytes()
    buf_in = io.BytesIO()
    with wave.open(buf_in, "wb") as wf:
        wf.setnchannels(1); wf.setsampwidth(2); wf.setframerate(sample_rate); wf.writeframes(pcm)
    raw_wav = buf_in.getvalue()

    captured = {}

    class InspectModel:
        def score(self, waveform):
            captured["silence_max"] = float(waveform[0, :sample_rate].abs().max().item())
            return torch.full((waveform.shape[0],), -14.0, device=waveform.device)

    update = MagicMock()
    context = MagicMock()
    file_mock = AsyncMock()

    async def fake_dl(out):
        out.write(raw_wav)
        return out

    file_mock.download_to_memory = fake_dl
    audio_mock = MagicMock()
    audio_mock.get_file = AsyncMock(return_value=file_mock)
    update.message.voice = None
    update.message.audio = audio_mock
    update.message.reply_text = AsyncMock()

    await handle_voice_message(update, context, model=InspectModel(), device="cpu")
    assert captured["silence_max"] == 0.0
    reply = update.message.reply_text.call_args[0][0]
    assert "GIẢ MẠO" in reply
