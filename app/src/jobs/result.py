from __future__ import annotations

import asyncio
import gzip
import os
from pathlib import Path
from tempfile import NamedTemporaryFile

from app.src.core.config import settings
from app.src.core.exceptions import (
    ConfigurationError,
    IntegrationError,
)
from app.src.schemas.jobs import (
    MeetingProcessingArtifact,
)


async def store_job_result(
    artifact: MeetingProcessingArtifact,
    *,
    attempt: int = 1,
) -> str:
    if attempt < 1:
        raise ValueError("Job attempt must be positive.")
    bucket_name = settings.jobs_result_bucket

    if not bucket_name and settings.jobs_result_directory is None:
        raise ConfigurationError(
            "jobs_result_bucket or a development jobs_result_directory is required."
        )

    object_name = (
        "meeting-jobs/"
        f"{artifact.workspace_id}/"
        f"{artifact.meeting_id}/"
        f"{artifact.job_id}/"
        f"result-{attempt}.json.gz"
    )

    payload = gzip.compress(artifact.model_dump_json().encode("utf-8"))

    if settings.jobs_result_directory is not None:
        if settings.environment not in {"development", "test"}:
            raise ConfigurationError("Local result storage is not allowed in this environment.")
        path = settings.jobs_result_directory.resolve() / object_name
        await asyncio.to_thread(_store_local, path, payload)
        return path.as_uri()

    if not bucket_name:
        raise ConfigurationError("jobs_result_bucket is required for cloud result storage.")

    await asyncio.to_thread(
        _upload,
        bucket_name,
        object_name,
        payload,
    )

    return f"gs://{bucket_name}/{object_name}"


def _upload(
    bucket_name: str,
    object_name: str,
    payload: bytes,
) -> None:
    from google.cloud import storage

    try:
        client = storage.Client(project=(settings.gcp_project_id))

        blob = client.bucket(bucket_name).blob(object_name)

        blob.content_encoding = "gzip"

        blob.upload_from_string(
            payload,
            content_type=("application/json"),
        )

    except Exception as exc:
        raise IntegrationError("Failed to store job result.") from exc


def _store_local(path: Path, payload: bytes) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with NamedTemporaryFile(dir=path.parent, delete=False) as temporary:
        temporary_path = Path(temporary.name)
        try:
            temporary.write(payload)
            temporary.flush()
            os.fsync(temporary.fileno())
        except BaseException:
            temporary_path.unlink(missing_ok=True)
            raise
    try:
        os.replace(temporary_path, path)
    finally:
        temporary_path.unlink(missing_ok=True)
