from __future__ import annotations

from datetime import date, datetime
from uuid import UUID

from pydantic import Field

from app.src.schemas.common import BaseSchema
from app.src.schemas.transcription import TranscriptionSegment


class MeetingParticipant(BaseSchema):
    name: str = Field(
        min_length=1,
        max_length=255,
    )

    email: str | None = None

    speaker_id: str | None = None


class MeetingContext(BaseSchema):
    meeting_id: UUID

    title: str | None = None

    started_at: datetime | None = None

    participants: list[MeetingParticipant] = Field(
        default_factory=list,
    )


class MeetingAnalysisRequest(BaseSchema):
    meeting: MeetingContext

    transcript: list[TranscriptionSegment] = Field(
        min_length=1,
    )

    user_notes: str | None = None


class MeetingTitle(BaseSchema):
    title: str = Field(
        min_length=1,
        max_length=160,
    )


class MeetingSummary(BaseSchema):
    overview: str = Field(
        min_length=1,
    )

    key_points: list[str] = Field(
        default_factory=list,
    )

    source_segment_ids: list[int] = Field(
        default_factory=list,
    )


class MeetingDecision(BaseSchema):
    decision: str = Field(
        min_length=1,
    )

    rationale: str | None = None

    owner: str | None = None

    source_segment_ids: list[int] = Field(
        default_factory=list,
    )


class DecisionExtraction(BaseSchema):
    decisions: list[MeetingDecision] = Field(
        default_factory=list,
    )


class MeetingActionItem(BaseSchema):
    task: str = Field(
        min_length=1,
    )

    assignee: str | None = None

    due_date: date | None = None

    source_segment_ids: list[int] = Field(
        default_factory=list,
    )


class ActionItemExtraction(BaseSchema):
    action_items: list[MeetingActionItem] = Field(
        default_factory=list,
    )


class MeetingTopic(BaseSchema):
    name: str = Field(
        min_length=1,
        max_length=200,
    )

    summary: str | None = None

    source_segment_ids: list[int] = Field(
        default_factory=list,
    )


class TopicExtraction(BaseSchema):
    topics: list[MeetingTopic] = Field(
        default_factory=list,
    )


class EnhancedNotes(BaseSchema):
    markdown: str = Field(
        min_length=1,
    )

    source_segment_ids: list[int] = Field(
        default_factory=list,
    )


class EnhanceNotesRequest(BaseSchema):
    meeting: MeetingContext

    transcript: list[TranscriptionSegment] = Field(
        min_length=1,
    )

    user_notes: str = Field(
        min_length=1,
    )


class MeetingAnalysisResponse(BaseSchema):
    meeting_id: UUID

    title: str

    summary: MeetingSummary

    decisions: list[MeetingDecision] = Field(
        default_factory=list,
    )

    action_items: list[MeetingActionItem] = Field(
        default_factory=list,
    )

    topics: list[MeetingTopic] = Field(
        default_factory=list,
    )
