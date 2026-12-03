from __future__ import annotations

import re

from app.src.chunking.token import (
    count_tokens,
    split_text_by_tokens,
)
from app.src.schemas.chunking import ChunkUnit
from app.src.schemas.transcription import (
    TranscriptionSegment,
)

_SENTENCE_BOUNDARY = re.compile(r"(?<=[.!?。\uFF01\uFF1F])\s+")


def split_transcript_segments(
    segments: list[TranscriptionSegment],
    *,
    max_tokens: int,
) -> list[ChunkUnit]:
    units: list[ChunkUnit] = []

    for segment in segments:
        text = segment.text.strip()

        if not text:
            continue

        pieces = _split_segment_text(
            text,
            max_tokens=max_tokens,
        )

        if not pieces:
            continue

        units.extend(
            _build_units(
                segment,
                pieces,
            )
        )

    return units


def _split_segment_text(
    text: str,
    *,
    max_tokens: int,
) -> list[str]:
    if count_tokens(text) <= max_tokens:
        return [text]

    sentences = [
        sentence.strip() for sentence in _SENTENCE_BOUNDARY.split(text) if sentence.strip()
    ]

    if len(sentences) <= 1:
        return split_text_by_tokens(
            text,
            max_tokens=max_tokens,
        )

    pieces: list[str] = []
    current: list[str] = []

    for sentence in sentences:
        if count_tokens(sentence) > max_tokens:
            if current:
                pieces.append(" ".join(current))
                current = []

            pieces.extend(
                split_text_by_tokens(
                    sentence,
                    max_tokens=max_tokens,
                )
            )

            continue

        candidate = " ".join([*current, sentence])

        if current and count_tokens(candidate) > max_tokens:
            pieces.append(" ".join(current))

            current = [sentence]
            continue

        current.append(sentence)

    if current:
        pieces.append(" ".join(current))

    return pieces


def _build_units(
    segment: TranscriptionSegment,
    pieces: list[str],
) -> list[ChunkUnit]:
    token_counts = [count_tokens(piece) for piece in pieces]

    total_weight = sum(token_counts)

    if total_weight <= 0:
        return []

    duration = segment.end - segment.start

    units: list[ChunkUnit] = []

    consumed = 0

    for piece, tokens in zip(
        pieces,
        token_counts,
        strict=True,
    ):
        start_ratio = consumed / total_weight

        consumed += tokens

        end_ratio = consumed / total_weight

        start = segment.start + duration * start_ratio

        end = segment.start + duration * end_ratio

        units.append(
            ChunkUnit(
                segment_id=segment.id,
                text=piece,
                start=start,
                end=end,
                speaker=segment.speaker,
                token_count=tokens,
            )
        )

    return units
