from __future__ import annotations

import asyncio

from app.src.core.config import settings
from app.src.core.exceptions import InvalidAudioError, TranscriptionError
from src.inferance.transcription.audio import pcm16_to_float32
from src.inferance.transcription.lang import normalize_language
from src.inferance.transcription.model import get_whisper_model
from app.src.schemas.transcription import LiveTranscriptionChunk


class TranscriptionSession:
    """Transcribe bounded, sequential windows of 16 kHz mono PCM16 audio."""

    def __init__(
        self,
        *,
        session_id: str,
        language: str | None = None,
        flush_seconds: float = 3.0,
    ) -> None:
        if not 0.5 <= flush_seconds <= 10.0:
            raise InvalidAudioError("flush_seconds must be between 0.5 and 10.")
        self.session_id = session_id
        self._language = normalize_language(language or settings.whisper_language)
        self._threshold = int(flush_seconds * 16_000) * 2
        self._buffer = bytearray()
        self._samples = 0
        self._sequence = 0
        self._closed = False

    async def add_audio(self, audio: bytes) -> LiveTranscriptionChunk | None:
        if self._closed:
            raise RuntimeError("Transcription session is closed.")
        if len(audio) % 2:
            raise InvalidAudioError("PCM16 payload contains an incomplete sample.")
        self._buffer.extend(audio)
        if len(self._buffer) < self._threshold:
            return None
        return await self._flush()

    async def close(self) -> LiveTranscriptionChunk | None:
        if self._closed:
            return None
        self._closed = True
        return await self._flush()

    async def _flush(self) -> LiveTranscriptionChunk | None:
        if not self._buffer:
            return None
        audio = bytes(self._buffer)
        self._buffer.clear()
        start = self._samples / 16_000
        self._samples += len(audio) // 2
        text = await asyncio.to_thread(self._transcribe, audio)
        if not text:
            return None
        chunk = LiveTranscriptionChunk(
            session_id=self.session_id,
            sequence=self._sequence,
            text=text,
            start=start,
            end=self._samples / 16_000,
            is_final=True,
        )
        self._sequence += 1
        return chunk

    def _transcribe(self, audio: bytes) -> str:
        model = get_whisper_model()
        try:
            segments, _ = model.transcribe(
                pcm16_to_float32(audio),
                language=self._language,
                beam_size=settings.whisper_beam_size,
                word_timestamps=False,
                vad_filter=True,
            )
            return " ".join(segment.text.strip() for segment in segments).strip()
        except Exception as exc:
            raise TranscriptionError("Live Whisper transcription failed.") from exc
