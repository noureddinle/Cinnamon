from __future__ import annotations

import asyncio

from app.src.chunking.chunks import (
    build_transcript_chunks,
)
from app.src.core.exceptions import InvalidAudioError
from app.src.embedding.documents import (
    embed_documents,
)
from src.inferance.transcription.transcriber import (
    transcribe_file,
)
from app.src.jobs.audio import (
    materialize_audio,
)
from app.src.meeting.analyze import (
    analyze_meeting,
)
from app.src.schemas.embedding import (
    DocumentEmbeddingRequest,
    EmbeddingDocument,
)
from app.src.schemas.jobs import (
    MeetingProcessingArtifact,
    MeetingProcessingJob,
)
from app.src.schemas.meeting import (
    MeetingAnalysisRequest,
    MeetingContext,
)
from app.src.schemas.speaker import (
    SpeakerDetectionRequest,
)
from app.src.schemas.transcription import (
    TranscriptionRequest,
)
from app.src.schemas.vector import (
    SyncMeetingChunksRequest,
    VectorChunkWrite,
)
from app.src.speaker.detect import (
    detect_speaker_turns,
)
from app.src.speaker.merge import (
    merge_speakers_into_transcript,
)
from app.src.vector.sync import (
    sync_meeting_chunks,
)


async def process_meeting_job(
    job: MeetingProcessingJob,
) -> MeetingProcessingArtifact:
    async with materialize_audio(job.audio_uri) as audio_path:
        transcript = await transcribe_file(
            audio_path,
            TranscriptionRequest(
                language=job.language,
                word_timestamps=True,
                vad_enabled=True,
            ),
        )

        if not transcript.segments:
            raise InvalidAudioError("Audio contains no transcribable speech.")

        speakers = await detect_speaker_turns(
            audio_path,
            SpeakerDetectionRequest(
                num_speakers=(job.num_speakers),
                min_speakers=(job.min_speakers),
                max_speakers=(job.max_speakers),
            ),
        )

    speaker_transcript = merge_speakers_into_transcript(
        transcript,
        speakers,
    )

    chunks = await asyncio.to_thread(build_transcript_chunks, speaker_transcript)

    embedding_response = await embed_documents(
        DocumentEmbeddingRequest(
            documents=[
                EmbeddingDocument(
                    id=_chunk_id(
                        job,
                        chunk.sequence,
                    ),
                    text=chunk.text,
                )
                for chunk in chunks.chunks
            ]
        )
    )

    embeddings = {item.id: item.embedding for item in embedding_response.embeddings}

    vector_chunks = [
        VectorChunkWrite(
            chunk_id=_chunk_id(
                job,
                chunk.sequence,
            ),
            sequence=chunk.sequence,
            text=chunk.text,
            start=chunk.start,
            end=chunk.end,
            token_count=(chunk.token_count),
            speakers=chunk.speakers,
            segment_ids=(chunk.segment_ids),
            overlap_segment_ids=(chunk.overlap_segment_ids),
            embedding=embeddings[
                _chunk_id(
                    job,
                    chunk.sequence,
                )
            ],
        )
        for chunk in chunks.chunks
    ]

    sync_result = await sync_meeting_chunks(
        SyncMeetingChunksRequest(
            workspace_id=(job.workspace_id),
            meeting_id=(job.meeting_id),
            embedding_model=(embedding_response.model),
            chunks=vector_chunks,
        )
    )

    analysis = await analyze_meeting(
        MeetingAnalysisRequest(
            meeting=MeetingContext(
                meeting_id=(job.meeting_id),
                title=job.title,
                started_at=(job.started_at),
                participants=(job.participants),
            ),
            transcript=(speaker_transcript.segments),
            user_notes=(job.user_notes),
        )
    )

    return MeetingProcessingArtifact(
        job_id=job.job_id,
        workspace_id=(job.workspace_id),
        meeting_id=job.meeting_id,
        transcript=(speaker_transcript),
        analysis=analysis,
        speaker_count=(speakers.speaker_count),
        indexed_chunks=(sync_result.stored_chunks),
    )


def _chunk_id(
    job: MeetingProcessingJob,
    sequence: int,
) -> str:
    return f"{job.meeting_id}:{sequence}"
