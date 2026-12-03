from __future__ import annotations

from app.src.core.config import settings
from src.inferance.vllm.tokenizer import (
    count_text_tokens,
    truncate_text,
)
from app.src.schemas.rag import (
    RAGContext,
    RAGSource,
)


def build_context(
    sources: list[RAGSource],
) -> RAGContext:
    if not sources:
        return RAGContext(
            text="",
            token_count=0,
            sources=[],
        )

    blocks: list[str] = []
    included_sources: list[RAGSource] = []

    used_tokens = 0

    for source in sources:
        block = _format_source(source)

        block = truncate_text(
            block,
            max_tokens=(settings.rag_max_source_tokens),
        )

        block_tokens = count_text_tokens(block)

        remaining = settings.rag_context_tokens - used_tokens

        if remaining <= 0:
            break

        if block_tokens > remaining:
            block = truncate_text(
                block,
                max_tokens=remaining,
            )

            block_tokens = count_text_tokens(block)

        if not block.strip():
            break

        blocks.append(block)

        included_sources.append(source)

        used_tokens += block_tokens

    return RAGContext(
        text="\n\n".join(blocks),
        token_count=used_tokens,
        sources=included_sources,
    )


def _format_source(
    source: RAGSource,
) -> str:
    speakers = ", ".join(source.speakers) if source.speakers else "Unknown"

    return (
        f'<source id="{source.source_id}">\n'
        f"meeting_id: {source.meeting_id}\n"
        f"time: {_format_time(source.start)}"
        f" - {_format_time(source.end)}\n"
        f"speakers: {speakers}\n"
        f"content:\n"
        f"{source.text}\n"
        f"</source>"
    )


def _format_time(
    seconds: float,
) -> str:
    milliseconds = round(seconds * 1000)

    hours, remainder = divmod(
        milliseconds,
        3_600_000,
    )

    minutes, remainder = divmod(
        remainder,
        60_000,
    )

    secs = remainder / 1000

    if hours:
        return f"{hours:02d}:{minutes:02d}:{secs:06.3f}"

    return f"{minutes:02d}:{secs:06.3f}"
