# Cinnamon

**A meeting intelligence backend that turns conversations into searchable knowledge and reviewable follow-up actions.**

I built Cinnamon to connect the entire meeting workflow: transcribing audio,
identifying speaker turns, extracting useful information, finding evidence across
meetings, and helping people act on it. My focus is the system around the models:
clear contracts, reliable background processing, traceable answers, workspace
boundaries, and explicit approval before an assistant changes product data.

This repository contains the Python application, database migrations, containers,
and Google Cloud infrastructure. The product frontend and product-facing API are
separate integration points.

## What I built

| Capability | Implementation |
| --- | --- |
| Recorded audio transcription | faster-whisper, timestamped segments, optional word timestamps, and voice activity detection |
| Speaker diarization | pyannote speaker turns, anonymous labels, and timestamp-based transcript alignment |
| Live transcription | Authenticated WebSockets, bounded audio queues, and sequential Whisper windows |
| Meeting understanding | Concurrent generation of a title, summary, decisions, action items, and topics |
| Note enhancement | Structured Markdown generation grounded in the transcript and the user's notes |
| Semantic retrieval | Speaker-aware transcript chunks, BGE-M3 embeddings, and pgvector cosine search |
| Grounded question answering | Retrieval-augmented generation with timestamped sources and validated citation IDs |
| Meeting assistant | A LangGraph tool loop for meeting search, open tasks, public web search, and action-item proposals |
| Approval workflow | Workspace permissions, proposal deduplication, transactional execution, and audit records |
| Background jobs | A PostgreSQL queue with transactional enqueueing, leases, retries, and compressed result artifacts |
| Cloud deployment | Terraform, Cloud Run, a private GPU VM, Cloud SQL, Cloud Storage, and Cloud Build |

## How the system fits together

```mermaid
flowchart TB
    Client["Product client"]
    Product["Product API · external integration"]

    subgraph Python["Cinnamon Python application"]
        API["HTTP API + WebSocket relay"]
        Speech["Speech service"]
        Worker["Meeting job worker"]
    end

    LLM["vLLM model server"]
    DB[("PostgreSQL + pgvector")]
    Audio[("Audio storage")]
    Results[("Result artifacts")]
    Web["Tavily public web search"]

    Client --> Product
    Product -->|"internal requests"| API
    Product -->|"authorized session token"| Client
    Client <-->|"live audio + transcript events"| API
    API <-->|"speech HTTP + WebSocket traffic"| Speech
    API -->|"analysis, RAG, agent"| LLM
    API -->|"retrieval + proposals"| DB
    API -->|"agent web tool"| Web
    Product -->|"audio upload integration"| Audio
    Product -->|"transactional job enqueue"| DB
    DB -->|"claim + notify + poll"| Worker
    Audio -->|"download recording"| Worker
    Worker -->|"structured analysis"| LLM
    Worker -->|"vectors + job state"| DB
    Worker -->|"compressed JSON"| Results
    Results -->|"consume completed result"| Product
```

I separate request handling from expensive inference. The API can forward speech
traffic to the speech service, while the worker runs transcription, diarization,
and embedding directly in its own process. Both use the same Python modules.
vLLM serves the language model over an OpenAI-compatible HTTP interface.

PostgreSQL has three roles: relational product storage, durable job coordination,
and vector retrieval. Audio and complete job results live in object storage.

## From recording to meeting knowledge

```mermaid
flowchart LR
    A["Recorded audio"] --> B["Whisper transcript"]
    B --> C["pyannote speaker turns"]
    C --> D["Speaker-labeled transcript"]
    D --> E["Bounded chunks + overlap"]
    E --> F["BGE-M3 embeddings"]
    F --> G[("pgvector index")]
    G --> H["Structured meeting analysis"]
    H --> I["Compressed result artifact"]
    G -.-> J["Semantic retrieval + RAG"]
```

The worker keeps segment IDs, timestamps, speaker labels, and chunk provenance
through the pipeline. Summaries, decisions, topics, and action items can refer
back to transcript segments. Question answering returns the retrieved sources
used by the answer, including their meeting and time range.

The pipeline diagram shows execution order. Meeting analysis reads the
speaker-labeled transcript; semantic retrieval reads the indexed chunks.

For example, a question such as *“What did we agree about the launch date?”*
becomes a semantic query over meeting chunks. Relevant excerpts become labeled
sources such as `[S1]`; the model returns an answer and source IDs, and Python
rejects IDs that were never supplied. This validates source identity; the
quality of the answer still depends on the recording, retrieval, and model.

## An assistant with an approval boundary

I use LangGraph for the assistant's model-and-tool loop. It can search meeting
evidence, list open action items, look up general public information, and draft
follow-up tasks. Its only product mutation tool creates a pending proposal.

```mermaid
flowchart LR
    Request["User request"] --> Agent["Agent + scoped tools"]
    Agent --> Proposal["Pending action-item proposal"]
    Proposal --> Review{"Person reviews"}
    Review -->|"approve"| Checks["Recheck role, expiry, and meeting analysis"]
    Checks --> Commit["Create task + update proposal + audit in one transaction"]
    Review -->|"reject"| Reject["Record rejection + audit"]
```

Approval runs in application code without calling the model. A row lock and the
stored execution result make repeated approval return the existing action item.

## Engineering choices

- **Keep the API responsive.** Blocking model work runs in threads; long meeting
  processing runs in a separate worker with configurable concurrency.
- **Make retries explicit.** Workers claim jobs with `FOR UPDATE SKIP LOCKED`,
  refresh leases, and use attempt numbers to reject results from replaced attempts.
- **Preserve evidence.** Transcript segments, chunks, extracted references, and
  RAG sources retain the information needed to inspect an answer.
- **Bound model inputs.** Chunking uses the embedding tokenizer; RAG uses the LLM
  tokenizer and reserves room for generation and a safety margin.
- **Keep contracts consistent.** Pydantic validates requests and responses;
  Python uses snake_case while product JSON uses camelCase.
- **Separate cloud responsibilities.** Terraform owns infrastructure. Cloud Build
  builds application images, runs migrations, and updates the services.

## Technology

| Area | Stack |
| --- | --- |
| Application | Python 3.12, FastAPI, Pydantic, asyncio, HTTPX, uv |
| Speech | faster-whisper / CTranslate2, pyannote.audio |
| Language models | vLLM, configurable model ID, Transformers tokenizers |
| Agents | LangGraph, LangChain, LangChain OpenAI adapter |
| Retrieval | Sentence Transformers, BGE-M3, NumPy, PostgreSQL 16, pgvector |
| Persistence | asyncpg, SQL migrations, Cloud Storage |
| Infrastructure | Terraform, Docker Compose, Cloud Run, Compute Engine, Cloud SQL |
| Delivery | Artifact Registry, Secret Manager, Cloud Build |
| Verification | pytest, Ruff, mypy, disposable PostgreSQL integration fixtures |

## Documentation

I organized the detailed documentation around the parts of the system:

| Guide | What it explains |
| --- | --- |
| [Architecture](docs/architecture.md) | Process boundaries, module ownership, deployment layout, and tradeoffs |
| [Audio and meeting processing](docs/processing.md) | Transcription, speakers, live audio, structured analysis, and notes |
| [Jobs and reliability](docs/jobs.md) | Job contracts, enqueueing, claims, leases, retries, and artifacts |
| [Vectors and RAG](docs/vector-rag.md) | Chunking, embeddings, indexing, retrieval, token budgets, and citations |
| [Agent and approvals](docs/agents.md) | Graph execution, tools, scope, public search, and proposal decisions |
| [API reference](docs/api.md) | Routes, authentication, JSON examples, errors, and WebSocket messages |
| [Data model](docs/data-model.md) | All 33 application tables, relationships, migrations, and ownership |
| [Configuration](docs/configuration.md) | Environment variables, model profiles, limits, and deployment overrides |
| [Development and deployment](docs/operations.md) | Local setup, tests, containers, Terraform, Cloud Build, and troubleshooting |
| [Python service quickstart](app/README.md) | Install and run commands from the application directory |
| [Migration guide](migrations/README.md) | SQL ordering, checksums, verification, and vector schema rules |

The diagrams are Mermaid source blocks, so they render on GitHub and stay
editable alongside the implementation.

## Run locally

From the repository root, start PostgreSQL with pgvector:

```bash
docker compose -f docker/compose/postgres.yml up -d
```

Then install and start the Python application:

```bash
cd app
uv sync --locked --group test
cp .env.example .env
uv run --locked --no-default-groups python -m src.migrate
uv run --locked --no-default-groups uvicorn src.main:app --host 127.0.0.1 --port 8000
```

This starts the API with the base dependencies. Speech, embeddings, and local
tokenization require the relevant extras; language generation requires a running
vLLM endpoint. The [operations guide](docs/operations.md) covers those profiles.
`/health/live` reports liveness; `/health/ready` checks PostgreSQL and vLLM.
Interactive API documentation is available at `/docs` outside production.

## Repository map

```text
app/
  src/
    main.py              HTTP API entry point
    speech.py            Speech service entry point
    migrate.py           SQL migration runner
    api/                 HTTP adapters, authentication, health, and errors
    agent/               LangGraph assistant, tools, web search, and proposals
    chunking/            Transcript splitting, grouping, formatting, and overlap
    core/                Settings, exceptions, and token-budget utilities
    embedding/           Document/query embeddings and similarity helpers
    inference/           Whisper and vLLM integrations
    jobs/                PostgreSQL queue, worker, pipeline, and artifacts
    meeting/             Structured meeting analysis and note enhancement
    rag/                 Retrieval, source selection, context, and answers
    schemas/             Pydantic contracts
    speaker/             Diarization and transcript alignment
    vector/              PostgreSQL pool, search, synchronization, and deletion
    websocket/           Authentication, relay, sessions, and audio queues
  tests/                 Unit and PostgreSQL integration checks
docs/                    Architecture and implementation guides
migrations/              Application schema and verification SQL
docker/                  Service images and Compose definitions
terraform/               State bootstrap, environment, and reusable modules
cloudbuild.yaml          Image build, migration, and deployment pipeline
```

## Scope and validation

The Python application implements the AI workflows documented here. The schema
also includes product foundations for users, billing, calendars, integrations,
chat history, API keys, and webhooks. Their presence in SQL does not establish
complete product services for those features in this repository.

The external product API is responsible for authenticating users, authorizing
meeting access, issuing realtime tokens, enqueueing meeting jobs, and consuming
completed artifacts into product transcript and analysis tables.

The test suite includes isolated checks and opt-in PostgreSQL integration tests.
The pipeline integration test uses real SQL, vectors, queue state, and local
artifacts with controlled model outputs. Model accuracy, GPU capacity, cloud
delivery, and a deployed product require separate environment validation. I do
not attach performance or accuracy claims to those substitute-based tests.
