from __future__ import annotations

import json
import shutil
import subprocess
from datetime import UTC, datetime
from pathlib import Path

import pytest

from src.core.config import settings
from src.schemas.jobs import MeetingProcessingJob

ROOT = Path(__file__).resolve().parents[3]
NODE = shutil.which("node")


def typescript_contract(schema: str, value: dict) -> dict:
    assert NODE is not None, "Node is required for TypeScript/Python contract checks"
    result = subprocess.run(  # noqa: S603 - fixed executable/script; input travels on stdin
        [NODE, str(ROOT / "scripts/ai-contracts.mjs")],
        input=json.dumps({"schema": schema, "value": value}),
        text=True,
        capture_output=True,
        cwd=ROOT,
        timeout=15,
        check=False,
    )
    assert result.returncode == 0, result.stderr or result.stdout
    return json.loads(result.stdout)["data"]


@pytest.fixture(autouse=True)
def test_environment(monkeypatch):
    monkeypatch.setattr(settings, "environment", "test")


@pytest.fixture
def job(tmp_path) -> MeetingProcessingJob:
    audio = tmp_path / "meeting.wav"
    audio.write_bytes(b"test audio; inference is substituted in pipeline tests")
    canonical = typescript_contract(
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
