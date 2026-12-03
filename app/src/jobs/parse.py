from __future__ import annotations

from pydantic import (
    TypeAdapter,
    ValidationError,
)

from app.src.schemas.jobs import (
    JobMessage,
    MeetingProcessingJob,
)

_job_adapter = TypeAdapter(JobMessage)


class InvalidJobMessageError(ValueError):
    pass


def parse_job_message(
    payload: str | bytes,
) -> MeetingProcessingJob:
    try:
        job = _job_adapter.validate_json(payload)

    except ValidationError as exc:
        raise InvalidJobMessageError("Invalid job message.") from exc

    if not isinstance(
        job,
        MeetingProcessingJob,
    ):
        raise InvalidJobMessageError("Unsupported job type.")

    return job
