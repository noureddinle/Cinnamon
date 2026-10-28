from __future__ import annotations

import asyncio
import logging
from collections.abc import AsyncIterator
from concurrent.futures import Future
from contextlib import asynccontextmanager, suppress
from typing import TYPE_CHECKING
from uuid import UUID

from src.core.config import settings
from src.core.exceptions import ConfigurationError
from src.inferance.vllm.client import vllm_client
from src.jobs.job_execution import JobLeaseLostError, job_execution_store
from src.jobs.job_failure import is_retryable_job_failure, job_error_code
from src.jobs.job_result import store_job_result
from src.jobs.parse_job import InvalidJobMessageError, parse_job_message
from src.jobs.process_meeting_job import process_meeting_job
from src.jobs.publish_job_result import publish_job_result
from src.schemas.jobs import (
    JobClaimStatus,
    MeetingJobCompletedEvent,
    MeetingJobFailedEvent,
    MeetingProcessingJob,
)
from src.vector.connection import vector_database

if TYPE_CHECKING:
    from google.cloud.pubsub_v1.subscriber.message import Message

logger = logging.getLogger(__name__)


@asynccontextmanager
async def worker_lifespan() -> AsyncIterator[None]:
    try:
        await job_execution_store.connect()
        await vector_database.connect()
        yield
    finally:
        # Each cleanup runs even if another dependency failed to initialize/close.
        try:
            await vector_database.close()
        finally:
            try:
                await job_execution_store.close()
            finally:
                await vllm_client.close()


async def consume_jobs() -> None:
    from google.cloud import pubsub_v1

    if not settings.gcp_project_id:
        raise ConfigurationError("gcp_project_id is required.")
    if not settings.jobs_result_bucket:
        raise ConfigurationError("jobs_result_bucket is required for the Pub/Sub worker.")
    async with worker_lifespan():
        subscriber = pubsub_v1.SubscriberClient()
        path = subscriber.subscription_path(
            settings.gcp_project_id, settings.pubsub_jobs_subscription
        )
        loop = asyncio.get_running_loop()

        def callback(message: Message) -> None:
            future = asyncio.run_coroutine_threadsafe(_handle_message(message), loop)
            future.add_done_callback(_log_callback_failure)

        streaming = subscriber.subscribe(
            path,
            callback=callback,
            flow_control=pubsub_v1.types.FlowControl(
                max_messages=settings.jobs_max_concurrent_messages,
                max_bytes=settings.jobs_max_outstanding_bytes,
            ),
        )
        logger.info("Job worker listening.", extra={"subscription": path})
        try:
            await asyncio.to_thread(streaming.result)
        finally:
            streaming.cancel()
            subscriber.close()


async def _handle_message(message: Message) -> None:
    try:
        job = parse_job_message(message.data)
    except InvalidJobMessageError:
        logger.exception("Discarding invalid job message.")
        message.ack()
        return
    try:
        claim = await job_execution_store.claim(job=job, pubsub_message_id=message.message_id)
    except Exception:
        logger.exception("Unable to claim meeting job.")
        message.nack()
        return
    if claim.status in {JobClaimStatus.COMPLETED, JobClaimStatus.FAILED}:
        message.ack()
        return
    if claim.status == JobClaimStatus.BUSY:
        message.nack()
        return

    processing = asyncio.create_task(_process_claimed_job(job, attempt=claim.attempt))
    heartbeat = asyncio.create_task(_renew_lease(job.job_id, attempt=claim.attempt))
    try:
        done, _ = await asyncio.wait({processing, heartbeat}, return_when=asyncio.FIRST_COMPLETED)
        if heartbeat in done:
            await heartbeat
        await processing
        message.ack()
    except JobLeaseLostError:
        logger.warning("Meeting job lease was lost.", extra={"job_id": str(job.job_id)})
        message.nack()
    except asyncio.CancelledError:
        message.nack()
        raise
    except Exception as exc:
        try:
            await _handle_failure(message=message, job=job, attempt=claim.attempt, exc=exc)
        except Exception:
            logger.exception("Failed to record meeting job failure.")
            message.nack()
    finally:
        for task in (processing, heartbeat):
            task.cancel()
        for task in (processing, heartbeat):
            with suppress(asyncio.CancelledError, Exception):
                await task


async def _process_claimed_job(job: MeetingProcessingJob, *, attempt: int) -> None:
    artifact = await process_meeting_job(job)
    result_uri = await store_job_result(artifact, attempt=attempt)
    if not await job_execution_store.renew_lease(job.job_id, attempt=attempt):
        raise JobLeaseLostError("The job lease expired before result publication.")
    # Publish before committing completion; result consumers deduplicate by jobId.
    await publish_job_result(
        MeetingJobCompletedEvent(
            job_id=job.job_id,
            workspace_id=job.workspace_id,
            meeting_id=job.meeting_id,
            result_uri=result_uri,
            indexed_chunks=artifact.indexed_chunks,
        )
    )
    await job_execution_store.mark_completed(job.job_id, attempt=attempt, result_uri=result_uri)


async def _handle_failure(
    *,
    message: Message,
    job: MeetingProcessingJob,
    attempt: int,
    exc: Exception,
) -> None:
    error_code = job_error_code(exc)
    if is_retryable_job_failure(exc):
        await job_execution_store.mark_retryable(
            job_id=job.job_id,
            attempt=attempt,
            error_code=error_code,
            message=str(exc),
        )
        message.nack()
        return
    if not await job_execution_store.renew_lease(job.job_id, attempt=attempt):
        raise JobLeaseLostError("The job lease expired before failure publication.")
    try:
        await publish_job_result(
            MeetingJobFailedEvent(
                job_id=job.job_id,
                workspace_id=job.workspace_id,
                meeting_id=job.meeting_id,
                error_code=error_code,
                message="Meeting processing failed.",
            )
        )
    except Exception:
        await job_execution_store.mark_retryable(
            job_id=job.job_id,
            attempt=attempt,
            error_code="result_publish_failed",
            message="Failed to publish terminal job result.",
        )
        message.nack()
        return
    await job_execution_store.mark_failed(
        job_id=job.job_id,
        attempt=attempt,
        error_code=error_code,
        message=str(exc),
    )
    message.ack()


async def _renew_lease(job_id: UUID, *, attempt: int) -> None:
    while True:
        await asyncio.sleep(settings.jobs_lease_refresh_seconds)
        if not await job_execution_store.renew_lease(job_id, attempt=attempt):
            raise JobLeaseLostError("Unable to renew the meeting job lease.")


def _log_callback_failure(future: Future[None]) -> None:
    try:
        future.result()
    except Exception:
        logger.exception("Unhandled Pub/Sub job callback failure.")


if __name__ == "__main__":
    asyncio.run(consume_jobs())
