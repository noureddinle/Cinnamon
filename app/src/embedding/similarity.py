from __future__ import annotations

import numpy as np

from app.src.schemas.embedding import (
    DocumentEmbedding,
    SimilarityResult,
)


def cosine_similarity(
    first: list[float],
    second: list[float],
) -> float:
    first_vector = _to_vector(first)

    second_vector = _to_vector(second)

    if first_vector.shape != second_vector.shape:
        raise ValueError("Embedding dimensions must match.")

    first_norm = np.linalg.norm(first_vector)

    second_norm = np.linalg.norm(second_vector)

    if first_norm == 0 or second_norm == 0:
        return 0.0

    score = np.dot(
        first_vector,
        second_vector,
    ) / (first_norm * second_norm)

    return float(
        np.clip(
            score,
            -1.0,
            1.0,
        )
    )


def rank_by_similarity(
    *,
    query_embedding: list[float],
    documents: list[DocumentEmbedding],
    limit: int = 10,
    min_score: float | None = None,
) -> list[SimilarityResult]:
    if limit <= 0:
        return []

    if not documents:
        return []

    query = _to_vector(query_embedding)

    if np.linalg.norm(query) == 0:
        return []

    results: list[SimilarityResult] = []

    for document in documents:
        vector = _to_vector(document.embedding)

        if vector.shape != query.shape:
            raise ValueError("Embedding dimensions must match.")

        score = cosine_similarity(
            query_embedding,
            document.embedding,
        )

        if min_score is not None and score < min_score:
            continue

        results.append(
            SimilarityResult(
                id=document.id,
                score=score,
            )
        )

    results.sort(
        key=lambda result: result.score,
        reverse=True,
    )

    return results[:limit]


def _to_vector(
    embedding: list[float],
) -> np.ndarray:
    if not embedding:
        raise ValueError("Embedding cannot be empty.")

    vector = np.asarray(
        embedding,
        dtype=np.float32,
    )

    if vector.ndim != 1:
        raise ValueError("Embedding must be one-dimensional.")

    if not np.isfinite(vector).all():
        raise ValueError("Embedding contains non-finite values.")

    return vector
