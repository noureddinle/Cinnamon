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
    DecisionExtraction,
    MeetingAnalysisRequest,
)

_OUTPUT_TOKENS = 2_000


_SYSTEM_PROMPT = """
Extract actual decisions from the meeting evidence.

A decision is something participants explicitly agreed, approved,
selected, rejected, committed to, or resolved.

Rules:
- Do not convert suggestions into decisions.
- Do not convert open questions into decisions.
- Do not infer agreement when it is not explicit.
- rationale should only be included when the meeting states it.
- owner should only be included when responsibility is explicit.
- Every decision must cite the transcript segment IDs that support it.
- If there are no decisions, return an empty list.
""".strip()


async def extract_meeting_decisions(
    request: MeetingAnalysisRequest,
) -> DecisionExtraction:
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
            schema_name="meeting_decisions",
            json_schema=(DecisionExtraction.model_json_schema(by_alias=False)),
        ),
        DecisionExtraction,
    )

    valid_ids = valid_segment_ids(request.transcript)

    decisions = [
        decision.model_copy(
            update={
                "source_segment_ids": validate_segment_references(
                    decision.source_segment_ids,
                    valid_ids,
                )
            }
        )
        for decision in extraction.decisions
    ]

    return extraction.model_copy(
        update={
            "decisions": decisions,
        }
    )
