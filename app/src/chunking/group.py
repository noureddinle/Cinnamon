from __future__ import annotations

from app.src.chunking.format import (
    chunk_token_count,
)
from app.src.schemas.chunking import (
    ChunkingOptions,
    ChunkUnit,
)


def group_chunk_units(
    units: list[ChunkUnit],
    options: ChunkingOptions,
) -> list[list[ChunkUnit]]:
    if not units:
        return []

    groups: list[list[ChunkUnit]] = []

    current: list[ChunkUnit] = []

    for unit in units:
        if not current:
            current = [unit]
            continue

        candidate = [
            *current,
            unit,
        ]

        candidate_tokens = chunk_token_count(candidate)

        previous = current[-1]

        gap = max(
            0.0,
            unit.start - previous.end,
        )

        speaker_changed = (
            unit.speaker is not None
            and previous.speaker is not None
            and unit.speaker != previous.speaker
        )

        current_tokens = chunk_token_count(current)

        hard_boundary = candidate_tokens > options.max_tokens or gap > options.max_gap_seconds

        soft_boundary = current_tokens >= options.target_tokens and (speaker_changed or gap >= 1.0)

        if hard_boundary or soft_boundary:
            groups.append(current)
            current = [unit]
            continue

        current.append(unit)

    if current:
        groups.append(current)

    return _merge_small_tail(
        groups,
        options,
    )


def _merge_small_tail(
    groups: list[list[ChunkUnit]],
    options: ChunkingOptions,
) -> list[list[ChunkUnit]]:
    if len(groups) < 2:
        return groups

    last = groups[-1]

    if chunk_token_count(last) >= options.min_tokens:
        return groups

    previous = groups[-2]

    combined = [
        *previous,
        *last,
    ]

    if chunk_token_count(combined) <= options.max_tokens:
        groups[-2] = combined
        groups.pop()

    return groups
