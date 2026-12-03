from __future__ import annotations

from pydantic import Field, model_validator

from app.src.schemas.common import BaseSchema


class ChunkingOptions(BaseSchema):
    target_tokens: int = Field(
        default=350,
        ge=50,
        le=2_000,
    )

    max_tokens: int = Field(
        default=500,
        ge=100,
        le=4_000,
    )

    min_tokens: int = Field(
        default=100,
        ge=0,
        le=1_000,
    )

    overlap_tokens: int = Field(
        default=60,
        ge=0,
        le=500,
    )

    max_gap_seconds: float = Field(
        default=8.0,
        ge=0,
        le=120,
    )

    @model_validator(mode="after")
    def validate_limits(self) -> ChunkingOptions:
        if self.target_tokens > self.max_tokens:
            raise ValueError("target_tokens cannot exceed max_tokens.")

        if self.min_tokens > self.target_tokens:
            raise ValueError("min_tokens cannot exceed target_tokens.")

        if self.overlap_tokens >= self.max_tokens:
            raise ValueError("overlap_tokens must be smaller than max_tokens.")

        return self


class ChunkUnit(BaseSchema):
    segment_id: int = Field(ge=0)

    text: str = Field(min_length=1)

    start: float = Field(ge=0)
    end: float = Field(gt=0)

    speaker: str | None = None

    token_count: int = Field(gt=0)

    is_overlap: bool = False

    @model_validator(mode="after")
    def validate_times(self) -> ChunkUnit:
        if self.end <= self.start:
            raise ValueError("Chunk unit end must be greater than start.")

        return self


class TranscriptChunk(BaseSchema):
    sequence: int = Field(ge=0)

    text: str = Field(min_length=1)

    start: float = Field(ge=0)
    end: float = Field(gt=0)

    token_count: int = Field(gt=0)

    speakers: list[str] = Field(
        default_factory=list,
    )

    segment_ids: list[int] = Field(
        default_factory=list,
    )

    overlap_segment_ids: list[int] = Field(
        default_factory=list,
    )


class ChunkingResponse(BaseSchema):
    chunks: list[TranscriptChunk] = Field(
        default_factory=list,
    )

    total_chunks: int = Field(ge=0)

    source_tokens: int = Field(ge=0)
