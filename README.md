# Cinnamon

**Meeting intelligence services for transcription, analysis, and grounded search.**

Cinnamon is the AI backend for a meeting product. It turns recorded or live
audio into timestamped, speaker-labelled transcripts, extracts useful meeting
information, and answers questions using transcript evidence. The repository
contains the Python services, PostgreSQL schema, and Google Cloud deployment
infrastructure.

## What it does

- Transcribes audio with Whisper and identifies speaker turns with pyannote.
- Produces meeting summaries, decisions, topics, and action items with an LLM.
- Embeds transcript chunks and stores them in PostgreSQL with pgvector for
  semantic search and retrieval-augmented answers.
- Supports realtime transcription over authenticated WebSockets.
- Runs meeting work asynchronously through a PostgreSQL-backed job queue with
  leases, retries, and attempt-specific result artifacts.
- Lets an AI agent prepare action-item proposals for a person to review. Approval
  is checked and executed in application code, with workspace permissions and an
  audit record.

## Architecture

```mermaid
flowchart LR
    Client[Product client]
    ProductAPI[Product API<br/>outside this repository]
    API[Cinnamon HTTP API<br/>Cloud Run]
    Speech[Speech service<br/>GPU VM]
    Worker[AI job worker<br/>GPU VM]
    LLM[vLLM model server<br/>GPU VM]
    DB[(Cloud SQL<br/>PostgreSQL + pgvector)]
    Storage[(Cloud Storage)]

    Client --> ProductAPI
    ProductAPI -->|internal HTTP| API
    ProductAPI -->|signed realtime token| Client
    Client <-->|WebSocket audio and transcript| API
    API -->|speech HTTP / WebSocket relay| Speech
    API --> LLM
    API --> DB
    ProductAPI -->|transactional job enqueue| DB
    DB -->|job notification and polling| Worker
    Worker --> LLM
    Worker --> DB
    Worker -->|compressed results| Storage
    Storage --> ProductAPI
```

The HTTP API handles synchronous requests and relays speech traffic to the
speech service. The speech service exposes transcription, speaker detection,
and realtime audio routes; the batch worker runs the same inference components
in its own process. It claims queued jobs using `FOR UPDATE SKIP LOCKED`, renews
a per-attempt lease, and retries transient failures. PostgreSQL stores
application records, queue state, and transcript vectors; Cloud Storage holds
audio and compressed job results.

The product-facing application and the endpoint that issues realtime tokens are
outside this repository. The product API is responsible for user authentication,
meeting access checks, and creating jobs in the same transaction as its own
state changes.

## API overview

The `/v1` routes are internal service endpoints. In production, requests require
`X-Internal-API-Key`. OpenAPI docs are available at `/docs` outside production.

| Route | Purpose |
| --- | --- |
| `GET /health/live` | Process liveness |
| `GET /health/ready` | PostgreSQL and vLLM readiness |
| `POST /v1/stt/transcribe` | Transcribe an uploaded audio file |
| `POST /v1/speakers/detect` | Detect speaker turns in audio |
| `POST /v1/meetings/analyze` | Generate structured meeting analysis |
| `POST /v1/meetings/enhance-notes` | Improve meeting notes |
| `POST /v1/rag/answer` | Answer a question from retrieved meeting context |
| `POST /v1/agent/runs` | Run the meeting assistant and create proposals |
| `GET /v1/agent/proposals/{proposalId}` | Read a workspace proposal |
| `POST /v1/agent/proposals/{proposalId}/approve` | Approve and execute a proposal |
| `POST /v1/agent/proposals/{proposalId}/reject` | Reject a proposal |
| `WS /ws/transcription/{sessionId}?token=...` | Stream realtime audio and transcript events |

The API uses camelCase JSON and WebSocket fields. Audio uploads use multipart
form data. See the [service guide](app/README.md) for request details,
configuration, authentication, and realtime message behavior.

## Technology

- **Python 3.12**, FastAPI, Pydantic, and `uv`
- **Whisper** via faster-whisper for speech-to-text
- **pyannote.audio** for speaker diarization
- **vLLM** for OpenAI-compatible LLM serving
- **Sentence Transformers** with BGE-M3 embeddings
- **PostgreSQL 16 and pgvector** for application data, job coordination, and
  vector search
- **Google Cloud**: Cloud Run, Cloud SQL, Compute Engine GPU VM, Cloud Storage,
  Secret Manager, Artifact Registry, and Cloud Build
- **Terraform** and Docker Compose for infrastructure and service definitions

## Run locally

### Requirements

- Python 3.12 and [`uv`](https://docs.astral.sh/uv/)
- Docker, for the local PostgreSQL instance
- A vLLM endpoint and model access for LLM-backed features
- Optional model access and GPU support for local speech inference

Start PostgreSQL with pgvector from the repository root:

```bash
docker compose -f docker/compose/postgres.yml up -d
```

Install the service dependencies, configure the local environment, apply the
schema, and start the API:

```bash
cd app
cp .env.example .env
uv sync --locked --no-default-groups
uv run python -m src.migrate
uv run uvicorn src.main:app --host 127.0.0.1 --port 8000
```

The example environment targets local PostgreSQL and a vLLM server at
`http://localhost:8100/v1`. The API can start without model weights, but
inference routes need their configured model services and optional dependencies.
`/health/ready` reports unhealthy until PostgreSQL and vLLM are reachable.

For the locked local checks, run from `app/`:

```bash
uv sync --locked --group test
uv run ruff check src tests
uv run mypy
uv run pytest
```

PostgreSQL integration tests are skipped unless
`CINNAMON_TEST_DATABASE_URL` is set. The service guide documents the disposable
database setup used to run them.

## Repository map

| Path | Contents |
| --- | --- |
| `app/src/api/` | HTTP routes, health checks, and speech forwarding |
| `app/src/speech.py` | Speech-only FastAPI service |
| `app/src/inference/` | Whisper and vLLM clients and response handling |
| `app/src/meeting/` | Meeting analysis, evidence, topics, decisions, and actions |
| `app/src/rag/` and `app/src/embedding/` | Transcript retrieval and embeddings |
| `app/src/jobs/` | PostgreSQL queue, worker, retries, and result artifacts |
| `app/src/agent/` | Tool-using meeting assistant and proposal workflow |
| `migrations/` | Ordered PostgreSQL and pgvector schema migrations |
| `docker/` | API, speech, worker, migration images, and Compose definitions |
| `terraform/` | Google Cloud foundation and development environment |
| `cloudbuild.yaml` | Image build, migration, and service deployment pipeline |

## Documentation

- [Python service guide](app/README.md): feature dependencies, configuration,
  worker operation, realtime contracts, and local verification
- [Database migration guide](migrations/README.md): schema rules, migration
  runner, and migration order
- [Development Terraform environment](terraform/envs/dev/): infrastructure
  inputs, outputs, and deployment resources
- [Environment template](app/.env.example): local service settings

## Scope and validation

The integration suite exercises the real SQL migrations, queue claims, vector
writes, retrieval, and local artifact persistence. Inference outputs in those
pipeline checks are controlled substitutes; passing them does not establish
real-world transcription quality, GPU capacity, cloud delivery, or deployed
service acceptance. Those require validation in an appropriately configured
environment.
