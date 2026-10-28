from __future__ import annotations

import asyncio
from uuid import UUID

import asyncpg

from src.core.config import settings
from src.core.exceptions import ConfigurationError, IntegrationError
from src.schemas.jobs import JobClaimResult, JobClaimStatus, MeetingProcessingJob


class JobLeaseLostError(IntegrationError):
    code = "job_lease_lost"


class JobExecutionStore:
    def __init__(self) -> None:
        self._pool: asyncpg.Pool | None = None
        self._lock = asyncio.Lock()

    async def connect(self) -> None:
        async with self._lock:
            if self._pool is not None:
                return
            configured = settings.jobs_database_url or settings.vector_database_url
            try:
                self._pool = await asyncpg.create_pool(
                    dsn=configured.get_secret_value(),
                    min_size=1,
                    max_size=5,
                    command_timeout=30,
                )
            except Exception as exc:
                raise ConfigurationError("Failed to connect to job execution database.") from exc

    async def close(self) -> None:
        async with self._lock:
            pool, self._pool = self._pool, None
        if pool is not None:
            await pool.close()

    async def claim(self, *, job: MeetingProcessingJob, pubsub_message_id: str) -> JobClaimResult:
        async with self._require_pool().acquire() as conn:
            row = await conn.fetchrow(
                """
                INSERT INTO ai_job_executions (
                    job_id, job_type, workspace_id, meeting_id, status,
                    attempt_count, pubsub_message_id, started_at, lease_expires_at
                ) VALUES ($1, $2, $3, $4, 'running', 1, $5,
                          NOW(), NOW() + make_interval(secs => $6))
                ON CONFLICT (job_id) DO UPDATE SET
                    status = 'running',
                    attempt_count = ai_job_executions.attempt_count + 1,
                    pubsub_message_id = EXCLUDED.pubsub_message_id,
                    lease_expires_at = NOW() + make_interval(secs => $6)
                WHERE ai_job_executions.workspace_id = EXCLUDED.workspace_id
                  AND ai_job_executions.meeting_id = EXCLUDED.meeting_id
                  AND ai_job_executions.job_type = EXCLUDED.job_type
                  AND (ai_job_executions.status = 'retryable'
                       OR (ai_job_executions.status = 'running'
                           AND ai_job_executions.lease_expires_at < NOW()))
                RETURNING attempt_count
                """,
                job.job_id,
                job.type,
                job.workspace_id,
                job.meeting_id,
                pubsub_message_id,
                settings.jobs_lease_seconds,
            )
            if row is not None:
                return JobClaimResult(status=JobClaimStatus.CLAIMED, attempt=row["attempt_count"])
            existing = await conn.fetchrow(
                "SELECT status, attempt_count FROM ai_job_executions WHERE job_id = $1",
                job.job_id,
            )
        if existing is None:
            return JobClaimResult(status=JobClaimStatus.BUSY, attempt=0)
        status = {"completed": JobClaimStatus.COMPLETED, "failed": JobClaimStatus.FAILED}.get(
            existing["status"],
            JobClaimStatus.BUSY,
        )
        return JobClaimResult(status=status, attempt=existing["attempt_count"])

    async def renew_lease(self, job_id: UUID, *, attempt: int) -> bool:
        async with self._require_pool().acquire() as conn:
            result = await conn.execute(
                """
                UPDATE ai_job_executions
                SET lease_expires_at = NOW() + make_interval(secs => $3)
                WHERE job_id = $1 AND attempt_count = $2 AND status = 'running'
                  AND lease_expires_at > NOW()
                """,
                job_id,
                attempt,
                settings.jobs_lease_seconds,
            )
        return result == "UPDATE 1"

    async def mark_completed(self, job_id: UUID, *, attempt: int, result_uri: str) -> None:
        await self._finish(
            job_id=job_id,
            attempt=attempt,
            status="completed",
            result_uri=result_uri,
        )

    async def mark_retryable(
        self,
        *,
        job_id: UUID,
        attempt: int,
        error_code: str,
        message: str,
    ) -> None:
        await self._finish(
            job_id=job_id,
            attempt=attempt,
            status="retryable",
            error_code=error_code,
            message=message,
        )

    async def mark_failed(
        self,
        *,
        job_id: UUID,
        attempt: int,
        error_code: str,
        message: str,
    ) -> None:
        await self._finish(
            job_id=job_id,
            attempt=attempt,
            status="failed",
            error_code=error_code,
            message=message,
        )

    async def _finish(
        self,
        *,
        job_id: UUID,
        attempt: int,
        status: str,
        result_uri: str | None = None,
        error_code: str | None = None,
        message: str | None = None,
    ) -> None:
        async with self._require_pool().acquire() as conn:
            result = await conn.execute(
                """
                UPDATE ai_job_executions
                SET status = $3::varchar, result_uri = $4,
                    last_error_code = $5, last_error_message = $6,
                    lease_expires_at = NULL,
                    completed_at = CASE WHEN $3::varchar = 'retryable' THEN NULL ELSE NOW() END
                WHERE job_id = $1 AND attempt_count = $2 AND status = 'running'
                  AND lease_expires_at > NOW()
                """,
                job_id,
                attempt,
                status,
                result_uri,
                error_code,
                message[:2000] if message is not None else None,
            )
        if result != "UPDATE 1":
            raise JobLeaseLostError("The job claim is no longer owned by this attempt.")

    def _require_pool(self) -> asyncpg.Pool:
        if self._pool is None:
            raise RuntimeError("Job execution store is not connected.")
        return self._pool


job_execution_store = JobExecutionStore()
