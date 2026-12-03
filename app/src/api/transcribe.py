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
from src.inferance.transcription.transcriber import (
    transcribe_file,
)
from app.src.schemas.transcription import (
    TranscriptionRequest,
    TranscriptionResponse,
)

router = APIRouter(
    prefix="/stt",
    tags=["STT"],
)


@router.post(
    "/transcribe",
    response_model=TranscriptionResponse,
)
async def transcribe_audio(
    audio: Annotated[
        UploadFile,
        File(description=("Audio file to transcribe.")),
    ],
    language: Annotated[
        str | None,
        Form(),
    ] = None,
    word_timestamps: Annotated[
        bool,
        Form(alias="wordTimestamps"),
    ] = True,
    vad_enabled: Annotated[
        bool,
        Form(alias="vadEnabled"),
    ] = True,
) -> TranscriptionResponse:
    request = TranscriptionRequest(
        language=language,
        word_timestamps=(word_timestamps),
        vad_enabled=vad_enabled,
    )

    async with save_audio_upload(audio) as audio_path:
        return await transcribe_file(
            audio_path,
            request,
        )
