from __future__ import annotations

from functools import lru_cache
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    import torch
    from pyannote.audio import Pipeline

from app.src.core.config import settings
from app.src.core.exceptions import ConfigurationError


def _resolve_device() -> torch.device:
    import torch

    if settings.speaker_device == "cuda":
        if not torch.cuda.is_available():
            raise ConfigurationError("speaker_device is set to CUDA but CUDA is not available.")

        return torch.device("cuda")

    if settings.speaker_device == "cpu":
        return torch.device("cpu")

    if torch.cuda.is_available():
        return torch.device("cuda")

    return torch.device("cpu")


@lru_cache(maxsize=1)
def get_speaker_pipeline() -> Pipeline:
    """
    Lazily load the pyannote speaker pipeline once
    per application worker.
    """

    try:
        from pyannote.audio import Pipeline
    except ImportError as exc:
        raise ConfigurationError(
            "Install diarization dependencies with uv sync --extra speakers."
        ) from exc

    token = settings.huggingface_token.get_secret_value() if settings.huggingface_token else None

    try:
        pipeline = Pipeline.from_pretrained(
            settings.speaker_model,
            token=token,
        )

    except Exception as exc:
        raise ConfigurationError("Failed to load the speaker detection model.") from exc

    if pipeline is None:
        raise ConfigurationError("Speaker detection pipeline could not be loaded.")

    pipeline.to(_resolve_device())

    return pipeline
