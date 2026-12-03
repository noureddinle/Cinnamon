from __future__ import annotations

import asyncio

from app.src.meeting.action import (
    extract_meeting_action_items,
)
from app.src.meeting.decisions import (
    extract_meeting_decisions,
)
from app.src.meeting.generation.summary import (
    generate_meeting_summary,
)
from app.src.meeting.generation.title import (
    generate_meeting_title,
)
from app.src.meeting.topics import (
    extract_meeting_topics,
)
from app.src.schemas.meeting import (
    MeetingAnalysisRequest,
    MeetingAnalysisResponse,
)


async def analyze_meeting(
    request: MeetingAnalysisRequest,
) -> MeetingAnalysisResponse:
    """
    Run independent meeting-analysis tasks concurrently.

    vLLM can batch inference requests internally, making this
    preferable to five serial LLM calls.
    """

    (
        title,
        summary,
        decisions,
        action_items,
        topics,
    ) = await asyncio.gather(
        generate_meeting_title(request),
        generate_meeting_summary(request),
        extract_meeting_decisions(request),
        extract_meeting_action_items(request),
        extract_meeting_topics(request),
    )

    return MeetingAnalysisResponse(
        meeting_id=(request.meeting.meeting_id),
        title=title,
        summary=summary,
        decisions=decisions.decisions,
        action_items=(action_items.action_items),
        topics=topics.topics,
    )
