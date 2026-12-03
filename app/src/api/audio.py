from __future__ import annotations

import asyncio
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager, suppress
from pathlib import Path
from tempfile import NamedTemporaryFile

from fastapi import UploadFile

from app.src.core.config import settings
from app.src.core.exceptions import AudioTooLargeError, InvalidAudioError
from src.inferance.transcription.audio import SUPPORTED_AUDIO_EXTENSIONS

_UPLOAD_CHUNK_SIZE = 1024 * 1024


@asynccontextmanager
async def save_audio_upload(upload: UploadFile) -> AsyncIterator[Path]:
    suffix = _validate_filename(upload.filename)
    max_bytes = settings.max_audio_upload_mb * 1024 * 1024
    with NamedTemporaryFile(prefix="meeting-ai-", suffix=suffix, delete=False) as temporary:
        path = Path(temporary.name)
        try:
            total_bytes = 0
            while chunk := await upload.read(_UPLOAD_CHUNK_SIZE):
                total_bytes += len(chunk)
                if total_bytes > max_bytes:
                    raise AudioTooLargeError(
                        f"Audio upload exceeds {settings.max_audio_upload_mb} MB."
                    )
                await asyncio.to_thread(temporary.write, chunk)
            if not total_bytes:
                raise InvalidAudioError("Uploaded audio is empty.")
            await asyncio.to_thread(temporary.close)
            yield path
        finally:
            await upload.close()
            with suppress(OSError):
                await asyncio.to_thread(path.unlink, missing_ok=True)


def _validate_filename(filename: str | None) -> str:
    if not filename:
        raise InvalidAudioError("Audio filename is required.")
    suffix = Path(filename).suffix.lower()
    if suffix not in SUPPORTED_AUDIO_EXTENSIONS:
        raise InvalidAudioError(f"Unsupported audio format: {suffix or 'unknown'}.")
    return suffix
