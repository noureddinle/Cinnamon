from __future__ import annotations

import asyncio
from unittest.mock import AsyncMock

import pytest

from src.core.exceptions import IntegrationError, InvalidAudioError
from src.jobs import worker
from src.jobs.queue import ClaimedJob


@pytest.fixture
def queue(monkeypatch):
    value = AsyncMock()
    value.renew_lease.return_value = True
    monkeypatch.setattr(worker, "job_queue", value)
    return value


def claimed(job, *, attempt=1, max_attempts=5):
    return ClaimedJob(job=job, attempt=attempt, max_attempts=max_attempts)


@pytest.mark.asyncio
async def test_success_stores_result_and_completes(job, queue, monkeypatch):
    monkeypatch.setattr(worker, "process_meeting_job", AsyncMock(return_value="artifact"))
    monkeypatch.setattr(worker, "store_job_result", AsyncMock(return_value="gs://bucket/result"))

    await worker._run_job(claimed(job))

    queue.complete.assert_awaited_once_with(
        job.job_id, attempt=1, result_uri="gs://bucket/result"
    )
    queue.retry.assert_not_awaited()
    queue.fail.assert_not_awaited()


@pytest.mark.asyncio
async def test_transient_failure_is_retried_with_backoff(job, queue, monkeypatch):
    monkeypatch.setattr(
        worker, "process_meeting_job", AsyncMock(side_effect=IntegrationError("temporary"))
    )

    await worker._run_job(claimed(job, attempt=2))

    queue.retry.assert_awaited_once()
    kwargs = queue.retry.call_args.kwargs
    assert kwargs["attempt"] == 2
    assert kwargs["delay_seconds"] == worker.retry_delay_seconds(2)
    queue.fail.assert_not_awaited()


@pytest.mark.asyncio
async def test_transient_failure_on_last_attempt_fails(job, queue, monkeypatch):
    monkeypatch.setattr(
        worker, "process_meeting_job", AsyncMock(side_effect=IntegrationError("temporary"))
    )

    await worker._run_job(claimed(job, attempt=5, max_attempts=5))

    queue.fail.assert_awaited_once()
    queue.retry.assert_not_awaited()


@pytest.mark.asyncio
async def test_permanent_failure_is_not_retried(job, queue, monkeypatch):
    monkeypatch.setattr(
        worker, "process_meeting_job", AsyncMock(side_effect=InvalidAudioError("no speech"))
    )

    await worker._run_job(claimed(job))

    queue.fail.assert_awaited_once()
    assert queue.fail.call_args.kwargs["error_code"] == "invalid_audio"
    queue.retry.assert_not_awaited()


@pytest.mark.asyncio
async def test_lease_loss_stops_processing_without_finishing(job, queue, monkeypatch):
    queue.renew_lease.return_value = False
    monkeypatch.setattr(worker.settings, "jobs_lease_refresh_seconds", 0.001)
    stopped = asyncio.Event()

    async def processing(job):
        try:
            await asyncio.Event().wait()
        finally:
            stopped.set()

    monkeypatch.setattr(worker, "process_meeting_job", processing)

    await worker._run_job(claimed(job))

    assert stopped.is_set()
    queue.complete.assert_not_awaited()
    queue.retry.assert_not_awaited()
    queue.fail.assert_not_awaited()


@pytest.mark.asyncio
async def test_cancelled_job_is_released(job, queue, monkeypatch):
    started = asyncio.Event()

    async def processing(job):
        started.set()
        await asyncio.Event().wait()

    monkeypatch.setattr(worker, "process_meeting_job", processing)

    task = asyncio.create_task(worker._run_job(claimed(job, attempt=3)))
    await started.wait()
    task.cancel()
    with pytest.raises(asyncio.CancelledError):
        await task

    queue.release.assert_awaited_once_with(job.job_id, attempt=3)
