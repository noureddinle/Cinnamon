from __future__ import annotations

import re

from app.src.schemas.rag import RAGSource
from app.src.schemas.vector import (
    VectorSearchResult,
)

_WHITESPACE = re.compile(r"\s+")


def select_sources(
    candidates: list[VectorSearchResult],
    *,
    limit: int,
) -> list[RAGSource]:
    """
    Select high-quality retrieval sources while reducing
    duplicate and heavily overlapping transcript chunks.

    Input order is assumed to already be similarity-ranked.
    """

    if limit <= 0:
        return []

    selected: list[VectorSearchResult] = []

    text_fingerprints: set[str] = set()

    for candidate in candidates:
        fingerprint = _fingerprint(candidate.text)

        if fingerprint in text_fingerprints:
            continue

        if _is_redundant(
            candidate,
            selected,
        ):
            continue

        selected.append(candidate)

        text_fingerprints.add(fingerprint)

        if len(selected) >= limit:
            break

    return [
        _to_source(
            candidate,
            index=index,
        )
        for index, candidate in enumerate(
            selected,
            start=1,
        )
    ]


def _is_redundant(
    candidate: VectorSearchResult,
    selected: list[VectorSearchResult],
) -> bool:
    candidate_ids = set(candidate.segment_ids)

    if not candidate_ids:
        return False

    for existing in selected:
        if existing.meeting_id != candidate.meeting_id:
            continue

        existing_ids = set(existing.segment_ids)

        if not existing_ids:
            continue

        intersection = len(candidate_ids & existing_ids)

        union = len(candidate_ids | existing_ids)

        if union == 0:
            continue

        overlap = intersection / union

        if overlap >= 0.75:
            return True

    return False


def _fingerprint(
    text: str,
) -> str:
    return _WHITESPACE.sub(
        " ",
        text.strip().lower(),
    )


def _to_source(
    result: VectorSearchResult,
    *,
    index: int,
) -> RAGSource:
    return RAGSource(
        source_id=f"S{index}",
        chunk_id=result.chunk_id,
        meeting_id=result.meeting_id,
        sequence=result.sequence,
        text=result.text,
        start=result.start,
        end=result.end,
        speakers=result.speakers,
        segment_ids=result.segment_ids,
        score=result.score,
    )
