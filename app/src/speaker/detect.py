from __future__ import annotations

import asyncio
from pathlib import Path
from threading import Lock

from app.src.core.exceptions import InvalidAudioError
from app.src.schemas.speaker import (
    SpeakerDetectionRequest,
    SpeakerDetectionResponse,
    SpeakerTurn,
)
from app.src.speaker.model import (
    get_speaker_pipeline,
)

_inference_lock = Lock()


async def detect_speaker_turns(
    audio_path: str | Path,
    request: SpeakerDetectionRequest | None = None,
) -> SpeakerDetectionResponse:
    """
    Detect anonymous speakers in a completed audio file.

    Speaker labels are normalized in order of first appearance:

        SPEAKER_00
        SPEAKER_01
        SPEAKER_02
        ...

    The original pyannote cluster names never leak into
    the rest of the application.
    """

    path = _validate_audio_path(audio_path)

    options = request or SpeakerDetectionRequest()

    return await asyncio.to_thread(
        _detect_sync,
        path,
        options,
    )


def _detect_sync(
    audio_path: Path,
    request: SpeakerDetectionRequest,
) -> SpeakerDetectionResponse:
    pipeline = get_speaker_pipeline()

    inference_options: dict[str, int] = {}

    if request.num_speakers is not None:
        inference_options["num_speakers"] = request.num_speakers

    if request.min_speakers is not None:
        inference_options["min_speakers"] = request.min_speakers

    if request.max_speakers is not None:
        inference_options["max_speakers"] = request.max_speakers

    # A single model instance is shared per process.
    # Serializing GPU inference avoids accidental concurrent
    # access and uncontrolled VRAM growth.
    with _inference_lock:
        output = pipeline(
            str(audio_path),
            **inference_options,
        )

    annotation = getattr(
        output,
        "exclusive_speaker_diarization",
        None,
    )

    if annotation is None:
        annotation = getattr(
            output,
            "speaker_diarization",
            None,
        )

    if annotation is None:
        return SpeakerDetectionResponse(
            speaker_count=0,
            turns=[],
        )

    raw_turns: list[tuple[float, float, str]] = []

    for segment, _, speaker in annotation.itertracks(yield_label=True):
        start = float(segment.start)
        end = float(segment.end)

        if end <= start:
            continue

        raw_turns.append(
            (
                start,
                end,
                str(speaker),
            )
        )

    raw_turns.sort(
        key=lambda item: (
            item[0],
            item[1],
        )
    )

    labels = _normalize_labels(raw_turns)

    turns = [
        SpeakerTurn(
            speaker=labels[speaker],
            start=start,
            end=end,
        )
        for start, end, speaker in raw_turns
    ]

    return SpeakerDetectionResponse(
        speaker_count=len(set(labels.values())),
        turns=turns,
    )


def _normalize_labels(
    turns: list[tuple[float, float, str]],
) -> dict[str, str]:
    """
    Create deterministic labels based on first appearance.
    """

    labels: dict[str, str] = {}

    for _, _, raw_speaker in turns:
        if raw_speaker in labels:
            continue

        labels[raw_speaker] = f"SPEAKER_{len(labels):02d}"

    return labels


def _validate_audio_path(
    audio_path: str | Path,
) -> Path:
    path = Path(audio_path)

    if not path.exists():
        raise InvalidAudioError(f"Audio file does not exist: {path}")

    if not path.is_file():
        raise InvalidAudioError("Speaker detection input must be a file.")

    if path.stat().st_size <= 0:
        raise InvalidAudioError("Audio file is empty.")

    return path
