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
    DocumentEmbedding,
    DocumentEmbeddingRequest,
    DocumentEmbeddingResponse,
)

_inference_lock = Lock()


class DocumentEmbeddingError(AIError):
    code = "document_embedding_error"


async def embed_documents(
    request: DocumentEmbeddingRequest,
) -> DocumentEmbeddingResponse:
    """
    Generate retrieval embeddings for documents/passages.

    The synchronous PyTorch inference is executed outside
    the asyncio event loop.
    """

    return await asyncio.to_thread(
        _embed_documents_sync,
        request,
    )


def _embed_documents_sync(
    request: DocumentEmbeddingRequest,
) -> DocumentEmbeddingResponse:
    model = get_embedding_model()

    texts = [document.text for document in request.documents]

    try:
        with _inference_lock:
            vectors = model.encode_document(
                texts,
                batch_size=(settings.embedding_batch_size),
                convert_to_numpy=True,
                normalize_embeddings=(settings.embedding_normalize),
                show_progress_bar=False,
            )

    except Exception as exc:
        raise DocumentEmbeddingError("Failed to generate document embeddings.") from exc

    vectors = _validate_vectors(
        vectors,
        expected_count=len(texts),
    )

    embeddings = [
        DocumentEmbedding(
            id=document.id,
            embedding=vector.tolist(),
        )
        for document, vector in zip(
            request.documents,
            vectors,
            strict=True,
        )
    ]

    return DocumentEmbeddingResponse(
        model=settings.embedding_model,
        dimension=(settings.embedding_dimension),
        embeddings=embeddings,
    )


def _validate_vectors(
    vectors: np.ndarray,
    *,
    expected_count: int,
) -> np.ndarray:
    if not isinstance(
        vectors,
        np.ndarray,
    ):
        raise DocumentEmbeddingError("Embedding model returned an invalid result.")

    if vectors.ndim != 2:
        raise DocumentEmbeddingError("Document embeddings must be a two-dimensional matrix.")

    if vectors.shape[0] != expected_count:
        raise DocumentEmbeddingError("Embedding count does not match document count.")

    if vectors.shape[1] != settings.embedding_dimension:
        raise DocumentEmbeddingError("Unexpected embedding dimension.")

    if not np.isfinite(vectors).all():
        raise DocumentEmbeddingError("Embedding output contains non-finite values.")

    return vectors.astype(
        np.float32,
        copy=False,
    )
