from __future__ import annotations

from fastapi import APIRouter

from src.meeting.analyze import (
    analyze_meeting as run_meeting_analysis,
)
from src.meeting.enhance import (
    enhance_meeting_notes,
)
from src.schemas.meeting import (
    EnhancedNotes,
    EnhanceNotesRequest,
    MeetingAnalysisRequest,
    MeetingAnalysisResponse,
)

router = APIRouter(
    prefix="/meetings",
    tags=["Meetings"],
)


@router.post(
    "/analyze",
    response_model=(MeetingAnalysisResponse),
)
async def analyze_meeting(
    request: MeetingAnalysisRequest,
) -> MeetingAnalysisResponse:
    return await run_meeting_analysis(request)


@router.post(
    "/enhance-notes",
    response_model=EnhancedNotes,
)
async def enhance_notes(
    request: EnhanceNotesRequest,
) -> EnhancedNotes:
    return await enhance_meeting_notes(request)
