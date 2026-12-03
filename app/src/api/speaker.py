from __future__ import annotations

from typing import Annotated

from fastapi import (
    APIRouter,
    File,
    Form,
    UploadFile,
)

from app.src.api.audio import (
    save_audio_upload,
)
from app.src.schemas.speaker import (
    SpeakerDetectionRequest,
    SpeakerDetectionResponse,
)
from app.src.speaker.detect import (
    detect_speaker_turns,
)

router = APIRouter(
    prefix="/speakers",
    tags=["Speakers"],
)


@router.post(
    "/detect",
    response_model=(SpeakerDetectionResponse),
)
async def detect_speakers(
    audio: Annotated[
        UploadFile,
        File(description=("Audio file for speaker detection.")),
    ],
    num_speakers: Annotated[
        int | None,
        Form(alias="numSpeakers"),
    ] = None,
    min_speakers: Annotated[
        int | None,
        Form(alias="minSpeakers"),
    ] = None,
    max_speakers: Annotated[
        int | None,
        Form(alias="maxSpeakers"),
    ] = None,
) -> SpeakerDetectionResponse:
    request = SpeakerDetectionRequest(
        num_speakers=(num_speakers),
        min_speakers=(min_speakers),
        max_speakers=(max_speakers),
    )

    async with save_audio_upload(audio) as audio_path:
        return await detect_speaker_turns(
            audio_path,
            request,
        )
