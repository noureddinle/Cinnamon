from __future__ import annotations

from uuid import UUID

import asyncpg
import numpy as np
from pgvector import Vector as PgVector

from app.src.core.config import settings
from app.src.core.exceptions import AIError
from app.src.schemas.vector import (
    SyncMeetingChunksRequest,
    SyncMeetingChunksResponse,
    VectorChunkWrite,
)
from app.src.vector.connection import (
    vector_database,
)


class VectorSyncError(AIError):
    code = "vector_sync_error"


_UPSERT_SQL = """
INSERT INTO meeting_vector_chunks (
    workspace_id,
    meeting_id,
    chunk_id,
    sequence,
    text,
    start_seconds,
    end_seconds,
    token_count,
    speakers,
    segment_ids,
    overlap_segment_ids,
    embedding_model,
    embedding,
    updated_at
)
VALUES (
    $1,
    $2,
    $3,
    $4,
    $5,
    $6,
    $7,
    $8,
    $9,
    $10,
    $11,
    $12,
    $13,
    NOW()
)
ON CONFLICT (
    workspace_id,
    meeting_id,
    chunk_id
)
DO UPDATE SET
    sequence = EXCLUDED.sequence,
    text = EXCLUDED.text,
    start_seconds = EXCLUDED.start_seconds,
    end_seconds = EXCLUDED.end_seconds,
    token_count = EXCLUDED.token_count,
    speakers = EXCLUDED.speakers,
    segment_ids = EXCLUDED.segment_ids,
    overlap_segment_ids = EXCLUDED.overlap_segment_ids,
    embedding_model = EXCLUDED.embedding_model,
    embedding = EXCLUDED.embedding,
    updated_at = NOW()
"""


async def sync_meeting_chunks(
    request: SyncMeetingChunksRequest,
) -> SyncMeetingChunksResponse:
    rows = [
        _build_row(
            request,
            chunk,
        )
        for chunk in request.chunks
    ]

    incoming_chunk_ids = [chunk.chunk_id for chunk in request.chunks]

    try:
        async with vector_database.connection() as connection, connection.transaction():
            deleted = await _delete_stale_chunks(
                connection=connection,
                workspace_id=(request.workspace_id),
                meeting_id=(request.meeting_id),
                chunk_ids=(incoming_chunk_ids),
            )

            if rows:
                await connection.executemany(
                    _UPSERT_SQL,
                    rows,
                )

    except Exception as exc:
        if isinstance(
            exc,
            VectorSyncError,
        ):
            raise

        raise VectorSyncError("Failed to synchronize meeting vectors.") from exc

    return SyncMeetingChunksResponse(
        meeting_id=request.meeting_id,
        stored_chunks=len(rows),
        deleted_stale_chunks=deleted,
    )


def _build_row(
    request: SyncMeetingChunksRequest,
    chunk: VectorChunkWrite,
) -> tuple[object, ...]:
    embedding = _validate_embedding(chunk.embedding)

    return (
        request.workspace_id,
        request.meeting_id,
        chunk.chunk_id,
        chunk.sequence,
        chunk.text,
        chunk.start,
        chunk.end,
        chunk.token_count,
        chunk.speakers,
        chunk.segment_ids,
        chunk.overlap_segment_ids,
        request.embedding_model,
        PgVector(embedding),
    )


async def _delete_stale_chunks(
    *,
    connection: asyncpg.pool.PoolConnectionProxy,
    workspace_id: UUID,
    meeting_id: UUID,
    chunk_ids: list[str],
) -> int:
    if not chunk_ids:
        result = await connection.execute(
            """
            DELETE FROM meeting_vector_chunks
            WHERE workspace_id = $1
              AND meeting_id = $2
            """,
            workspace_id,
            meeting_id,
        )

        return _affected_rows(result)

    result = await connection.execute(
        """
        DELETE FROM meeting_vector_chunks
        WHERE workspace_id = $1
          AND meeting_id = $2
          AND NOT (
              chunk_id = ANY($3::text[])
          )
        """,
        workspace_id,
        meeting_id,
        chunk_ids,
    )

    return _affected_rows(result)


def _validate_embedding(
    embedding: list[float],
) -> np.ndarray:
    vector = np.asarray(
        embedding,
        dtype=np.float32,
    )

    if vector.ndim != 1:
        raise VectorSyncError("Embedding must be one-dimensional.")

    if vector.shape[0] != settings.embedding_dimension:
        raise VectorSyncError(
            "Embedding dimension mismatch: "
            f"expected "
            f"{settings.embedding_dimension}, "
            f"received {vector.shape[0]}."
        )

    if not np.isfinite(vector).all():
        raise VectorSyncError("Embedding contains non-finite values.")

    return vector


def _affected_rows(
    command: str,
) -> int:
    try:
        return int(
            command.rsplit(
                " ",
                maxsplit=1,
            )[-1]
        )

    except (
        ValueError,
        IndexError,
    ):
        return 0
