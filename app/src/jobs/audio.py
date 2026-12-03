from __future__ import annotations

import asyncio
from collections.abc import (
    AsyncIterator,
)
from contextlib import asynccontextmanager
from functools import lru_cache
from pathlib import Path
from tempfile import NamedTemporaryFile
from typing import TYPE_CHECKING
from urllib.parse import urlparse

if TYPE_CHECKING:
    from google.cloud import storage

from app.src.core.config import settings
from app.src.core.exceptions import (
    IntegrationError,
    InvalidAudioError,
)


@lru_cache(maxsize=1)
def get_storage_client() -> storage.Client:
    from google.cloud import storage

    return storage.Client(project=settings.gcp_project_id)


@asynccontextmanager
async def materialize_audio(
    uri: str,
) -> AsyncIterator[Path]:
    if uri.startswith("gs://"):
        async with _download_audio(uri) as path:
            yield path

        return

    if uri.startswith("file://") and settings.environment in {"development", "test"}:
        path = Path(uri.removeprefix("file://"))

        if not path.is_file():
            raise InvalidAudioError("Local job audio file does not exist.")

        yield path
        return

    raise InvalidAudioError("Job audio URI must use gs://.")


@asynccontextmanager
async def _download_audio(
    uri: str,
) -> AsyncIterator[Path]:
    bucket_name, object_name = _parse_gcs_uri(uri)

    suffix = Path(object_name).suffix or ".audio"

    with NamedTemporaryFile(
        prefix="ai-job-",
        suffix=suffix,
        delete=False,
    ) as temp:
        path = Path(temp.name)

    try:
        await asyncio.to_thread(
            _download_sync,
            bucket_name,
            object_name,
            path,
        )

        yield path

    finally:
        await asyncio.to_thread(
            path.unlink,
            missing_ok=True,
        )


def _download_sync(
    bucket_name: str,
    object_name: str,
    destination: Path,
) -> None:
    client = get_storage_client()

    bucket = client.bucket(bucket_name)

    blob = bucket.blob(object_name)

    try:
        blob.download_to_filename(str(destination))

    except Exception as exc:
        raise IntegrationError("Failed to download job audio.") from exc


def _parse_gcs_uri(
    uri: str,
) -> tuple[str, str]:
    parsed = urlparse(uri)

    bucket = parsed.netloc

    object_name = parsed.path.lstrip("/")

    if not bucket or not object_name:
        raise InvalidAudioError("Invalid gs:// audio URI.")

    return bucket, object_name
