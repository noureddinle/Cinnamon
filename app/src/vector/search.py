from __future__ import annotations

import asyncpg
import numpy as np
from pgvector import Vector as PgVector

from app.src.core.config import settings
from app.src.core.exceptions import AIError
from app.src.schemas.vector import (
    VectorSearchRequest,
    VectorSearchResponse,
    VectorSearchResult,
)
from app.src.vector.connection import (
    vector_database,
)


class VectorSearchError(AIError):
    code = "vector_search_error"


_SEARCH_SQL = """
SELECT
    chunk_id,
    meeting_id,
    sequence,
    text,
    start_seconds,
    end_seconds,
    token_count,
    speakers,
    segment_ids,
    overlap_segment_ids,
    1 - (embedding <=> $1) AS score
FROM meeting_vector_chunks
WHERE workspace_id = $2

  AND (
      $3::uuid[] IS NULL
      OR meeting_id = ANY($3::uuid[])
  )

  AND embedding_model = $4

  AND (
      $5::double precision IS NULL
      OR (
          1 - (embedding <=> $1)
      ) >= $5
  )

ORDER BY embedding <=> $1
LIMIT $6
"""


async def search_chunks(
    request: VectorSearchRequest,
) -> VectorSearchResponse:
    query_vector = _validate_query_embedding(request.query_embedding)

    model = request.embedding_model or settings.embedding_model

    try:
        async with vector_database.connection() as connection:
            rows = await connection.fetch(
                _SEARCH_SQL,
                PgVector(query_vector),
                request.workspace_id,
                request.meeting_ids,
                model,
                request.min_score,
                request.limit,
            )

    except Exception as exc:
        raise VectorSearchError("Vector similarity search failed.") from exc

    results = [_map_result(row) for row in rows]

    return VectorSearchResponse(results=results)


def _map_result(
    row: asyncpg.Record,
) -> VectorSearchResult:
    score = float(row["score"])

    # Protect Pydantic from tiny floating-point
    # overshoots such as 1.00000001.
    score = max(
        -1.0,
        min(
            1.0,
            score,
        ),
    )

    return VectorSearchResult(
        chunk_id=row["chunk_id"],
        meeting_id=row["meeting_id"],
        sequence=row["sequence"],
        text=row["text"],
        start=float(row["start_seconds"]),
        end=float(row["end_seconds"]),
        token_count=(row["token_count"]),
        speakers=list(row["speakers"] or []),
        segment_ids=list(row["segment_ids"] or []),
        overlap_segment_ids=list(row["overlap_segment_ids"] or []),
        score=score,
    )


def _validate_query_embedding(
    embedding: list[float],
) -> np.ndarray:
    vector = np.asarray(
        embedding,
        dtype=np.float32,
    )

    if vector.ndim != 1:
        raise VectorSearchError("Query embedding must be one-dimensional.")

    if vector.shape[0] != settings.embedding_dimension:
        raise VectorSearchError("Query embedding dimension mismatch.")

    if not np.isfinite(vector).all():
        raise VectorSearchError("Query embedding contains non-finite values.")

    return vector
