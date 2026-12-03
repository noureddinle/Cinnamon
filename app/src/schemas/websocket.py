from __future__ import annotations

from typing import Annotated, Literal

from pydantic import Field

from app.src.schemas.common import BaseSchema
from app.src.schemas.transcription import LiveTranscriptionChunk


class StartTranscriptionMessage(BaseSchema):
    type: Literal["start"] = "start"

    language: str | None = None

    audio_format: Literal["pcm_s16le"] = "pcm_s16le"

    sample_rate: int = Field(
        default=16_000,
        ge=8_000,
        le=96_000,
    )

    channels: Literal[1] = 1

    flush_seconds: float = Field(
        default=3.0,
        ge=0.5,
        le=10.0,
    )


class StopTranscriptionMessage(BaseSchema):
    type: Literal["stop"] = "stop"


class PingMessage(BaseSchema):
    type: Literal["ping"] = "ping"

    request_id: str | None = None


ClientMessage = Annotated[
    StartTranscriptionMessage | StopTranscriptionMessage | PingMessage,
    Field(discriminator="type"),
]


class ReadyMessage(BaseSchema):
    type: Literal["ready"] = "ready"

    session_id: str
    connection_id: str

    audio_format: str
    sample_rate: int
    channels: int


class TranscriptMessage(BaseSchema):
    type: Literal["transcript"] = "transcript"

    chunk: LiveTranscriptionChunk


class PongMessage(BaseSchema):
    type: Literal["pong"] = "pong"

    request_id: str | None = None


class StoppedMessage(BaseSchema):
    type: Literal["stopped"] = "stopped"

    session_id: str


class WebSocketErrorMessage(BaseSchema):
    type: Literal["error"] = "error"

    code: str
    message: str

    retryable: bool = False
