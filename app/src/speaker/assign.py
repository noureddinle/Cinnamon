from __future__ import annotations

from app.src.schemas.speaker import (
    SpeakerTurn,
)


def assign_speaker(
    *,
    start: float,
    end: float,
    turns: list[SpeakerTurn],
    max_gap_seconds: float = 0.75,
) -> str | None:
    """
    Assign the speaker with the greatest overlap.

    If there is no direct overlap, use the closest speaker
    only when the temporal gap is small enough.

    This fallback helps compensate for small differences between
    STT timestamps and speaker-detection timestamps.
    """

    if end <= start:
        return None

    best_speaker: str | None = None
    best_overlap = 0.0
    best_distance = float("inf")

    interval_midpoint = (start + end) / 2

    for turn in turns:
        overlap = _overlap_duration(
            start,
            end,
            turn.start,
            turn.end,
        )

        turn_midpoint = (turn.start + turn.end) / 2

        midpoint_distance = abs(interval_midpoint - turn_midpoint)

        if overlap > best_overlap:
            best_speaker = turn.speaker
            best_overlap = overlap
            best_distance = midpoint_distance

            continue

        if overlap == best_overlap and overlap > 0 and midpoint_distance < best_distance:
            best_speaker = turn.speaker
            best_distance = midpoint_distance

    if best_speaker is not None:
        return best_speaker

    closest_speaker: str | None = None
    closest_gap = float("inf")

    for turn in turns:
        gap = _interval_gap(
            start,
            end,
            turn.start,
            turn.end,
        )

        if gap < closest_gap:
            closest_gap = gap
            closest_speaker = turn.speaker

    if closest_gap <= max_gap_seconds:
        return closest_speaker

    return None


def _overlap_duration(
    first_start: float,
    first_end: float,
    second_start: float,
    second_end: float,
) -> float:
    return max(
        0.0,
        min(
            first_end,
            second_end,
        )
        - max(
            first_start,
            second_start,
        ),
    )


def _interval_gap(
    first_start: float,
    first_end: float,
    second_start: float,
    second_end: float,
) -> float:
    if first_end >= second_start and second_end >= first_start:
        return 0.0

    if first_end < second_start:
        return second_start - first_end

    return first_start - second_end
