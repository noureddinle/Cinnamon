from __future__ import annotations

from src.inferance.vllm.output import (
    generate_structured,
)
from app.src.meeting.evidence import (
    validate_segment_references,
)
from app.src.meeting.transcript import (
    format_transcript,
    valid_segment_ids,
)
from app.src.schemas.llm import (
    ChatMessage,
    MessageRole,
    StructuredLLMRequest,
)
from app.src.schemas.meeting import (
    EnhancedNotes,
    EnhanceNotesRequest,
)

_OUTPUT_TOKENS = 3_000


_SYSTEM_PROMPT = """
Enhance the user's meeting notes using the transcript as supporting evidence.

The user's notes are primary:
- Preserve their intent and important wording.
- Improve structure, clarity, grammar, and completeness.
- Add useful facts from the transcript when they clearly support the notes.
- Never introduce unsupported facts.
- Do not erase important points merely because they are absent from
  the transcript if they were explicitly written by the user.
- Use concise professional Markdown.
- Do not include a generic introduction.
- source_segment_ids should reference transcript evidence actually used.
""".strip()


async def enhance_meeting_notes(
    request: EnhanceNotesRequest,
) -> EnhancedNotes:
    transcript = format_transcript(request.transcript)

    user_content = (
        "USER NOTES\n"
        "----------\n"
        f"{request.user_notes.strip()}\n\n"
        "TRANSCRIPT EVIDENCE\n"
        "-------------------\n"
        f"{transcript}"
    )

    result = await generate_structured(
        StructuredLLMRequest(
            messages=[
                ChatMessage(
                    role=MessageRole.SYSTEM,
                    content=_SYSTEM_PROMPT,
                ),
                ChatMessage(
                    role=MessageRole.USER,
                    content=user_content,
                ),
            ],
            max_tokens=_OUTPUT_TOKENS,
            temperature=0.2,
            tools=[],
            schema_name="enhanced_notes",
            json_schema=(EnhancedNotes.model_json_schema(by_alias=False)),
        ),
        EnhancedNotes,
    )

    valid_ids = valid_segment_ids(request.transcript)

    references = validate_segment_references(
        result.source_segment_ids,
        valid_ids,
    )

    return result.model_copy(
        update={
            "source_segment_ids": references,
        }
    )
