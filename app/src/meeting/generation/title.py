from __future__ import annotations

from src.inferance.vllm.output import (
    generate_structured,
)
from app.src.meeting.transcript import (
    format_meeting_evidence,
)
from app.src.schemas.llm import (
    ChatMessage,
    MessageRole,
    StructuredLLMRequest,
)
from app.src.schemas.meeting import (
    MeetingAnalysisRequest,
    MeetingTitle,
)

_OUTPUT_TOKENS = 128


_SYSTEM_PROMPT = """
You generate concise meeting titles.

Use only the supplied meeting evidence.

Requirements:
- Describe the primary purpose or subject of the meeting.
- Prefer specific language over generic titles.
- Use approximately 3 to 10 words.
- Do not include quotation marks.
- Do not include prefixes such as "Meeting:".
""".strip()


async def generate_meeting_title(
    request: MeetingAnalysisRequest,
) -> str:
    evidence = format_meeting_evidence(
        request,
    )

    llm_request = StructuredLLMRequest(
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
        temperature=0.1,
        tools=[],
        schema_name="meeting_title",
        json_schema=(MeetingTitle.model_json_schema(by_alias=False)),
    )

    result = await generate_structured(
        llm_request,
        MeetingTitle,
    )

    return result.title.strip()
