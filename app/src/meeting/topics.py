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
    MeetingAnalysisRequest,
    TopicExtraction,
)

_OUTPUT_TOKENS = 1_500


_SYSTEM_PROMPT = """
Identify the major topics discussed in the meeting.

Rules:
- Group closely related discussion under one topic.
- Avoid creating a separate topic for every sentence.
- Use short and descriptive topic names.
- Summaries must only contain information supported by the transcript.
- Every topic must reference relevant transcript segment IDs.
- Order topics approximately by their importance in the meeting.
""".strip()


async def extract_meeting_topics(
    request: MeetingAnalysisRequest,
) -> TopicExtraction:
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
            temperature=0.1,
            tools=[],
            schema_name="meeting_topics",
            json_schema=(TopicExtraction.model_json_schema(by_alias=False)),
        ),
        TopicExtraction,
    )

    valid_ids = valid_segment_ids(request.transcript)

    topics = [
        topic.model_copy(
            update={
                "source_segment_ids": validate_segment_references(
                    topic.source_segment_ids,
                    valid_ids,
                )
            }
        )
        for topic in extraction.topics
    ]

    return extraction.model_copy(
        update={
            "topics": topics,
        }
    )
