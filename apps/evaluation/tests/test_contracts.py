from __future__ import annotations

import json

import pytest
from conftest import typescript_contract
from pydantic import TypeAdapter, ValidationError

from src.jobs.parse_job import InvalidJobMessageError, parse_job_message
from src.schemas.jobs import MeetingJobCompletedEvent, MeetingJobFailedEvent
from src.schemas.meeting import (
    EnhancedNotes,
    EnhanceNotesRequest,
    MeetingAnalysisRequest,
    MeetingAnalysisResponse,
    MeetingDecision,
    MeetingSummary,
)
from src.schemas.rag import RAGAnswerResponse, RAGQuestionRequest, RAGSource
from src.schemas.speaker import SpeakerDetectionResponse, SpeakerTurn
from src.schemas.transcription import TranscriptionResponse, TranscriptionSegment
from src.schemas.websocket import ClientMessage, ReadyMessage


@pytest.fixture
def transcript():
    return TranscriptionResponse(
        language="en",
        language_probability=0.99,
        duration=2,
        text="Ship on Friday.",
        segments=[
            TranscriptionSegment(
                id=0,
                start=0,
                end=2,
                text="Ship on Friday.",
                speaker="SPEAKER_00",
            )
        ],
    )


@pytest.fixture
def analysis(job):
    return MeetingAnalysisResponse(
        meeting_id=job.meeting_id,
        title="Release planning",
        summary=MeetingSummary(
            overview="Ship on Friday.", key_points=["Friday"], source_segment_ids=[0]
        ),
        decisions=[MeetingDecision(decision="Ship on Friday.", source_segment_ids=[0])],
    )


def test_job_roundtrip_preserves_identity_and_nested_aliases(job):
    wire = typescript_contract("job", job.model_dump(mode="json"))
    parsed = parse_job_message(json.dumps(wire).encode())
    assert parsed.job_id == job.job_id
    assert parsed.participants[0].speaker_id == "SPEAKER_00"
    assert "job_id" not in wire


@pytest.mark.parametrize("field", ["jobId", "schemaVersion", "requestedAt"])
def test_missing_job_identity_or_version_is_rejected(job, field):
    payload = job.model_dump(mode="json")
    del payload[field]
    with pytest.raises(InvalidJobMessageError):
        parse_job_message(json.dumps(payload).encode())


def test_unknown_fields_remain_rejected(job):
    with pytest.raises(ValidationError):
        type(job).model_validate({**job.model_dump(mode="json"), "unexpected": True})


def test_analysis_and_enhancement_requests_roundtrip(job, transcript):
    request = {
        "meeting": {
            "meetingId": str(job.meeting_id),
            "title": None,
            "startedAt": None,
            "participants": [{"name": "Ada", "email": None, "speakerId": "SPEAKER_00"}],
        },
        "transcript": transcript.model_dump(mode="json")["segments"],
        "userNotes": "Keep this note.",
    }
    for name, model in [
        ("analysisRequest", MeetingAnalysisRequest),
        ("enhanceRequest", EnhanceNotesRequest),
    ]:
        parsed = model.model_validate(typescript_contract(name, request))
        assert parsed.meeting.meeting_id == job.meeting_id
        assert parsed.user_notes == "Keep this note."
        typescript_contract(name, parsed.model_dump(mode="json"))


def test_python_responses_match_typescript(job, transcript, analysis):
    cases = [
        ("transcript", transcript),
        ("analysisResponse", analysis),
        ("enhanceResponse", EnhancedNotes(markdown="# Notes", source_segment_ids=[0])),
        (
            "speakers",
            SpeakerDetectionResponse(
                speaker_count=1, turns=[SpeakerTurn(speaker="SPEAKER_00", start=0, end=2)]
            ),
        ),
        (
            "result",
            MeetingJobCompletedEvent(
                job_id=job.job_id,
                workspace_id=job.workspace_id,
                meeting_id=job.meeting_id,
                result_uri="gs://results/job.json.gz",
                indexed_chunks=1,
            ),
        ),
        (
            "result",
            MeetingJobFailedEvent(
                job_id=job.job_id,
                workspace_id=job.workspace_id,
                meeting_id=job.meeting_id,
                error_code="invalid_audio",
                message="No speech.",
            ),
        ),
    ]
    for name, model in cases:
        typescript_contract(name, model.model_dump(mode="json"))


def test_rag_request_response_roundtrip(job):
    parsed = RAGQuestionRequest.model_validate(
        typescript_contract(
            "ragRequest",
            {
                "workspaceId": str(job.workspace_id),
                "question": "When do we ship?",
                "topK": 3,
                "minScore": 0.1,
            },
        )
    )
    assert parsed.top_k == 3
    typescript_contract("ragRequest", parsed.model_dump(mode="json"))
    response = RAGAnswerResponse(
        answer="Friday.",
        sources=[
            RAGSource(
                source_id="S1",
                chunk_id="chunk1",
                meeting_id=job.meeting_id,
                sequence=0,
                text="Ship on Friday.",
                start=0,
                end=2,
                score=0.9,
                segment_ids=[0],
            )
        ],
    )
    typescript_contract("ragResponse", response.model_dump(mode="json"))


def test_websocket_messages_match_typescript():
    wire = typescript_contract(
        "wsClient", {"type": "start", "sampleRate": 16000, "flushSeconds": 0.5}
    )
    parsed = TypeAdapter(ClientMessage).validate_python(wire)
    assert parsed.sample_rate == 16000
    assert parsed.flush_seconds == 0.5
    typescript_contract(
        "wsServer",
        ReadyMessage(
            session_id="session1",
            connection_id="conn1",
            audio_format="pcm_s16le",
            sample_rate=16000,
            channels=1,
        ).model_dump(mode="json"),
    )
