# Audio and meeting processing

[Project overview](../README.md) · [Jobs](jobs.md) · [Vectors and RAG](vector-rag.md)

I use two audio paths: complete recordings for durable meeting processing, and
bounded PCM windows for live transcription. Both reuse the Whisper integration.

## Recorded meeting pipeline

```mermaid
sequenceDiagram
    participant Queue as PostgreSQL queue
    participant Worker as Meeting worker
    participant Audio as Audio storage
    participant Local as Python inference modules
    participant Vector as pgvector
    participant LLM as vLLM
    participant Results as Result storage

    Queue->>Worker: Claim meeting.process job
    Worker->>Audio: Download gs:// recording
    Audio-->>Worker: Temporary local audio file
    Worker->>Local: Transcribe with Whisper
    Local-->>Worker: Segments and word timestamps
    Worker->>Local: Detect speaker turns with pyannote
    Local-->>Worker: Anonymous speaker intervals
    Note over Worker,Audio: Delete downloaded temporary file after speech inference
    Worker->>Local: Align speakers, chunk transcript, embed chunks
    Worker->>Vector: Replace meeting chunks in a transaction
    par Title
        Worker->>LLM: Generate title
    and Summary
        Worker->>LLM: Generate grounded summary
    and Decisions
        Worker->>LLM: Extract decisions
    and Actions
        Worker->>LLM: Extract action items
    and Topics
        Worker->>LLM: Extract topics
    end
    LLM-->>Worker: Structured responses
    Worker->>Results: Store gzip JSON artifact for this attempt
    Worker->>Queue: Complete job with result URI
```

The ordering follows `process_meeting_job`: vectors are synchronized before
analysis. A later analysis or upload failure can therefore leave indexed chunks
from a job that has not completed. A retry runs the pipeline again.

## Audio input and temporary files

The batch worker accepts `gs://bucket/object` audio URIs. Development and test
also accept `file://` paths. Downloaded recordings are materialized into a
temporary file and removed when the audio context exits, including on errors.
A supplied local file is owned by its caller and is retained.

For HTTP uploads, `save_audio_upload` reads the multipart file in 1 MiB pieces,
enforces `MAX_AUDIO_UPLOAD_MB` (200 by default), and deletes its temporary file
after processing. Supported extensions are `.wav`, `.mp3`, `.m4a`, `.aac`,
`.flac`, `.ogg`, `.opus`, `.webm`, and `.mp4`.

Temporary-file cleanup does not delete the original object in Cloud Storage.
The infrastructure's bucket lifecycle controls stored-recording retention.

## Speech-to-text

I run faster-whisper with the configured Whisper model, defaulting to
`large-v3-turbo`. The adapter returns:

- Detected language, optional language probability, duration, and combined text.
- Segments with integer IDs, start and end times, and text.
- Optional word timestamps and probabilities.

The batch path requests word timestamps and voice activity detection. With VAD
enabled, the file adapter uses a 500 ms minimum silence duration. Language
normalization accepts aliases such as `French`, base codes such as `fr`, and
regional forms such as `fr_FR` or `en-US`. An absent language enables detection.

faster-whisper yields a generator; I consume it inside the worker thread so the
actual inference stays outside the asyncio event loop.

## Speaker diarization and alignment

pyannote identifies speaker intervals. I prefer its exclusive diarization output
when available and otherwise use its regular diarization output. Labels are
normalized by first appearance to `SPEAKER_00`, `SPEAKER_01`, and so on.

These labels identify anonymous voices within a recording. They do not establish
a person's real identity. Product participant records and user associations are
separate concepts.

For each transcript segment, `assign_speaker` selects the speaker with the
largest temporal overlap. Ties use midpoint distance. If no turn overlaps, the
nearest turn can be used when its gap is at most 0.75 seconds. Otherwise, the
speaker remains unset. The merge creates a new transcript rather than mutating
the original.

## Structured meeting understanding

`analyze_meeting` runs five independent LLM tasks with `asyncio.gather`:

| Output | Returned content | Evidence check |
| --- | --- | --- |
| Title | A short generated title | Validated title schema |
| Summary | Overview and key points | Referenced segment IDs must exist |
| Decisions | Decision, optional rationale, and optional owner | Referenced segment IDs must exist |
| Action items | Task, optional assignee, and optional due date | Referenced segment IDs must exist |
| Topics | Name and optional summary | Referenced segment IDs must exist |

I format evidence with meeting metadata, segment IDs, speaker labels, timestamps,
and optional user notes. vLLM receives a JSON Schema response format. Python
then validates the generated JSON with Pydantic and checks segment references.
Invalid references raise an error instead of disappearing silently.

The prompts ask the model to preserve uncertainty, avoid inventing owners or
deadlines, and distinguish explicit decisions from discussion. Reference
validation checks that a cited segment exists; it does not independently prove
that the segment supports the model's interpretation.

The analysis formatter rejects evidence exceeding its configured input budget.
The current implementation sends the full formatted evidence to each task;
it does not implement hierarchical summarization for arbitrarily long meetings.

## Note enhancement

`enhance_meeting_notes` takes the user's notes as the primary text and the
transcript as supporting evidence. It returns Markdown and validated source
segment IDs. Its prompt preserves the user's intent and allows supported
transcript facts to improve structure and completeness.

This function returns an enhancement. Persisting a note or creating a note
version remains a product integration responsibility.

## Live transcription

```mermaid
sequenceDiagram
    participant Client
    participant API as API relay
    participant Speech as Speech WebSocket
    participant Audio as Per-session audio worker
    participant Whisper

    Client->>API: Connect with session-bound token
    API->>Speech: Relay connection with the token
    Note over API,Speech: Each endpoint validates the token
    Client->>Speech: start message through relay
    Speech-->>Client: ready event through relay
    loop Audio capture
        Client->>Speech: Binary PCM16 frame through relay
        Speech->>Audio: Enqueue frame
        Audio->>Whisper: Transcribe buffered window when threshold reached
        Whisper-->>Audio: Text
        Audio-->>Client: transcript event through relay
    end
    Client->>Speech: stop message through relay
    Speech->>Audio: Drain queue and flush remaining audio
    Audio-->>Client: Final transcript event, if any
    Speech-->>Client: stopped event and normal close
```

Live audio is mono, signed little-endian PCM16 at 16 kHz. The default flush
threshold is 3 seconds and the supported range is 0.5–10 seconds. Each emitted
chunk has an increasing sequence number, cumulative time offsets, and
`isFinal: true`. Silent windows advance time without producing text.

This is windowed Whisper transcription. Live chunks do not include diarization
or incremental revisions. Speaker detection is a separate complete-file
operation.

The endpoint limits binary frames to 256 KiB and uses a queue of 32 frames.
Queue overflow returns `audio_backpressure` and closes with code 1013. An idle
connection times out after 60 seconds without a received frame. The process-local
session registry prevents two active connections using the same session ID in
that process.

See the [API reference](api.md) for messages, authentication, and close codes.

## Source map

- [Batch pipeline](../app/src/jobs/process.py), [audio materialization](../app/src/jobs/audio.py)
- [Whisper adapter](../app/src/inference/transcription/transcriber.py), [live session](../app/src/inference/transcription/session.py)
- [Diarization](../app/src/speaker/detect.py), [speaker assignment](../app/src/speaker/assign.py)
- [Meeting orchestration](../app/src/meeting/analyze.py), [evidence validation](../app/src/meeting/evidence.py)
- [Notes](../app/src/meeting/enhance.py), [WebSocket endpoint](../app/src/websocket/endpoint.py)
