from __future__ import annotations

from src.core.config import settings
from src.jobs.pubsub_publisher import (
    publish_message,
)
from src.schemas.jobs import (
    JobResultEvent,
)


async def publish_job_result(
    event: JobResultEvent,
) -> str:
    return await publish_message(
        topic_id=(settings.pubsub_results_topic),
        data=event.model_dump_json().encode("utf-8"),
        attributes={
            "type": event.type,
            "job_id": str(event.job_id),
            "meeting_id": str(event.meeting_id),
            "schema_version": str(event.schema_version),
        },
    )
