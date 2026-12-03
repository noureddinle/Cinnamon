from __future__ import annotations

from typing import Any
from pydantic import TypeAdapter
from datetime import UTC, datetime
from pathlib import Path

import pytest

from app.src.core.config import settings
from app.src.schemas.jobs import MeetingProcessingJob

ROOT = Path(__file__).resolve().parents[3]
MIGRATIONS = ROOT / "migrations"

def wire_contract(schema: Any, value: dict[str, Any]) -> dict[str, Any]:
    """Validate a wire payload against its Pydantic contract and return the canonical JSON."""
    adapter: TypeAdapter[Any] = TypeAdapter(schema)
    canonical = adapter.dump_python(adapter.validate_python(value), mode="json", by_alias=True)
    assert isinstance(canonical, dict)
    return canonical

@pytest.fixture(autouse=True)
def test_environment(monkeypatch):
    monkeypatch.setattr(settings, "environment", "test")


@pytest.fixture
def job(tmp_path) -> MeetingProcessingJob:
    audio = tmp_path / "meeting.wav"
    audio.write_bytes(b"test audio; inference is substituted in pipeline tests")
    canonical = wire_contract(
        "job",
        {
            "schemaVersion": 1,
            "type": "meeting.process",
            "jobId": "11111111-1111-4111-8111-111111111111",
            "workspaceId": "22222222-2222-4222-8222-222222222222",
            "meetingId": "33333333-3333-4333-8333-333333333333",
            "audioUri": audio.as_uri(),
            "title": "Planning",
            "participants": [{"name": "Ada", "email": None, "speakerId": "SPEAKER_00"}],
            "requestedAt": datetime.now(UTC).isoformat(),
        },
    )
    return MeetingProcessingJob.model_validate(canonical)
