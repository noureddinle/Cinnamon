from __future__ import annotations

from app.src.chunking.format import (
    chunk_token_count,
)
from app.src.schemas.chunking import (
    ChunkingOptions,
    ChunkUnit,
)


def add_chunk_overlap(
    groups: list[list[ChunkUnit]],
    options: ChunkingOptions,
) -> list[list[ChunkUnit]]:
    if len(groups) <= 1 or options.overlap_tokens <= 0:
        return groups

    result: list[list[ChunkUnit]] = [groups[0]]

    for index in range(
        1,
        len(groups),
    ):
        previous = groups[index - 1]

        current = groups[index]

        overlap = _select_overlap(
            previous,
            max_tokens=(options.overlap_tokens),
        )

        overlap = [
            unit.model_copy(
                update={
                    "is_overlap": True,
                }
            )
            for unit in overlap
        ]

        candidate = [
            *overlap,
            *current,
        ]

        # Remove oldest overlap units until the
        # final chunk obeys the hard maximum.
        while overlap and chunk_token_count(candidate) > options.max_tokens:
            overlap.pop(0)

            candidate = [
                *overlap,
                *current,
            ]

        result.append(candidate)

    return result


def _select_overlap(
    units: list[ChunkUnit],
    *,
    max_tokens: int,
) -> list[ChunkUnit]:
    selected: list[ChunkUnit] = []

    for unit in reversed(units):
        candidate = [
            unit,
            *selected,
        ]

        if chunk_token_count(candidate) > max_tokens:
            break

        selected = candidate

    return selected
