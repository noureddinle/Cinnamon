from __future__ import annotations

from pathlib import Path

import numpy as np

from app.src.core.config import settings
from app.src.core.exceptions import (
    AudioTooLargeError,
    InvalidAudioError,
)

SUPPORTED_AUDIO_EXTENSIONS = frozenset(
    {
        ".wav",
        ".mp3",
        ".m4a",
        ".aac",
        ".flac",
        ".ogg",
        ".opus",
        ".webm",
        ".mp4",
    }
)


def validate_audio_file(
    path: str | Path,
) -> Path:
    audio_path = Path(path)

    if not audio_path.exists():
        raise InvalidAudioError(f"Audio file does not exist: {audio_path}")

    if not audio_path.is_file():
        raise InvalidAudioError("Audio input must be a file.")

    extension = audio_path.suffix.lower()

    if extension not in SUPPORTED_AUDIO_EXTENSIONS:
        raise InvalidAudioError(f"Unsupported audio format: {extension}")

    size_bytes = audio_path.stat().st_size

    if size_bytes <= 0:
        raise InvalidAudioError("Audio file is empty.")

    max_bytes = settings.max_audio_upload_mb * 1024 * 1024

    if size_bytes > max_bytes:
        raise AudioTooLargeError(
            f"Audio file is {size_bytes / 1024 / 1024:.1f} MB; "
            f"maximum allowed size is "
            f"{settings.max_audio_upload_mb} MB."
        )

    return audio_path


def pcm16_to_float32(
    audio: bytes,
) -> np.ndarray:
    """
    Convert signed little-endian PCM16 audio to the normalized
    float32 waveform expected by faster-whisper.

    Chrome/live clients should ideally send:
        16 kHz
        mono
        signed PCM16
    """

    if not audio:
        return np.empty(
            0,
            dtype=np.float32,
        )

    if len(audio) % 2 != 0:
        raise InvalidAudioError("PCM16 payload contains an incomplete sample.")

    samples = np.frombuffer(
        audio,
        dtype="<i2",
    )

    return samples.astype(np.float32) / 32768.0


def audio_duration_seconds(
    waveform: np.ndarray,
    *,
    sample_rate: int | None = None,
) -> float:
    rate = sample_rate or settings.audio_sample_rate

    if rate <= 0:
        raise ValueError("sample_rate must be positive.")

    return len(waveform) / rate
