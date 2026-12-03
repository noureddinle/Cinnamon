from __future__ import annotations

from datetime import UTC, datetime
from enum import StrEnum
from typing import Annotated, Literal
from uuid import UUID

from pydantic import Field

from app.src.schemas.common import BaseSchema
from app.src.schemas.meeting import (
    MeetingAnalysisResponse,
    MeetingParticipant,
)
from app.src.schemas.transcription import (
    TranscriptionResponse,
)


def utc_now() -> datetime:
    return datetime.now(UTC)


class JobExecutionStatus(StrEnum):
    RUNNING = "running"
    RETRYABLE = "retryable"
    COMPLETED = "completed"
    FAILED = "failed"


class JobClaimStatus(StrEnum):
    CLAIMED = "claimed"
    BUSY = "busy"
    COMPLETED = "completed"
    FAILED = "failed"


class MeetingProcessingJob(BaseSchema):
    schema_version: Literal[1]

    type: Literal["meeting.process"] = "meeting.process"

    job_id: UUID

    workspace_id: UUID

    meeting_id: UUID

    audio_uri: str = Field(
        min_length=5,
        max_length=2_048,
    )

    title: str | None = Field(
        default=None,
        max_length=500,
    )

    started_at: datetime | None = None

    participants: list[MeetingParticipant] = Field(
        default_factory=list,
    )

    user_notes: str | None = None

    language: str | None = None

    num_speakers: int | None = Field(
        default=None,
        ge=1,
        le=20,
    )

    min_speakers: int | None = Field(
        default=None,
        ge=1,
        le=20,
    )

    max_speakers: int | None = Field(
        default=None,
        ge=1,
        le=20,
    )

    requested_at: datetime


JobMessage = Annotated[
    MeetingProcessingJob,
    Field(discriminator="type"),
]


class JobClaimResult(BaseSchema):
    status: JobClaimStatus

    attempt: int = Field(
        ge=0,
    )


class MeetingProcessingArtifact(BaseSchema):
    job_id: UUID

    workspace_id: UUID

    meeting_id: UUID

    transcript: TranscriptionResponse

    analysis: MeetingAnalysisResponse

    speaker_count: int = Field(
        ge=0,
    )

    indexed_chunks: int = Field(
        ge=0,
    )

    completed_at: datetime = Field(default_factory=utc_now)


class MeetingJobCompletedEvent(BaseSchema):
    schema_version: Literal[1] = 1

    type: Literal["meeting.processed"] = "meeting.processed"

    job_id: UUID

    workspace_id: UUID

    meeting_id: UUID

    result_uri: str

    indexed_chunks: int = Field(
        ge=0,
    )

    completed_at: datetime = Field(default_factory=utc_now)


class MeetingJobFailedEvent(BaseSchema):
    schema_version: Literal[1] = 1

    type: Literal["meeting.failed"] = "meeting.failed"

    job_id: UUID

    workspace_id: UUID

    meeting_id: UUID

    error_code: str

    message: str

    failed_at: datetime = Field(default_factory=utc_now)


JobResultEvent = Annotated[
    MeetingJobCompletedEvent | MeetingJobFailedEvent,
    Field(discriminator="type"),
]
