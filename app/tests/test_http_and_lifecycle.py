from __future__ import annotations

from unittest.mock import AsyncMock

import httpx
import pytest

from app.src.api import health, lifespan, speaker
from app.src.api import transcribe
from app.src.jobs import consume
from app.src.main import app
from app.src.schemas.health import DependencyHealth, ServiceStatus
from app.src.schemas.speaker import SpeakerDetectionResponse
from app.src.schemas.transcription import TranscriptionResponse


@pytest.mark.asyncio
async def test_multipart_options_and_responses_use_camel_case(monkeypatch):
    transcription = AsyncMock(
        return_value=TranscriptionResponse(
            language="en",
            language_probability=0.9,
            duration=1,
            text="hello",
            segments=[],
        )
    )
    detection = AsyncMock(return_value=SpeakerDetectionResponse(speaker_count=1))
    monkeypatch.setattr(transcribe, "transcribe_file", transcription)
    monkeypatch.setattr(speaker, "detect_speaker_turns", detection)
    async with httpx.AsyncClient(
        transport=httpx.ASGITransport(app=app), base_url="http://test"
    ) as client:
        result = await client.post(
            "/v1/stt/transcribe",
            files={"audio": ("meeting.wav", b"audio", "audio/wav")},
            data={"wordTimestamps": "false", "vadEnabled": "false"},
        )
        assert result.status_code == 200, result.text
        assert result.json()["languageProbability"] == 0.9
        options = transcription.call_args.args[1]
        assert options.word_timestamps is False
        assert options.vad_enabled is False
        result = await client.post(
            "/v1/speakers/detect",
            files={"audio": ("meeting.wav", b"audio", "audio/wav")},
            data={"numSpeakers": "2"},
        )
        assert result.status_code == 200, result.text
        assert result.json()["speakerCount"] == 1
        assert detection.call_args.args[1].num_speakers == 2


@pytest.mark.asyncio
async def test_unhealthy_readiness_is_503_and_liveness_stays_available(monkeypatch):
    unhealthy = AsyncMock(
        return_value=DependencyHealth(name="test", status=ServiceStatus.UNHEALTHY)
    )
    monkeypatch.setattr(health, "check_vllm_health", unhealthy)
    monkeypatch.setattr(health, "check_vector_health", unhealthy)
    async with httpx.AsyncClient(
        transport=httpx.ASGITransport(app=app), base_url="http://test"
    ) as client:
        assert (await client.get("/health/live")).status_code == 200
        result = await client.get("/health/ready")
        assert result.status_code == 503
        assert result.json()["status"] == "unhealthy"


@pytest.mark.asyncio
async def test_worker_initializes_and_closes_both_pools(monkeypatch):
    jobs = AsyncMock()
    vectors = AsyncMock()
    llm = AsyncMock()
    monkeypatch.setattr(consume, "job_execution_store", jobs)
    monkeypatch.setattr(consume, "vector_database", vectors)
    monkeypatch.setattr(consume, "vllm_client", llm)
    async with consume.worker_lifespan():
        jobs.connect.assert_awaited_once()
        vectors.connect.assert_awaited_once()
    jobs.close.assert_awaited_once()
    vectors.close.assert_awaited_once()
    llm.close.assert_awaited_once()


@pytest.mark.asyncio
async def test_failed_worker_startup_still_closes_dependencies(monkeypatch):
    jobs, vectors, llm = AsyncMock(), AsyncMock(), AsyncMock()
    vectors.connect.side_effect = RuntimeError("database unavailable")
    monkeypatch.setattr(consume, "job_execution_store", jobs)
    monkeypatch.setattr(consume, "vector_database", vectors)
    monkeypatch.setattr(consume, "vllm_client", llm)
    with pytest.raises(RuntimeError, match="database unavailable"):
        async with consume.worker_lifespan():
            pytest.fail("Failed startup must not serve work")
    jobs.close.assert_awaited_once()
    vectors.close.assert_awaited_once()
    llm.close.assert_awaited_once()


@pytest.mark.asyncio
async def test_failed_api_startup_closes_dependencies(monkeypatch):
    vectors, llm = AsyncMock(), AsyncMock()
    vectors.connect.side_effect = RuntimeError("database unavailable")
    monkeypatch.setattr(lifespan, "vector_database", vectors)
    monkeypatch.setattr(lifespan, "vllm_client", llm)
    with pytest.raises(RuntimeError):
        async with lifespan.manage_lifespan(app):
            pytest.fail("Failed startup must not serve requests")
    vectors.close.assert_awaited_once()
    llm.close.assert_awaited_once()
