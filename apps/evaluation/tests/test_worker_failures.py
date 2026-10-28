from __future__ import annotations

import asyncio
from types import SimpleNamespace
from unittest.mock import AsyncMock, Mock

import pytest

from src.core.exceptions import IntegrationError, InvalidAudioError
from src.jobs import consume
from src.schemas.jobs import JobClaimResult, JobClaimStatus


def message_for(job):
    return SimpleNamespace(
        data=job.model_dump_json().encode(), message_id="message1", ack=Mock(), nack=Mock()
    )


@pytest.fixture
def store(monkeypatch):
    value = AsyncMock()
    value.claim.return_value = JobClaimResult(status=JobClaimStatus.CLAIMED, attempt=1)
    value.renew_lease.return_value = True
    monkeypatch.setattr(consume, "job_execution_store", value)
    return value


@pytest.mark.asyncio
async def test_transient_processing_failure_is_nacked(job, store, monkeypatch):
    message = message_for(job)
    monkeypatch.setattr(
        consume, "process_meeting_job", AsyncMock(side_effect=IntegrationError("temporary"))
    )
    await consume._handle_message(message)
    store.mark_retryable.assert_awaited_once()
    assert store.mark_retryable.call_args.kwargs["attempt"] == 1
    message.nack.assert_called_once()
    message.ack.assert_not_called()


@pytest.mark.asyncio
async def test_terminal_failure_is_published_before_ack(job, store, monkeypatch):
    message = message_for(job)
    publish = AsyncMock()
    monkeypatch.setattr(consume, "publish_job_result", publish)
    monkeypatch.setattr(
        consume, "process_meeting_job", AsyncMock(side_effect=InvalidAudioError("no speech"))
    )
    await consume._handle_message(message)
    assert publish.call_args.args[0].error_code == "invalid_audio"
    store.mark_failed.assert_awaited_once()
    message.ack.assert_called_once()
    message.nack.assert_not_called()


@pytest.mark.asyncio
async def test_failure_event_publish_failure_is_retryable(job, store, monkeypatch):
    message = message_for(job)
    monkeypatch.setattr(
        consume, "publish_job_result", AsyncMock(side_effect=IntegrationError("pubsub unavailable"))
    )
    monkeypatch.setattr(
        consume, "process_meeting_job", AsyncMock(side_effect=InvalidAudioError("no speech"))
    )
    await consume._handle_message(message)
    store.mark_retryable.assert_awaited_once()
    store.mark_failed.assert_not_awaited()
    message.nack.assert_called_once()


@pytest.mark.asyncio
async def test_lease_loss_cancels_processing_without_finishing_job(job, store, monkeypatch):
    message = message_for(job)
    store.renew_lease.return_value = False
    monkeypatch.setattr(consume.settings, "jobs_lease_refresh_seconds", 0.001)
    stopped = asyncio.Event()

    async def processing(job):
        try:
            await asyncio.Event().wait()
        finally:
            stopped.set()

    monkeypatch.setattr(consume, "process_meeting_job", processing)
    await consume._handle_message(message)
    assert stopped.is_set()
    message.nack.assert_called_once()
    store.mark_completed.assert_not_awaited()
    store.mark_retryable.assert_not_awaited()


@pytest.mark.asyncio
async def test_claim_outage_is_nacked(job, store):
    message = message_for(job)
    store.claim.side_effect = IntegrationError("database unavailable")
    await consume._handle_message(message)
    message.nack.assert_called_once()
    message.ack.assert_not_called()
