from __future__ import annotations

import asyncio
from threading import Lock

import numpy as np

from app.src.core.config import settings
from app.src.core.exceptions import AIError
from app.src.embedding.model import (
    get_embedding_model,
)
from app.src.schemas.embedding import (
    QueryEmbeddingRequest,
    QueryEmbeddingResponse,
)

_inference_lock = Lock()


class QueryEmbeddingError(AIError):
    code = "query_embedding_error"


async def embed_query(
    request: QueryEmbeddingRequest,
) -> QueryEmbeddingResponse:
    return await asyncio.to_thread(
        _embed_query_sync,
        request,
    )


def _embed_query_sync(
    request: QueryEmbeddingRequest,
) -> QueryEmbeddingResponse:
    model = get_embedding_model()

    try:
        with _inference_lock:
            vector = model.encode_query(
                request.query,
                convert_to_numpy=True,
                normalize_embeddings=(settings.embedding_normalize),
                show_progress_bar=False,
            )

    except Exception as exc:
        raise QueryEmbeddingError("Failed to generate query embedding.") from exc

    vector = _validate_vector(vector)

    return QueryEmbeddingResponse(
        model=settings.embedding_model,
        dimension=(settings.embedding_dimension),
        embedding=vector.tolist(),
    )


def _validate_vector(
    vector: np.ndarray,
) -> np.ndarray:
    if not isinstance(
        vector,
        np.ndarray,
    ):
        raise QueryEmbeddingError("Embedding model returned an invalid result.")

    if vector.ndim != 1:
        raise QueryEmbeddingError("Query embedding must be one-dimensional.")

    if vector.shape[0] != settings.embedding_dimension:
        raise QueryEmbeddingError("Unexpected query embedding dimension.")

    if not np.isfinite(vector).all():
        raise QueryEmbeddingError("Query embedding contains non-finite values.")

    return vector.astype(
        np.float32,
        copy=False,
    )
