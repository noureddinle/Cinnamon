from __future__ import annotations

from app.src.schemas.speaker import (
    SpeakerDetectionResponse,
)
from app.src.schemas.transcription import (
    TranscriptionResponse,
    TranscriptionSegment,
)
from app.src.speaker.assign import (
    assign_speaker,
)


def merge_speakers_into_transcript(
    transcript: TranscriptionResponse,
    speakers: SpeakerDetectionResponse,
) -> TranscriptionResponse:
    """
    Attach anonymous speaker labels to STT segments.

    The original transcript is not mutated.
    """

    if not transcript.segments:
        return transcript

    if not speakers.turns:
        return transcript

    merged_segments = [
        _assign_segment(
            segment=segment,
            speakers=speakers,
        )
        for segment in transcript.segments
    ]

    return transcript.model_copy(
        update={
            "segments": merged_segments,
        }
    )


def _assign_segment(
    *,
    segment: TranscriptionSegment,
    speakers: SpeakerDetectionResponse,
) -> TranscriptionSegment:
    speaker = assign_speaker(
        start=segment.start,
        end=segment.end,
        turns=speakers.turns,
    )

    return segment.model_copy(
        update={
            "speaker": speaker,
        }
    )
