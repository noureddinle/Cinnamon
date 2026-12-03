from __future__ import annotations

from src.inferance.vllm.output import (
    generate_structured,
)
from app.src.meeting.evidence import (
    validate_segment_references,
)
from app.src.meeting.transcript import (
    format_meeting_evidence,
    valid_segment_ids,
)
from app.src.schemas.llm import (
    ChatMessage,
    MessageRole,
    StructuredLLMRequest,
)
from app.src.schemas.meeting import (
    ActionItemExtraction,
    MeetingAnalysisRequest,
)

_OUTPUT_TOKENS = 2_000


_SYSTEM_PROMPT = """
Extract concrete action items from the meeting evidence.

An action item is a future task, follow-up, commitment, or assignment.

Rules:
- Do not create tasks from general discussion.
- Do not invent assignees.
- Do not invent deadlines.
- Resolve a due date only when the transcript provides enough
  explicit information to determine it reliably.
- If an assignee is ambiguous, use null.
- If a deadline is ambiguous, use null.
- Every action item must reference the transcript segment IDs
  supporting it.
- Return an empty list when no action items exist.
""".strip()


async def extract_meeting_action_items(
    request: MeetingAnalysisRequest,
) -> ActionItemExtraction:
    evidence = format_meeting_evidence(request)

    extraction = await generate_structured(
        StructuredLLMRequest(
            messages=[
                ChatMessage(
                    role=MessageRole.SYSTEM,
                    content=_SYSTEM_PROMPT,
                ),
                ChatMessage(
                    role=MessageRole.USER,
                    content=evidence,
                ),
            ],
            max_tokens=_OUTPUT_TOKENS,
            temperature=0.0,
            tools=[],
            schema_name="meeting_action_items",
            json_schema=(ActionItemExtraction.model_json_schema(by_alias=False)),
        ),
        ActionItemExtraction,
    )

    valid_ids = valid_segment_ids(request.transcript)

    action_items = [
        item.model_copy(
            update={
                "source_segment_ids": validate_segment_references(
                    item.source_segment_ids,
                    valid_ids,
                )
            }
        )
        for item in extraction.action_items
    ]

    return extraction.model_copy(
        update={
            "action_items": action_items,
        }
    )
