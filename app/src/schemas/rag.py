from __future__ import annotations

from uuid import UUID

from pydantic import Field

from app.src.schemas.common import (
    BaseSchema,
    TokenUsage,
)


class RAGQuestionRequest(BaseSchema):
    workspace_id: UUID

    question: str = Field(
        min_length=2,
        max_length=4_000,
    )

    meeting_ids: list[UUID] | None = None

    top_k: int = Field(
        default=8,
        ge=1,
        le=20,
    )

    min_score: float | None = Field(
        default=None,
        ge=-1,
        le=1,
    )


class RAGSource(BaseSchema):
    source_id: str

    chunk_id: str

    meeting_id: UUID

    sequence: int = Field(ge=0)

    text: str

    start: float = Field(ge=0)
    end: float = Field(gt=0)

    speakers: list[str] = Field(
        default_factory=list,
    )

    segment_ids: list[int] = Field(
        default_factory=list,
    )

    score: float = Field(
        ge=-1,
        le=1,
    )


class RAGContext(BaseSchema):
    text: str

    token_count: int = Field(
        ge=0,
    )

    sources: list[RAGSource] = Field(
        default_factory=list,
    )


class GroundedAnswer(BaseSchema):
    answer: str = Field(
        min_length=1,
    )

    source_ids: list[str] = Field(
        default_factory=list,
    )


class RAGAnswerResponse(BaseSchema):
    answer: str

    sources: list[RAGSource] = Field(
        default_factory=list,
    )

    usage: TokenUsage = Field(
        default_factory=TokenUsage,
    )
