from __future__ import annotations

from app.src.chunking.token import (
    count_tokens,
)
from app.src.schemas.chunking import ChunkUnit


def format_chunk_text(
    units: list[ChunkUnit],
) -> str:
    """
    Preserve speaker structure without repeating the speaker
    name before every tiny STT segment.
    """

    if not units:
        return ""

    lines: list[str] = []

    current_speaker: str | None = None
    current_text: list[str] = []

    for unit in units:
        speaker = unit.speaker

        if current_text and speaker != current_speaker:
            lines.append(
                _format_speaker_block(
                    current_speaker,
                    current_text,
                )
            )

            current_text = []

        current_speaker = speaker
        current_text.append(unit.text.strip())

    if current_text:
        lines.append(
            _format_speaker_block(
                current_speaker,
                current_text,
            )
        )

    return "\n".join(lines).strip()


def chunk_token_count(
    units: list[ChunkUnit],
) -> int:
    return count_tokens(format_chunk_text(units))


def _format_speaker_block(
    speaker: str | None,
    texts: list[str],
) -> str:
    content = " ".join(text for text in texts if text).strip()

    if not speaker:
        return content

    return f"{speaker}: {content}"
