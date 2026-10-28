from __future__ import annotations

from src.core.config import settings
from src.jobs.pubsub_publisher import (
    publish_message,
)
from src.schemas.jobs import (
    MeetingProcessingJob,
)


async def publish_meeting_job(
    job: MeetingProcessingJob,
) -> str:
    return await publish_message(
        topic_id=(settings.pubsub_jobs_topic),
        data=job.model_dump_json().encode("utf-8"),
        attributes={
            "type": job.type,
            "job_id": str(job.job_id),
            "meeting_id": str(job.meeting_id),
            "schema_version": str(job.schema_version),
        },
    )
