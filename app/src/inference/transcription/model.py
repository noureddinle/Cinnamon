from __future__ import annotations

from functools import lru_cache
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from faster_whisper import WhisperModel

from app.src.core.config import settings
from app.src.core.exceptions import ConfigurationError


@lru_cache(maxsize=1)
def get_whisper_model() -> WhisperModel:
    """
    Load Whisper once per worker process.

    Model loading is intentionally lazy so importing the application
    does not immediately allocate GPU memory.
    """

    try:
        from faster_whisper import WhisperModel
    except ImportError as exc:
        raise ConfigurationError("Install ASR dependencies with uv sync --extra asr.") from exc

    return WhisperModel(
        settings.whisper_model,
        device=settings.whisper_device,
        compute_type=settings.whisper_compute_type,
    )
