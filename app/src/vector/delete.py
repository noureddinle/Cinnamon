from __future__ import annotations

from uuid import UUID

from app.src.core.exceptions import AIError
from app.src.schemas.vector import (
    DeleteMeetingChunksResponse,
)
from app.src.vector.connection import (
    vector_database,
)


class VectorDeleteError(AIError):
    code = "vector_delete_error"


async def delete_meeting_chunks(
    *,
    workspace_id: UUID,
    meeting_id: UUID,
) -> DeleteMeetingChunksResponse:
    try:
        async with vector_database.connection() as connection:
            result = await connection.execute(
                """
                DELETE FROM meeting_vector_chunks
                WHERE workspace_id = $1
                  AND meeting_id = $2
                """,
                workspace_id,
                meeting_id,
            )

    except Exception as exc:
        raise VectorDeleteError("Failed to delete meeting vectors.") from exc

    return DeleteMeetingChunksResponse(
        meeting_id=meeting_id,
        deleted_chunks=(_affected_rows(result)),
    )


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
