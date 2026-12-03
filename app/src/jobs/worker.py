"""
Meeting job worker.

    python -m src.jobs.worker

Claims jobs from the PostgreSQL queue, processes them on the GPU, stores the
result in GCS and marks the job completed. Wakes on NOTIFY ai_jobs and polls
every jobs_poll_seconds in case a notification is missed.
"""

from __future__ import annotations

import asyncio
import contextlib
import logging
import signal
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from uuid import UUID

from src.core.config import settings
from src.core.exceptions import ConfigurationError
from src.inference.vllm.client import vllm_client
from app.src.jobs.failure import is_retryable_job_failure, job_error_code
from app.src.jobs.result import store_job_result
from app.src.jobs.process import process_meeting_job
from src.jobs.queue import ClaimedJob, JobLeaseLostError, job_queue, retry_delay_seconds
from src.vector.connection import vector_database

logger = logging.getLogger(__name__)


@asynccontextmanager
async def worker_lifespan() -> AsyncIterator[None]:
    try:
        await job_queue.connect()
        await vector_database.connect()
        yield
    finally:
        # Each cleanup runs even if another one fails.
        try:
            await vector_database.close()
        finally:
            try:
                await job_queue.close()
            finally:
                await vllm_client.close()


async def run_worker(stop: asyncio.Event) -> None:
    if not settings.jobs_result_bucket and settings.jobs_result_directory is None:
        raise ConfigurationError("jobs_result_bucket is required for the worker.")

    wakeup = asyncio.Event()
    running: set[asyncio.Task[None]] = set()

    async with worker_lifespan(), job_queue.listen(wakeup.set):
        logger.info("Job worker started.", extra={"concurrency": settings.jobs_concurrency})

        while not stop.is_set():
            if len(running) >= settings.jobs_concurrency:
                await _wait_for_any(stop, jobs=running)
                continue

            # Cleared before claiming, so a job queued during the claim still wakes us.
            wakeup.clear()

            try:
                claimed = await job_queue.claim()
            except Exception:
                logger.exception("Failed to claim a job.")
                claimed = None

            if claimed is None:
                await _wait_for_any(stop, wakeup=wakeup, max_seconds=settings.jobs_poll_seconds)
                continue

            task = asyncio.create_task(_run_job(claimed))
            running.add(task)
            task.add_done_callback(running.discard)

        await _drain(running)

    logger.info("Job worker stopped.")


async def _run_job(claimed: ClaimedJob) -> None:
    job_id = claimed.job.job_id
    log = {"job_id": str(job_id), "attempt": claimed.attempt}

    processing = asyncio.create_task(_process(claimed))
    heartbeat = asyncio.create_task(_keep_lease(job_id, attempt=claimed.attempt))

    try:
        done, _ = await asyncio.wait({processing, heartbeat}, return_when=asyncio.FIRST_COMPLETED)
        if heartbeat in done:
            await heartbeat  # raises JobLeaseLostError

        result_uri = await processing
        await job_queue.complete(job_id, attempt=claimed.attempt, result_uri=result_uri)
        logger.info("Job completed.", extra=log)

    except JobLeaseLostError:
        # Another worker reclaimed the job; it owns the outcome now.
        logger.warning("Job lease lost.", extra=log)

    except asyncio.CancelledError:
        with contextlib.suppress(Exception):
            await asyncio.shield(job_queue.release(job_id, attempt=claimed.attempt))
        raise

    except Exception as exc:
        await _record_failure(claimed, exc)

    finally:
        for task in (processing, heartbeat):
            task.cancel()
        for task in (processing, heartbeat):
            with contextlib.suppress(asyncio.CancelledError, Exception):
                await task


async def _process(claimed: ClaimedJob) -> str:
    artifact = await process_meeting_job(claimed.job)
    return await store_job_result(artifact, attempt=claimed.attempt)


async def _record_failure(claimed: ClaimedJob, exc: Exception) -> None:
    job_id = claimed.job.job_id
    error_code = job_error_code(exc)
    log = {"job_id": str(job_id), "attempt": claimed.attempt, "error_code": error_code}

    try:
        if is_retryable_job_failure(exc) and not claimed.is_last_attempt:
            await job_queue.retry(
                job_id,
                attempt=claimed.attempt,
                error_code=error_code,
                message=str(exc),
                delay_seconds=retry_delay_seconds(claimed.attempt),
            )
            logger.warning("Job failed; retry scheduled.", extra=log, exc_info=exc)
        else:
            await job_queue.fail(
                job_id,
                attempt=claimed.attempt,
                error_code=error_code,
                message=str(exc),
            )
            logger.error("Job failed permanently.", extra=log, exc_info=exc)

    except Exception:
        # The lease will expire and the job will be reclaimed.
        logger.exception("Failed to record job failure.", extra=log)


async def _keep_lease(job_id: UUID, *, attempt: int) -> None:
    while True:
        await asyncio.sleep(settings.jobs_lease_refresh_seconds)
        if not await job_queue.renew_lease(job_id, attempt=attempt):
            raise JobLeaseLostError("Unable to renew the job lease.")


async def _wait_for_any(
    stop: asyncio.Event,
    *,
    wakeup: asyncio.Event | None = None,
    jobs: set[asyncio.Task[None]] | None = None,
    max_seconds: float | None = None,
) -> None:
    """Return when stopping, woken up, a running job finishes, or max_seconds pass."""
    waiters = {asyncio.create_task(stop.wait())}
    if wakeup is not None:
        waiters.add(asyncio.create_task(wakeup.wait()))

    try:
        await asyncio.wait(
            waiters | (jobs or set()),
            timeout=max_seconds,
            return_when=asyncio.FIRST_COMPLETED,
        )
    finally:
        for waiter in waiters:
            waiter.cancel()


async def _drain(running: set[asyncio.Task[None]]) -> None:
    """Let running jobs finish; release the rest back to the queue."""
    if not running:
        return

    logger.info("Waiting for running jobs.", extra={"count": len(running)})
    _, pending = await asyncio.wait(running, timeout=settings.jobs_shutdown_seconds)

    for task in pending:
        task.cancel()
    await asyncio.gather(*pending, return_exceptions=True)


async def main() -> None:
    logging.basicConfig(level=settings.log_level)

    stop = asyncio.Event()
    loop = asyncio.get_running_loop()
    for sig in (signal.SIGTERM, signal.SIGINT):
        loop.add_signal_handler(sig, stop.set)

    await run_worker(stop)


if __name__ == "__main__":
    asyncio.run(main())