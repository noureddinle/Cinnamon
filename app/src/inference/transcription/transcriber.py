from __future__ import annotations

import asyncio
from pathlib import Path
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from faster_whisper.transcribe import Segment

from app.src.core.config import settings
from app.src.core.exceptions import (
    TranscriptionError,
)
from src.inferance.transcription.audio import (
    validate_audio_file,
)
from src.inferance.transcription.lang import (
    normalize_language,
)
from src.inferance.transcription.model import (
    get_whisper_model,
)
from app.src.schemas.transcription import (
    TranscriptionRequest,
    TranscriptionResponse,
    TranscriptionSegment,
    TranscriptionWord,
)


async def transcribe_file(
    path: str | Path,
    request: TranscriptionRequest | None = None,
) -> TranscriptionResponse:
    """
    Transcribe an audio file without blocking FastAPI's event loop.

    faster-whisper inference is synchronous, therefore inference is
    executed in a worker thread.
    """

    audio_path = validate_audio_file(path)

    options = request or TranscriptionRequest()

    return await asyncio.to_thread(
        _transcribe_sync,
        audio_path,
        options,
    )


def _transcribe_sync(
    path: Path,
    request: TranscriptionRequest,
) -> TranscriptionResponse:
    model = get_whisper_model()

    language = normalize_language(request.language or settings.whisper_language)

    try:
        segments_generator, info = model.transcribe(
            str(path),
            language=language,
            beam_size=(settings.whisper_beam_size),
            word_timestamps=(request.word_timestamps and settings.whisper_word_timestamps),
            vad_filter=(request.vad_enabled),
            vad_parameters={
                "min_silence_duration_ms": 500,
            }
            if request.vad_enabled
            else None,
        )

        # Important:
        # faster-whisper returns a generator.
        # Actual inference happens while consuming it.
        raw_segments = list(segments_generator)

    except Exception as exc:
        raise TranscriptionError("Whisper transcription failed.") from exc

    segments = [_convert_segment(segment) for segment in raw_segments if segment.text.strip()]

    full_text = " ".join(segment.text for segment in segments).strip()

    detected_language = getattr(
        info,
        "language",
        None,
    )

    language_probability = getattr(
        info,
        "language_probability",
        None,
    )

    duration = float(
        getattr(
            info,
            "duration",
            0.0,
        )
    )

    return TranscriptionResponse(
        language=detected_language,
        language_probability=(
            float(language_probability) if language_probability is not None else None
        ),
        duration=duration,
        text=full_text,
        segments=segments,
    )


def _convert_segment(
    segment: Segment,
) -> TranscriptionSegment:
    words: list[TranscriptionWord] = []

    if segment.words:
        words = [
            TranscriptionWord(
                start=float(word.start),
                end=float(word.end),
                text=word.word.strip(),
                probability=(float(word.probability) if word.probability is not None else None),
            )
            for word in segment.words
            if word.word.strip()
        ]

    return TranscriptionSegment(
        id=int(segment.id),
        start=float(segment.start),
        end=float(segment.end),
        text=segment.text.strip(),
        words=words,
    )
