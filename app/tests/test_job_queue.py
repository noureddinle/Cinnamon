from __future__ import annotations

import asyncio
import os
from datetime import UTC, datetime
from unittest.mock import AsyncMock
from urllib.parse import urlsplit, urlunsplit
from uuid import uuid4

import asyncpg
import pytest
import pytest_asyncio
from conftest import MIGRATIONS
from pydantic import SecretStr

from src.core.config import settings
from src.jobs import worker
from src.jobs.queue import JobLeaseLostError, JobQueue, enqueue_job

pytestmark = pytest.mark.integration


@pytest_asyncio.fixture
async def database(job, monkeypatch):
    url = os.environ.get("EVALUATION_TEST_DATABASE_URL")
    if not url:
        pytest.skip("Set EVALUATION_TEST_DATABASE_URL to enable disposable PostgreSQL tests")

    name = "evaluation_queue_" + uuid4().hex
    admin = await asyncpg.connect(url)
    await admin.execute(f'CREATE DATABASE "{name}"')
    dsn = urlunsplit(urlsplit(url)._replace(path="/" + name))
    connection = None

    try:
        connection = await asyncpg.connect(dsn)
        for migration in sorted(MIGRATIONS.glob("*.sql")):
            await connection.execute(migration.read_text())

        user_id = uuid4()
        await connection.execute(
            "INSERT INTO users(id,email,display_name) VALUES($1,'test@example.com','Test')", user_id
        )
        await connection.execute(
            "INSERT INTO workspaces(id,owner_user_id,name,slug) VALUES($1,$2,'Test','test')",
            job.workspace_id,
            user_id,
        )
        await connection.execute(
            "INSERT INTO meetings(id,workspace_id,title) VALUES($1,$2,'Planning')",
            job.meeting_id,
            job.workspace_id,
        )
        monkeypatch.setattr(settings, "jobs_database_url", SecretStr(dsn))
        yield connection

    finally:
        if connection is not None:
            await connection.close()
        await admin.execute(f'DROP DATABASE "{name}" WITH (FORCE)')
        await admin.close()


@pytest_asyncio.fixture
async def queue(database):
    value = JobQueue()
    await value.connect()
    yield value
    await value.close()


async def status(database, job):
    return await database.fetchval(
        "SELECT status FROM ai_job_executions WHERE job_id=$1", job.job_id
    )


async def make_due(database, job):
    await database.execute(
        "UPDATE ai_job_executions SET run_after=NOW()-INTERVAL '1 second' WHERE job_id=$1",
        job.job_id,
    )


async def expire_lease(database, job):
    await database.execute(
        "UPDATE ai_job_executions SET lease_expires_at=NOW()-INTERVAL '1 second' WHERE job_id=$1",
        job.job_id,
    )


@pytest.mark.asyncio
async def test_enqueue_follows_the_callers_transaction(database, job):
    transaction = database.transaction()
    await transaction.start()
    assert await enqueue_job(database, job)
    await transaction.rollback()
    assert await status(database, job) is None

    async with database.transaction():
        assert await enqueue_job(database, job)
    assert await status(database, job) == "queued"

    assert not await enqueue_job(database, job)


@pytest.mark.asyncio
async def test_queued_job_notifies_listeners(database, queue, job):
    woken = asyncio.Event()
    async with queue.listen(woken.set):
        await enqueue_job(database, job)
        await asyncio.wait_for(woken.wait(), timeout=5)


@pytest.mark.asyncio
async def test_two_workers_never_claim_the_same_job(database, queue, job):
    await enqueue_job(database, job)
    other = JobQueue()
    await other.connect()
    try:
        first, second = await asyncio.gather(queue.claim(), other.claim())
    finally:
        await other.close()

    claimed = [item for item in (first, second) if item is not None]
    assert len(claimed) == 1
    assert claimed[0].job == job
    assert claimed[0].attempt == 1


@pytest.mark.asyncio
async def test_retry_waits_for_backoff_then_counts_attempts(database, queue, job):
    await enqueue_job(database, job)
    first = await queue.claim()

    await queue.retry(
        job.job_id, attempt=first.attempt, error_code="temporary", message="x", delay_seconds=60
    )
    assert await status(database, job) == "queued"
    assert await queue.claim() is None

    await make_due(database, job)
    second = await queue.claim()
    assert second.attempt == 2


@pytest.mark.asyncio
async def test_expired_lease_is_reclaimed_and_old_attempt_cannot_finish(database, queue, job):
    await enqueue_job(database, job)
    first = await queue.claim()
    assert await queue.claim() is None

    await expire_lease(database, job)
    second = await queue.claim()
    assert second.attempt == first.attempt + 1

    assert not await queue.renew_lease(job.job_id, attempt=first.attempt)
    with pytest.raises(JobLeaseLostError):
        await queue.complete(job.job_id, attempt=first.attempt, result_uri="gs://old")

    await queue.complete(job.job_id, attempt=second.attempt, result_uri="gs://new")
    row = await database.fetchrow(
        "SELECT status, result_uri, completed_at FROM ai_job_executions WHERE job_id=$1",
        job.job_id,
    )
    assert row["status"] == "completed"
    assert row["result_uri"] == "gs://new"
    assert row["completed_at"] <= datetime.now(UTC)


@pytest.mark.asyncio
async def test_crash_on_last_attempt_fails_the_job(database, queue, job):
    await enqueue_job(database, job, max_attempts=1)
    await queue.claim()

    await expire_lease(database, job)
    assert await queue.claim() is None

    row = await database.fetchrow(
        "SELECT status, last_error_code FROM ai_job_executions WHERE job_id=$1", job.job_id
    )
    assert dict(row) == {"status": "failed", "last_error_code": "max_attempts_exceeded"}


@pytest.mark.asyncio
async def test_release_returns_the_job_without_counting_the_attempt(database, queue, job):
    await enqueue_job(database, job)
    first = await queue.claim()

    await queue.release(job.job_id, attempt=first.attempt)
    assert await status(database, job) == "queued"

    again = await queue.claim()
    assert again.attempt == first.attempt


@pytest.mark.asyncio
async def test_finished_job_notifies_results_channel(database, queue, job):
    received: asyncio.Queue[str] = asyncio.Queue()
    listener = await asyncpg.connect(settings.jobs_database_url.get_secret_value())
    await listener.add_listener("ai_job_results", lambda *args: received.put_nowait(args[3]))
    try:
        await enqueue_job(database, job)
        claimed = await queue.claim()
        await queue.fail(
            job.job_id, attempt=claimed.attempt, error_code="invalid_audio", message="x"
        )
        payload = await asyncio.wait_for(received.get(), timeout=5)
    finally:
        await listener.close()

    assert str(job.job_id) in payload
    assert '"status" : "failed"' in payload or '"status": "failed"' in payload


@pytest.mark.asyncio
async def test_worker_wakes_on_notify_and_stops_cleanly(database, job, monkeypatch, tmp_path):
    monkeypatch.setattr(settings, "jobs_poll_seconds", 60)
    monkeypatch.setattr(settings, "jobs_result_directory", tmp_path)
    monkeypatch.setattr(worker, "vector_database", AsyncMock())
    monkeypatch.setattr(worker, "vllm_client", AsyncMock())
    monkeypatch.setattr(worker, "process_meeting_job", AsyncMock(return_value="artifact"))
    monkeypatch.setattr(worker, "store_job_result", AsyncMock(return_value="gs://bucket/result"))

    stop = asyncio.Event()
    running = asyncio.create_task(worker.run_worker(stop))
    await asyncio.sleep(0.5)

    # Polling is 60s, so finishing quickly proves NOTIFY woke the worker.
    await enqueue_job(database, job)
    for _ in range(50):
        if await status(database, job) == "completed":
            break
        await asyncio.sleep(0.1)

    stop.set()
    await asyncio.wait_for(running, timeout=5)
    assert await status(database, job) == "completed"