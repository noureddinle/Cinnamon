from __future__ import annotations

from functools import lru_cache
from threading import Lock
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from sentence_transformers import SentenceTransformer

from app.src.core.config import settings
from app.src.core.exceptions import (
    ConfigurationError,
)

embedding_inference_lock = Lock()


def _resolve_device() -> str:
    import torch

    device = settings.embedding_device

    if device == "cuda":
        if not torch.cuda.is_available():
            raise ConfigurationError("embedding_device is set to CUDA but CUDA is not available.")

        return "cuda"

    if device == "cpu":
        return "cpu"

    return "cuda" if torch.cuda.is_available() else "cpu"


@lru_cache(maxsize=1)
def get_embedding_model() -> SentenceTransformer:
    try:
        from sentence_transformers import SentenceTransformer
    except ImportError as exc:
        raise ConfigurationError(
            "Install embedding dependencies with uv sync --extra embeddings."
        ) from exc

    try:
        model = SentenceTransformer(
            settings.embedding_model,
            device=_resolve_device(),
        )

    except Exception as exc:
        raise ConfigurationError(
            f"Failed to load embedding model '{settings.embedding_model}'."
        ) from exc

    dimension = model.get_sentence_embedding_dimension()

    if dimension is None:
        raise ConfigurationError("Embedding model did not report its output dimension.")

    if dimension != settings.embedding_dimension:
        raise ConfigurationError(
            "Embedding dimension mismatch: "
            f"expected "
            f"{settings.embedding_dimension}, "
            f"received {dimension}."
        )

    return model
