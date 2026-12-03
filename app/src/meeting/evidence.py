from __future__ import annotations

from app.src.core.exceptions import (
    LLMResponseError,
)


def validate_segment_references(
    references: list[int],
    valid_ids: set[int],
) -> list[int]:
    """
    Validate and deduplicate model-generated source IDs.

    Invalid references are considered an invalid model response,
    not silently discarded.
    """

    result: list[int] = []
    seen: set[int] = set()

    for segment_id in references:
        if segment_id not in valid_ids:
            raise LLMResponseError(f"Meeting model referenced unknown segment {segment_id}.")

        if segment_id in seen:
            continue

        seen.add(segment_id)
        result.append(segment_id)

    return result
