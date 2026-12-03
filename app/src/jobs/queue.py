"""
PostgreSQL job queue backed by ai_job_executions.

- enqueue_job runs inside the caller's transaction: a job exists only if
  the data it refers to was committed.
- claim uses FOR UPDATE SKIP LOCKED, so two workers never take the same job.
- A running job belongs to one attempt until its lease expires. Expired
  leases (crashed or killed workers) are reclaimed by the next claim.
- Retryable failures go back to 'queued' with exponential backoff until
  max_attempts; then the job is 'failed' (dead letter).
"""

from __future__ import annotations

import asyncio
from collections.abc import AsyncIterator, Callable
from contextlib import asynccontextmanager
from dataclasses import dataclass
from typing import Any
from uuid import UUID

import asyncpg

from src.core.config import settings
from src.core.exceptions import ConfigurationError, IntegrationError
from app.src.jobs.parse import InvalidJobMessageError, parse_job_message
from src.schemas.jobs import MeetingProcessingJob

JOBS_CHANNEL = "ai_jobs"

_MAX_ERROR_MESSAGE_CHARS = 2_000


class JobLeaseLostError(IntegrationError):
    code = "job_lease_lost"


@dataclass(frozen=True, slots=True)
class ClaimedJob:
    job: MeetingProcessingJob
    attempt: int
    max_attempts: int

    @property
    def is_last_attempt(self) -> bool:
        return self.attempt >= self.max_attempts


async def enqueue_job(
    connection: asyncpg.Connection,
    job: MeetingProcessingJob,
    *,
    max_attempts: int | None = None,
) -> bool:
    """Queue a job in the caller's transaction. False if job_id already exists."""
    result = await connection.execute(
        """
        INSERT INTO ai_job_executions (
            job_id, job_type, workspace_id, meeting_id, status, payload, max_attempts
        ) VALUES ($1, $2, $3, $4, 'queued', $5::jsonb, $6)
        ON CONFLICT (job_id) DO NOTHING
        """,
        job.job_id,
        job.type,
        job.workspace_id,
        job.meeting_id,
        job.model_dump_json(),
        max_attempts or settings.jobs_max_attempts,
    )
    return bool(result == "INSERT 0 1")


def retry_delay_seconds(attempt: int) -> int:
    delay = settings.jobs_retry_base_seconds * 2 ** max(attempt - 1, 0)
    return int(min(delay, settings.jobs_retry_max_seconds))


class JobQueue:
    def __init__(self) -> None:
        self._pool: asyncpg.Pool | None = None
        self._lock = asyncio.Lock()

    async def connect(self) -> None:
        async with self._lock:
            if self._pool is not None:
                return
            try:
                self._pool = await asyncpg.create_pool(
                    dsn=_database_url(),
                    min_size=1,
                    max_size=settings.jobs_concurrency + 2,
                    command_timeout=30,
                )
            except Exception as exc:
                raise ConfigurationError("Failed to connect to the job queue database.") from exc

    async def close(self) -> None:
        async with self._lock:
            pool, self._pool = self._pool, None
        if pool is not None:
            await pool.close()

    @asynccontextmanager
    async def listen(self, on_notify: Callable[[], None]) -> AsyncIterator[None]:
        """Call on_notify whenever a job is queued. Polling covers lost notifications."""
        connection: asyncpg.Connection = await asyncpg.connect(_database_url())

        def callback(*_: Any) -> None:
            on_notify()

        try:
            await connection.add_listener(JOBS_CHANNEL, callback)
            yield
        finally:
            await connection.close()

    async def claim(self) -> ClaimedJob | None:
        """Take the next due job, or reclaim one whose lease expired."""
        while True:
            row = await self._require_pool().fetchrow(
                """
                WITH next AS (
                    SELECT job_id
                    FROM ai_job_executions
                    WHERE (status = 'queued' AND run_after <= NOW())
                       OR (status = 'running' AND lease_expires_at < NOW())
                    ORDER BY run_after, created_at
                    LIMIT 1
                    FOR UPDATE SKIP LOCKED
                )
                UPDATE ai_job_executions AS job
                SET status = 'running',
                    attempt_count = job.attempt_count + 1,
                    started_at = COALESCE(job.started_at, NOW()),
                    lease_expires_at = NOW() + make_interval(secs => $1)
                FROM next
                WHERE job.job_id = next.job_id
                RETURNING job.job_id, job.payload, job.attempt_count, job.max_attempts
                """,
                settings.jobs_lease_seconds,
            )
            if row is None:
                return None

            job_id: UUID = row["job_id"]
            attempt: int = row["attempt_count"]
            max_attempts: int = row["max_attempts"]

            # A worker that keeps crashing mid-job never reaches the retry
            # path, so the attempt limit is also enforced here.
            if attempt > max_attempts:
                await self.fail(
                    job_id,
                    attempt=attempt,
                    error_code="max_attempts_exceeded",
                    message="The job lease expired on its last attempt.",
                )
                continue

            try:
                job = parse_job_message(row["payload"])
            except InvalidJobMessageError as exc:
                await self.fail(
                    job_id,
                    attempt=attempt,
                    error_code="invalid_job_payload",
                    message=str(exc),
                )
                continue

            return ClaimedJob(job=job, attempt=attempt, max_attempts=max_attempts)

    async def renew_lease(self, job_id: UUID, *, attempt: int) -> bool:
        result = await self._require_pool().execute(
            """
            UPDATE ai_job_executions
            SET lease_expires_at = NOW() + make_interval(secs => $3)
            WHERE job_id = $1
              AND attempt_count = $2
              AND status = 'running'
              AND lease_expires_at > NOW()
            """,
            job_id,
            attempt,
            settings.jobs_lease_seconds,
        )
        return bool(result == "UPDATE 1")

    async def complete(self, job_id: UUID, *, attempt: int, result_uri: str) -> None:
        await self._finish(
            job_id,
            attempt=attempt,
            status="completed",
            result_uri=result_uri,
        )

    async def retry(
        self,
        job_id: UUID,
        *,
        attempt: int,
        error_code: str,
        message: str,
        delay_seconds: int,
    ) -> None:
        await self._finish(
            job_id,
            attempt=attempt,
            status="queued",
            error_code=error_code,
            message=message,
            delay_seconds=delay_seconds,
        )

    async def fail(self, job_id: UUID, *, attempt: int, error_code: str, message: str) -> None:
        await self._finish(
            job_id,
            attempt=attempt,
            status="failed",
            error_code=error_code,
            message=message,
        )

    async def release(self, job_id: UUID, *, attempt: int) -> None:
        """Give a job back without counting the attempt (worker shutting down)."""
        await self._require_pool().execute(
            """
            UPDATE ai_job_executions
            SET status = 'queued',
                attempt_count = attempt_count - 1,
                lease_expires_at = NULL,
                run_after = NOW()
            WHERE job_id = $1 AND attempt_count = $2 AND status = 'running'
            """,
            job_id,
            attempt,
        )

    async def _finish(
        self,
        job_id: UUID,
        *,
        attempt: int,
        status: str,
        result_uri: str | None = None,
        error_code: str | None = None,
        message: str | None = None,
        delay_seconds: int = 0,
    ) -> None:
        result = await self._require_pool().execute(
            """
            UPDATE ai_job_executions
            SET status = $3::varchar,
                result_uri = $4,
                last_error_code = $5,
                last_error_message = $6,
                lease_expires_at = NULL,
                run_after = NOW() + make_interval(secs => $7),
                completed_at = CASE WHEN $3::varchar = 'queued' THEN NULL ELSE NOW() END
            WHERE job_id = $1 AND attempt_count = $2 AND status = 'running'
            """,
            job_id,
            attempt,
            status,
            result_uri,
            error_code,
            message[:_MAX_ERROR_MESSAGE_CHARS] if message is not None else None,
            delay_seconds,
        )
        if result != "UPDATE 1":
            raise JobLeaseLostError("The job is no longer owned by this attempt.")

    def _require_pool(self) -> asyncpg.Pool:
        if self._pool is None:
            raise RuntimeError("Job queue is not connected.")
        return self._pool


def _database_url() -> str:
    configured = settings.jobs_database_url or settings.vector_database_url
    return configured.get_secret_value()


job_queue = JobQueue()