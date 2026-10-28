from __future__ import annotations

import asyncio
from functools import lru_cache
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from google.cloud import pubsub_v1

from src.core.config import settings
from src.core.exceptions import (
    ConfigurationError,
    IntegrationError,
)


@lru_cache(maxsize=1)
def get_pubsub_publisher() -> pubsub_v1.PublisherClient:
    from google.cloud import pubsub_v1

    if not settings.gcp_project_id:
        raise ConfigurationError("gcp_project_id is required.")

    return pubsub_v1.PublisherClient()


async def publish_message(
    *,
    topic_id: str,
    data: bytes,
    attributes: dict[str, str] | None = None,
) -> str:
    publisher = get_pubsub_publisher()

    project_id = settings.gcp_project_id

    if not project_id:
        raise ConfigurationError("gcp_project_id is required.")

    topic_path = publisher.topic_path(
        project_id,
        topic_id,
    )

    try:
        future = publisher.publish(
            topic_path,
            data=data,
            **(attributes or {}),
        )

        message_id = await asyncio.to_thread(
            lambda: future.result(timeout=(settings.jobs_publish_timeout_seconds))
        )

    except Exception as exc:
        raise IntegrationError("Failed to publish Pub/Sub message.") from exc

    return str(message_id)
