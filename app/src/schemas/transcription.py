# src/schemas/transcription.py

from __future__ import annotations

from pydantic import Field

from app.src.schemas.common import BaseSchema


class TranscriptionRequest(BaseSchema):
    language: str | None = None
    word_timestamps: bool = True
    vad_enabled: bool = True


class TranscriptionWord(BaseSchema):
    start: float = Field(ge=0)
    end: float = Field(ge=0)

    text: str

    probability: float | None = Field(
        default=None,
        ge=0,
        le=1,
    )


class TranscriptionSegment(BaseSchema):
    id: int = Field(ge=0)

    start: float = Field(ge=0)
    end: float = Field(ge=0)

    text: str = Field(min_length=1)

    speaker: str | None = None

    words: list[TranscriptionWord] = Field(
        default_factory=list,
    )


class TranscriptionResponse(BaseSchema):
    language: str | None = None

    language_probability: float | None = Field(
        default=None,
        ge=0,
        le=1,
    )

    duration: float = Field(ge=0)

    text: str

    segments: list[TranscriptionSegment]


class LiveTranscriptionChunk(BaseSchema):
    session_id: str

    sequence: int = Field(ge=0)

    text: str

    start: float = Field(ge=0)
    end: float = Field(ge=0)

    is_final: bool = False


class LiveTranscriptionEvent(BaseSchema):
    session_id: str

    type: str = "transcript"

    chunk: LiveTranscriptionChunk
