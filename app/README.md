# Meeting AI service

Python 3.12 service for transcription, diarization, meeting analysis, embeddings,
and retrieval, with a Pub/Sub batch worker. Model imports and model loading are
lazy: importing `src.main` does not load weights, initialize GPU libraries, or
connect to PostgreSQL, GCS, Pub/Sub, or vLLM.

## Install and check

From the repository root:

```bash
pnpm install --frozen-lockfile
pnpm check:all
```

`uv` must be installed. The committed `uv.lock` covers service dependencies,
optional features, and development tools. The checks install only the base
service and development/test groups, so no model packages or weights are needed.
`pnpm check:all` builds and checks TypeScript first, then runs Ruff, strict mypy
over the Python service source, and the Python tests without database integration.

For Python-only work, `pnpm check:python` builds the shared contracts and runs
the Python checks. Cross-language tests execute the actual built TypeScript
schemas, so those packages must be built before invoking pytest directly.

To check only startup imports from this directory:

```bash
uv run --locked --no-default-groups python -c "import src.main; print('Import OK')"
```

## Run HTTP

Apply the [SQL migrations](../../packages/db/migrations/README.md) to a local
PostgreSQL database with pgvector. Copy `.env.example` to `.env` and set
`VECTOR_DATABASE_URL`. Then run from this directory:

```bash
uv run --locked --no-default-groups uvicorn src.main:app --host 127.0.0.1 --port 8000
```

The HTTP lifespan opens the vector pool and closes it on shutdown. `/health/live`
reports process liveness. `/health/ready` checks PostgreSQL and vLLM and returns
HTTP 503 when either dependency is unhealthy. Model feature routes require the
corresponding extras and model access; missing model dependencies return a
configuration error rather than breaking application imports.

`MEETING_AI_DEBUG` controls service debug mode. Unrelated host `DEBUG` values are
ignored. Internal HTTP routes require `X-Internal-API-Key` when `INTERNAL_API_KEY`
is configured. Development/test allow an absent key; staging refuses requests
without configured authentication, and production settings require a key.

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

Set `GCP_PROJECT_ID`, `PUBSUB_JOBS_SUBSCRIPTION`, `PUBSUB_RESULTS_TOPIC`, and
`JOBS_RESULT_BUCKET`, with suitable Google application credentials. The worker
uses `JOBS_DATABASE_URL` when set, otherwise `VECTOR_DATABASE_URL`.

```bash
uv run --locked --no-sync python -m src.jobs.consume
```

The worker initializes both job-state and vector pools, uses
`ai_job_executions`, renews an attempt-specific lease, and records the completed
result URI. An expired/replaced attempt cannot renew or complete the job. Loss
of the lease cancels the processing coroutine. Completion publication happens
before the database completion update, so consumers must deduplicate by `jobId`.
Terminal input failures are published and acknowledged; transient failures are
made retryable and negatively acknowledged.

Full transcript and analysis results are stored in gzip-compressed artifacts,
with separate paths for each job attempt. Vectors are persisted in PostgreSQL.
Development/test can use `JOBS_RESULT_DIRECTORY` for atomic local artifacts;
the Pub/Sub worker requires a GCS result bucket. The product Node API and result
consumer remain scaffolds: populating the product transcript/analysis tables
from completion events is a separate implementation.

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
`software-api`, audience `meeting-ai:transcription`, and required `sub`, `iat`,
`exp`, `workspaceId`, and `meetingId` claims. `sub` must match the session ID.
The product API must authorize meeting/workspace access before issuing tokens;
`src.websocket.auth.create_realtime_token` implements the signing format. No
token-issuance HTTP endpoint is implemented here. Missing authentication
configuration disables new realtime connections.

Realtime audio is mono signed little-endian PCM16 at 16 kHz. The service
buffers bounded windows and emits final chunks with increasing sequence and
time offsets; stop flushes remaining audio. This is windowed Whisper inference.

## Disposable PostgreSQL integration verification

The integration tests create their own randomly named `evaluation_check_*`
databases, apply all SQL files, and remove those databases afterward. They do
not migrate or truncate tables in the supplied administration database. The
test database user needs permission to create and drop databases.

One local setup uses the [pgvector image](https://github.com/pgvector/pgvector#docker):

```bash
docker run --detach --rm --name software-evaluation-test-db \
  -e POSTGRES_USER=evaluation_test \
  -e POSTGRES_PASSWORD=disposable_test_password \
  -e POSTGRES_DB=evaluation_test \
  -p 127.0.0.1:55439:5432 pgvector/pgvector:0.8.7-pg16

docker exec software-evaluation-test-db pg_isready -U evaluation_test

EVALUATION_TEST_DATABASE_URL=postgresql://evaluation_test:disposable_test_password@127.0.0.1:55439/evaluation_test \
  pnpm test:python:integration

docker stop software-evaluation-test-db
```

Run the pnpm command from the repository root after building the TypeScript
contracts. The example password is for this disposable container only. No
volume is mounted, and stopping the container removes its test data.

The complete pipeline check uses real migrations, job claims, vector writes,
similarity retrieval, local artifact persistence, and redelivery handling.
Inference outputs and result publication are controlled substitutes. It does
not establish real audio accuracy, GPU readiness, GCS/Pub/Sub delivery, or
deployed acceptance; those require a separately configured live environment.
