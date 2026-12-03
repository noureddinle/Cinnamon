from __future__ import annotations

from app.src.core.config import settings
from app.src.core.exceptions import (
    TokenBudgetExceededError,
)
from src.inferance.vllm.tokenizer import (
    count_text_tokens,
)
from app.src.schemas.meeting import (
    MeetingAnalysisRequest,
    MeetingContext,
)
from app.src.schemas.transcription import (
    TranscriptionSegment,
)


def format_meeting_evidence(
    request: MeetingAnalysisRequest,
    *,
    max_tokens: int | None = None,
) -> str:
    context = _format_meeting_metadata(request.meeting)

    transcript = format_transcript(request.transcript)

    sections = [
        context,
        "TRANSCRIPT",
        transcript,
    ]

    if request.user_notes:
        sections.extend(
            [
                "USER NOTES",
                request.user_notes.strip(),
            ]
        )

    result = "\n\n".join(section for section in sections if section)

    _ensure_context_fits(
        result,
        max_tokens=max_tokens,
    )

    return result


def format_transcript(
    segments: list[TranscriptionSegment],
) -> str:
    lines: list[str] = []

    for segment in segments:
        text = segment.text.strip()

        if not text:
            continue

        speaker = segment.speaker or "UNKNOWN_SPEAKER"

        lines.append(
            f"[segment:{segment.id}] "
            f"[{_format_time(segment.start)}"
            f"-{_format_time(segment.end)}] "
            f"[{speaker}] "
            f"{text}"
        )

    return "\n".join(lines)


def valid_segment_ids(
    segments: list[TranscriptionSegment],
) -> set[int]:
    return {segment.id for segment in segments}


def _format_meeting_metadata(
    meeting: MeetingContext,
) -> str:
    lines = [
        "MEETING",
        f"id: {meeting.meeting_id}",
    ]

    if meeting.title:
        lines.append(f"title: {meeting.title}")

    if meeting.started_at:
        lines.append(f"started_at: {meeting.started_at.isoformat()}")

    if meeting.participants:
        participants = ", ".join(participant.name for participant in meeting.participants)

        lines.append(f"participants: {participants}")

    return "\n".join(lines)


def _ensure_context_fits(
    text: str,
    *,
    max_tokens: int | None,
) -> None:
    limit = (
        max_tokens
        if max_tokens is not None
        else (settings.llm_context_limit - settings.llm_output_limit - settings.llm_safety_margin)
    )

    tokens = count_text_tokens(text)

    if tokens > limit:
        raise TokenBudgetExceededError(
            (f"Meeting transcript exceeds available context: {tokens} > {limit}."),
            details={
                "input_tokens": tokens,
                "input_limit": limit,
            },
        )


def _format_time(
    seconds: float,
) -> str:
    milliseconds = round(seconds * 1000)

    minutes, remainder = divmod(
        milliseconds,
        60_000,
    )

    seconds_value = remainder / 1000

    return f"{minutes:02d}:{seconds_value:06.3f}"
