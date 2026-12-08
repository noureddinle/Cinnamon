# Jobs and reliability

[Project overview](../README.md) · [Processing](processing.md) · [Data model](data-model.md)

I use PostgreSQL as a durable queue so a product state change and its processing
job can commit together. The queue is the `ai_job_executions` table. Its active
job contract is `meeting.process`.

## Job contract

This illustrative payload uses the same camelCase fields as the wire contract:

```json
{
  "schemaVersion": 1,
  "type": "meeting.process",
  "jobId": "11111111-1111-4111-8111-111111111111",
  "workspaceId": "22222222-2222-4222-8222-222222222222",
  "meetingId": "33333333-3333-4333-8333-333333333333",
  "audioUri": "gs://example-audio/meetings/launch.wav",
  "title": "Launch planning",
  "startedAt": "2026-12-08T10:00:00Z",
  "participants": [{"name": "Alex"}],
  "userNotes": "Confirm the launch checklist.",
  "language": "en",
  "numSpeakers": 2,
  "requestedAt": "2026-12-08T11:00:00Z"
}
```

`schemaVersion`, job identity, workspace and meeting identity, `audioUri`, and
`requestedAt` are required. Parsing never generates a replacement job ID. Optional
fields include title, start time, participants, notes, language, and speaker-count
hints. Referenced workspace and meeting records must already exist.

## Transactional enqueueing

`enqueue_job` receives the caller's connection. The caller owns the transaction:

```python
import asyncpg

from src.jobs.queue import enqueue_job
from src.schemas.jobs import MeetingProcessingJob


async def queue_meeting(
    connection: asyncpg.Connection,
    job: MeetingProcessingJob,
) -> bool:
    async with connection.transaction():
        # Product state changes can use this connection and transaction too.
        return await enqueue_job(connection, job)
```

The insert uses `ON CONFLICT (job_id) DO NOTHING`. Reusing an existing job ID
returns `False`, including when the existing job is already completed. A new
processing request needs a new job ID.

Database triggers notify the `ai_jobs` channel when jobs become queued. The
worker also polls, because a notification is a wake-up signal and the table is
the durable source of truth. The external product API supplies the actual
enqueueing integration; the Cinnamon HTTP API has no enqueue route.

## State transitions

```mermaid
stateDiagram-v2
    [*] --> queued: Commit job
    queued --> running: Claim due job and increment attempt
    running --> completed: Store artifact and complete current attempt
    running --> queued: Retryable failure with backoff
    running --> queued: Graceful release without counting attempt
    running --> running: Reclaim expired lease with a new attempt
    running --> failed: Invalid payload or permanent failure
    running --> failed: Attempt limit reached
    completed --> [*]
    failed --> [*]
```

The SQL states are `queued`, `running`, `completed`, and `failed`. Retry is
represented by a queued job with a future `run_after`; there is no separate
`retryable` database state.

## Claims, leases, and attempt ownership

The claim query finds a due queued job or a running job with an expired lease.
It uses a CTE with `FOR UPDATE SKIP LOCKED`, then updates the selected row in
the same statement. A claim increments `attempt_count` and establishes a lease.

```mermaid
sequenceDiagram
    participant A as Worker A
    participant DB as PostgreSQL
    participant B as Worker B

    A->>DB: Claim job
    DB-->>A: Attempt 1 + lease
    A->>DB: Renew attempt 1 while lease is valid
    Note over A,DB: Worker A stops renewing and its lease expires
    B->>DB: Claim expired running job
    DB-->>B: Attempt 2 + new lease
    A->>DB: Try to complete attempt 1
    DB-->>A: Rejected because current attempt is 2
    B->>DB: Complete attempt 2 with result URI
    DB-->>B: Completed
```

Renewal requires a matching attempt, `running` status, and an unexpired lease.
Completion, retry, and failure updates require the matching attempt and running
status. Once a replacement attempt is claimed, the previous one cannot update
the queue outcome. Completion itself does not include an expiry predicate, so
lease expiry alone is not an absolute completion barrier before reclamation.

The worker runs a heartbeat alongside processing. Loss of the lease cancels
the processing task. A synchronous model call already executing in a thread
may continue until it returns; cancellation is cooperative.

## Retry behavior

The default retry delay is:

```text
min(30 × 2^(attempt - 1), 900) seconds
```

There is no retry jitter in the current implementation. Jobs default to five
attempts. The claim path also enforces that limit, covering workers that repeatedly
crash before they can record a failure.

| Failure | Behavior |
| --- | --- |
| Invalid JSON or unsupported job payload | Mark failed during claim |
| Invalid or oversized audio | Fail without retry |
| Missing configuration or token-budget overflow | Fail without retry |
| LLM timeout, LLM unavailability, search unavailability | Retry until the attempt limit |
| Other processing or integration exceptions | Retry by default until the attempt limit |
| Failure to record an outcome | Leave recovery to lease expiry and the next claim |

The final error code and a message limited to 2,000 characters are stored on the
job row. A failed row serves as the queue's terminal failure record; there is
no separate dead-letter service or retry-management endpoint here.

## Result artifacts and notifications

After processing, the worker serializes `MeetingProcessingArtifact` as camelCase
JSON and compresses it with gzip. The artifact contains job/workspace/meeting
IDs, the speaker-labeled transcript, structured analysis, speaker count, indexed
chunk count, and completion time.

```text
gs://<result-bucket>/meeting-jobs/<workspace-id>/<meeting-id>/<job-id>/result-<attempt>.json.gz
```

Per-attempt paths prevent one attempt from overwriting another attempt's file.
The queue row points to the artifact accepted by the completion update. Local
development/test storage uses the same object layout and atomic file replacement,
returning a `file://` URI.

On a transition to `completed` or `failed`, the database emits `ai_job_results`
with `jobId`, `workspaceId`, `meetingId`, and `status`. The notification does not
contain the full transcript or the result URI. A consumer reads the durable job
row and then the artifact. Result event models also exist in `schemas/jobs.py`,
but this notification trigger is the worker's active delivery mechanism.

## Shutdown and processing guarantees

On SIGTERM or SIGINT, the worker stops claiming new work and waits up to
`JOBS_SHUTDOWN_SECONDS` for running jobs. It cancels remaining tasks and releases
their jobs to `queued` without counting the interrupted attempt.

I treat this pipeline as at-least-once processing. Duplicate execution remains
possible after crashes or lease loss. Stable chunk IDs and upserts help repeat
the same indexing operation, while attempt checks protect queue outcomes.
Vector writes are not fenced by job attempt and are not atomic with artifact
upload or queue completion. Concurrent jobs for the same meeting need product
coordination; the queue does not enforce one job per meeting.

The worker does not populate product transcript versions or analysis tables from
its artifact. The external product consumer owns that persistence step.

## Source map

- [Queue operations](../app/src/jobs/queue.py), [worker lifecycle](../app/src/jobs/worker.py)
- [Failure classification](../app/src/jobs/failure.py), [result storage](../app/src/jobs/result.py)
- [Contracts](../app/src/schemas/jobs.py), [queue SQL and triggers](../migrations/022_ai_job_executions.sql)
- [Queue integration tests](../app/tests/test_job_queue.py), [worker failure tests](../app/tests/test_worker_failures.py)
