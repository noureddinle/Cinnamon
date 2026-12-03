from __future__ import annotations

from uuid import UUID

from pydantic import Field, model_validator

from app.src.schemas.common import BaseSchema


class VectorChunkWrite(BaseSchema):
    chunk_id: str = Field(
        min_length=1,
        max_length=128,
    )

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

    embedding: list[float] = Field(
        min_length=1,
    )

    @model_validator(mode="after")
    def validate_times(
        self,
    ) -> VectorChunkWrite:
        if self.end <= self.start:
            raise ValueError("Chunk end must be greater than start.")

        return self


class SyncMeetingChunksRequest(BaseSchema):
    workspace_id: UUID
    meeting_id: UUID

    embedding_model: str = Field(
        min_length=1,
        max_length=255,
    )

    chunks: list[VectorChunkWrite] = Field(
        default_factory=list,
        max_length=1_000,
    )

    @model_validator(mode="after")
    def validate_chunks(
        self,
    ) -> SyncMeetingChunksRequest:
        chunk_ids = [chunk.chunk_id for chunk in self.chunks]

        if len(chunk_ids) != len(set(chunk_ids)):
            raise ValueError("Chunk IDs must be unique.")

        sequences = [chunk.sequence for chunk in self.chunks]

        if len(sequences) != len(set(sequences)):
            raise ValueError("Chunk sequences must be unique.")

        return self


class SyncMeetingChunksResponse(BaseSchema):
    meeting_id: UUID

    stored_chunks: int = Field(ge=0)

    deleted_stale_chunks: int = Field(
        ge=0,
    )


class VectorSearchRequest(BaseSchema):
    workspace_id: UUID

    query_embedding: list[float] = Field(
        min_length=1,
    )

    meeting_ids: list[UUID] | None = None

    embedding_model: str | None = None

    limit: int = Field(
        default=10,
        ge=1,
        le=50,
    )

    min_score: float | None = Field(
        default=None,
        ge=-1,
        le=1,
    )


class VectorSearchResult(BaseSchema):
    chunk_id: str

    meeting_id: UUID

    sequence: int

    text: str

    start: float
    end: float

    token_count: int

    speakers: list[str] = Field(
        default_factory=list,
    )

    segment_ids: list[int] = Field(
        default_factory=list,
    )

    overlap_segment_ids: list[int] = Field(
        default_factory=list,
    )

    score: float = Field(
        ge=-1,
        le=1,
    )


class VectorSearchResponse(BaseSchema):
    results: list[VectorSearchResult] = Field(
        default_factory=list,
    )


class DeleteMeetingChunksResponse(BaseSchema):
    meeting_id: UUID

    deleted_chunks: int = Field(
        ge=0,
    )
