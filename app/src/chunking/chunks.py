from __future__ import annotations

from collections.abc import Iterable

from app.src.chunking.format import (
    chunk_token_count,
    format_chunk_text,
)
from app.src.chunking.group import (
    group_chunk_units,
)
from app.src.chunking.overlap import (
    add_chunk_overlap,
)
from app.src.chunking.split import (
    split_transcript_segments,
)
from app.src.chunking.token import (
    count_tokens,
)
from app.src.schemas.chunking import (
    ChunkingOptions,
    ChunkingResponse,
    ChunkUnit,
    TranscriptChunk,
)
from app.src.schemas.transcription import (
    TranscriptionResponse,
)


def build_transcript_chunks(
    transcript: TranscriptionResponse,
    options: ChunkingOptions | None = None,
) -> ChunkingResponse:
    """
    Convert a speaker-aware transcript into deterministic,
    retrieval-ready chunks.
    """

    config = options or ChunkingOptions()

    if not transcript.segments:
        return ChunkingResponse(
            chunks=[],
            total_chunks=0,
            source_tokens=0,
        )

    units = split_transcript_segments(
        transcript.segments,
        max_tokens=config.max_tokens,
    )

    groups = group_chunk_units(
        units,
        config,
    )

    groups = add_chunk_overlap(
        groups,
        config,
    )

    chunks = [
        _build_chunk(
            sequence=index,
            units=group,
            max_tokens=(config.max_tokens),
        )
        for index, group in enumerate(groups)
    ]

    source_tokens = count_tokens(transcript.text)

    return ChunkingResponse(
        chunks=chunks,
        total_chunks=len(chunks),
        source_tokens=source_tokens,
    )


def _build_chunk(
    *,
    sequence: int,
    units: list[ChunkUnit],
    max_tokens: int,
) -> TranscriptChunk:
    text = format_chunk_text(units)

    tokens = chunk_token_count(units)

    if tokens > max_tokens:
        raise RuntimeError(
            "Chunking invariant violated: "
            f"chunk contains {tokens} tokens "
            f"but limit is {max_tokens}."
        )

    speakers = _unique_preserving_order(unit.speaker for unit in units if unit.speaker)

    segment_ids = _unique_preserving_order(unit.segment_id for unit in units)

    overlap_segment_ids = _unique_preserving_order(
        unit.segment_id for unit in units if unit.is_overlap
    )

    return TranscriptChunk(
        sequence=sequence,
        text=text,
        start=min(unit.start for unit in units),
        end=max(unit.end for unit in units),
        token_count=tokens,
        speakers=speakers,
        segment_ids=segment_ids,
        overlap_segment_ids=(overlap_segment_ids),
    )


def _unique_preserving_order[T](
    values: Iterable[T],
) -> list[T]:
    return list(dict.fromkeys(values))
