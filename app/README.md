# Cinnamon Python application

I built the Python application around transcription, diarization, meeting
analysis, embeddings, retrieval, and a PostgreSQL-backed job worker. This guide
is the quickstart for working from `app/`.

For the full project story and diagrams, start with the
[project overview](../README.md). The implementation guides cover
[architecture](../docs/architecture.md), [audio processing](../docs/processing.md),
[jobs](../docs/jobs.md), [vectors and RAG](../docs/vector-rag.md),
[the agent](../docs/agents.md), [API contracts](../docs/api.md),
[configuration](../docs/configuration.md), and [operations](../docs/operations.md).

Model imports and model loading are lazy: importing `src.main` does not load
weights, initialize GPU libraries, or connect to PostgreSQL, GCS, or vLLM.

## Install and check

From this directory:

```bash
uv sync --locked --group test
uv run ruff check src tests
uv run mypy
uv run pytest
```

`uv` must be installed. The committed `uv.lock` covers service dependencies,
optional features, and development tools. These checks install only the base
service and development/test groups, so no model packages or weights are needed.
Tests that need PostgreSQL are skipped unless `CINNAMON_TEST_DATABASE_URL` is set.

To check only startup imports from this directory:

```bash
uv run --locked --no-default-groups python -c "import src.main; print('Import OK')"
```

## Run HTTP

Copy `.env.example` to `.env` and set `VECTOR_DATABASE_URL` to a local
PostgreSQL database with pgvector. Apply the
[SQL migrations](../migrations/README.md), then start the API, from this directory:

```bash
uv run --locked --no-default-groups python -m src.migrate
uv run --locked --no-default-groups uvicorn src.main:app --host 127.0.0.1 --port 8000
```

The HTTP lifespan opens the vector pool and closes it on shutdown. `/health/live`
reports process liveness. `/health/ready` checks PostgreSQL and vLLM and returns
HTTP 503 when either dependency is unhealthy. Model feature routes require the
corresponding extras and model access; missing model dependencies return a
configuration error rather than breaking application imports.

`CINNAMON_DEBUG` controls service debug mode. Unrelated host `DEBUG` values are
ignored. Internal HTTP routes require `X-Internal-API-Key` when `INTERNAL_API_KEY`
is configured. Development/test allow an absent key; staging refuses requests
without configured authentication, and production settings require a key.

## Speech service

Speech models run in the speech service (`src.speech:app`, port 8090 on the GPU
VM): `/v1/stt/transcribe`, `/v1/speakers/detect`, and the realtime WebSocket.
When the API has `SPEECH_URL` set, it forwards those HTTP requests unchanged and
adds its configured internal key; the speech service authenticates the HTTP
request again. For realtime sessions, both endpoints check the signed session
token. WebSockets do not use the HTTP key dependency. Without `SPEECH_URL`, the
API runs the speech models in-process, which needs the `asr` and `speakers` extras.

```bash
uv run --locked --no-sync uvicorn src.speech:app --host 127.0.0.1 --port 8090
```

## Enable inference and the worker

Install the required feature profile from this directory:

```bash
uv sync --locked --no-default-groups --extra asr --extra speakers --extra embeddings --extra llm --extra gcp
```

ASR uses faster-whisper; `speakers` installs pyannote.audio; embeddings use
Sentence Transformers. The LLM extra supplies local tokenizer tooling; vLLM
serving remains a separate service configured by `LLM_BASE_URL`. Accept the
required model licenses and configure `HUGGINGFACE_TOKEN` before accessing gated
models. For CPU transcription, set `WHISPER_DEVICE=cpu` and
`WHISPER_COMPUTE_TYPE=int8`.

Set `GCP_PROJECT_ID` and `JOBS_RESULT_BUCKET`, with suitable Google application
credentials. The worker uses `JOBS_DATABASE_URL` when set, otherwise
`VECTOR_DATABASE_URL`.

```bash
uv run --locked --no-sync python -m src.jobs.worker
```

`ai_job_executions` is the job queue. Producers insert jobs with
`src.jobs.queue.enqueue_job` inside their own transaction. The worker wakes on
`NOTIFY ai_jobs` and polls every `JOBS_POLL_SECONDS`, claims jobs with
`FOR UPDATE SKIP LOCKED`, and renews an attempt-specific lease. Expired leases
cannot renew; replaced attempts cannot complete the job. Completion checks the
current attempt and running status rather than the expiry timestamp itself.
Loss of the lease cancels the processing task. Transient failures are re-queued
with exponential backoff until `max_attempts`; other failures mark the job
`failed`. Completed and failed jobs
send `NOTIFY ai_job_results` with the job, workspace, and meeting IDs. On
shutdown, running jobs get `JOBS_SHUTDOWN_SECONDS` and are then released without
counting the attempt.

Full transcript and analysis results are stored in gzip-compressed artifacts,
with separate paths for each job attempt. Vectors are persisted in PostgreSQL.
Development/test can use `JOBS_RESULT_DIRECTORY` for atomic local artifacts;
the worker otherwise requires a GCS result bucket. Enqueuing jobs and populating
the product transcript/analysis tables from completed jobs belong to the product
API, which is not part of this repository.

## Wire contracts and realtime audio

Python attributes use snake_case. JSON and WebSocket messages use camelCase
through [Pydantic aliases](https://pydantic.dev/docs/validation/latest/concepts/alias/).
Internal Python construction also accepts snake_case. Unknown model fields
remain forbidden. Multipart options use `wordTimestamps`, `vadEnabled`,
`numSpeakers`, `minSpeakers`, and `maxSpeakers`. Job identity, schema version,
and request timestamp are required; parsing never invents a new job ID.

LLM-provider payloads retain their explicitly defined provider field names.
Structured generation schemas use snake_case to match the existing prompts;
the validated responses are serialized as camelCase at product boundaries.

WebSocket clients connect to `/ws/transcription/{sessionId}?token=...`. Tokens
use HS256 with `REALTIME_TOKEN_SECRET` (at least 32 random characters), issuer
`cinnamon-api`, audience `cinnamon:transcription`, and required `sub`, `iat`,
`exp`, `workspaceId`, and `meetingId` claims. `sub` must match the session ID.
The product API must authorize meeting/workspace access before issuing tokens;
`src.websocket.auth.create_realtime_token` implements the signing format. No
token-issuance HTTP endpoint is implemented here. Missing authentication
configuration disables new realtime connections.

Realtime audio is mono signed little-endian PCM16 at 16 kHz. The service
buffers bounded windows and emits final chunks with increasing sequence and
time offsets; stop flushes remaining audio. This is windowed Whisper inference.

## Disposable PostgreSQL integration verification

The integration tests create their own randomly named `cinnamon_check_*` and `cinnamon_queue_*`
databases, apply all SQL files, and remove those databases afterward. They do
not migrate or truncate tables in the supplied administration database. The
test database user needs permission to create and drop databases.

One local setup uses the [pgvector image](https://github.com/pgvector/pgvector#docker):

```bash
docker run --detach --rm --name cinnamon-test-db \
  -e POSTGRES_USER=cinnamon_test \
  -e POSTGRES_PASSWORD=disposable_test_password \
  -e POSTGRES_DB=cinnamon_test \
  -p 127.0.0.1:55439:5432 pgvector/pgvector:0.8.7-pg16

docker exec cinnamon-test-db pg_isready -U cinnamon_test

CINNAMON_TEST_DATABASE_URL=postgresql://cinnamon_test:disposable_test_password@127.0.0.1:55439/cinnamon_test \
  uv run pytest

docker stop cinnamon-test-db
```

Run `uv run pytest` from this directory. The example password is for this
disposable container only. No volume is mounted, and stopping the container
removes its test data.

The complete pipeline check uses real migrations, job claims, vector writes,
similarity retrieval, local artifact persistence, and no reprocessing of
completed jobs. Inference outputs are controlled substitutes. It does not
establish real audio accuracy, GPU readiness, GCS delivery, or
deployed acceptance; those require a separately configured live environment.
