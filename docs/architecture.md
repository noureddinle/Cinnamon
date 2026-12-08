# Architecture

[Project overview](../README.md) · [Processing](processing.md) · [Operations](operations.md)

I organize Cinnamon around four runtime responsibilities: serving requests,
handling speech traffic, processing durable jobs, and serving the language
model. The Python services share domain modules and typed contracts.

## Processes and ownership

| Process | Entry point | Responsibility |
| --- | --- | --- |
| HTTP API | `src.main:app` | Internal HTTP routes, meeting analysis, RAG, agent runs, proposal decisions, and optional speech relay |
| Speech service | `src.speech:app` | Uploaded-audio transcription, diarization, and realtime transcription |
| Job worker | `python -m src.jobs.worker` | Claim and process `meeting.process` jobs, synchronize vectors, store artifacts, and record outcomes |
| Migration runner | `python -m src.migrate` | Apply pending SQL migrations and verify the schema |
| vLLM server | Separate container | Serve the configured language model through an OpenAI-compatible endpoint |
| Product API | Outside this repository | User authentication, meeting authorization, uploads, token issuance, job production, and artifact consumption |

The worker calls the Python transcription and speaker modules directly. It does
not send batch recordings through the speech HTTP service. The API forwards
speech requests only when `SPEECH_URL` is configured; otherwise, it exposes
in-process speech routes.

## Application structure

```mermaid
flowchart TB
    subgraph Entry["Entry points"]
        HTTP["api + websocket"]
        Worker["jobs.worker"]
    end

    subgraph Features["Feature workflows"]
        Meeting["meeting"]
        RAG["rag"]
        Agent["agent"]
        Process["jobs.process"]
    end

    subgraph Adapters["Inference and persistence"]
        ASR["inference.transcription"]
        Speakers["speaker"]
        Chunks["chunking"]
        Embedding["embedding"]
        Vector["vector"]
        LLM["inference.vllm"]
    end

    HTTP --> Meeting
    HTTP --> RAG
    HTTP --> Agent
    HTTP --> ASR
    HTTP --> Speakers
    Worker --> Process
    Process --> ASR
    Process --> Speakers
    Process --> Chunks
    Process --> Embedding
    Process --> Vector
    Process --> Meeting
    Meeting --> LLM
    RAG --> Embedding
    RAG --> Vector
    RAG --> LLM
    Agent -->|"retrieval + proposal persistence"| Vector
    Agent -->|"retrieve_sources"| RAG
```

The agent uses the LangChain OpenAI adapter to call vLLM. Meeting generation and
RAG generation use Cinnamon's own vLLM HTTP adapter. I keep that distinction
visible because they have different request-building and execution paths.

`schemas/` holds shared data contracts. `core/` holds settings, exception types,
and token-budget helpers. Neither directory owns a product workflow.

## Startup and model loading

Importing the application does not load model weights or connect to cloud
services. Whisper, pyannote, Sentence Transformers, and the LLM tokenizer load
on first use and are cached per process. Model packages are optional extras.

The API lifespan opens the PostgreSQL vector pool. The worker opens both its
queue pool and vector pool, then subscribes to job notifications. Both close
their pools and HTTP clients during shutdown. The speech application does not
open the API's database pool.

Blocking inference runs through `asyncio.to_thread`. This lets the event loop
continue serving I/O; it does not create additional GPU capacity. Separate
processes also mean separate model instances and memory allocations.

## Language-model adapter

I split the custom vLLM integration by responsibility:

| Module | Responsibility |
| --- | --- |
| `client.py` | Pooled asynchronous HTTP requests, optional bearer authentication, timeouts, and provider-error translation |
| `builder.py` | Chat payloads, tool declarations, and strict JSON Schema response formats |
| `parser.py` | Provider response, tool-call, and token-usage parsing |
| `output.py` | Structured generation followed by Pydantic validation |
| `streaming.py` | Server-sent event parsing, streamed content/tool assembly, and usage handling |
| `tokenizer.py` | Local model tokenizer, chat-template token counting, and bounded truncation |
| `health.py` | Reachability/status check against the model server's `/health` endpoint |

The current meeting and RAG routes return complete responses. Streaming support
is an internal adapter capability; the router does not expose a generic LLM or
streaming-chat HTTP endpoint. Configuration and typed contracts are separate
from an externally available feature.

## Deployment layout

```mermaid
flowchart TB
    Caller["Authorized caller"] --> Run["Cloud Run API · europe-west9"]

    subgraph VPC["Private Google Cloud network"]
        SQL[("Cloud SQL · PostgreSQL 16 + pgvector")]
        Migrate["Cloud Run migration job"]

        subgraph VM["GPU VM · europe-west4-a"]
            Speech["Speech container · 8090"]
            Worker["Worker container"]
            VLLM["vLLM container · 8100"]
        end
    end

    Run -->|"direct VPC access"| SQL
    Run --> Speech
    Run --> VLLM
    Worker --> SQL
    Worker --> VLLM
    Migrate --> SQL
    Storage[("Cloud Storage")]
    Secrets["Secret Manager"]
    Worker --> Storage
    Secrets -.-> Run
    Secrets -.-> VM
    Secrets -.-> Migrate
```

These regions are the defaults in the infrastructure configuration. The
environment defines application and GPU subnets, private Cloud SQL networking,
Cloud NAT for GPU outbound access, and IAP-based SSH. The GPU VM has no public
IP. Firewall rules allow speech and vLLM ports from the configured subnets.

Cloud Run uses IAM invoker bindings and the application has its own internal-key
authentication. The invoker map defaults to empty; public invocation is a
deployment choice. The environment named `dev` sets `ENVIRONMENT=production`
for the application, enabling production settings validation.

## Persistence boundaries

| Store | What belongs there | Main writers in this repository |
| --- | --- | --- |
| Relational tables | Workspaces, meetings, transcript history, analyses, and product metadata | Product API owns most records; proposal approval writes action items and audits |
| `ai_job_executions` | Payloads, scheduling, attempts, leases, errors, and artifact pointers | Queue producer and worker |
| `meeting_vector_chunks` | Chunk text, provenance, model ID, and dense vectors | Worker and vector synchronization functions |
| Audio bucket | Original recordings | External upload integration; worker reads them |
| Results bucket | Full compressed processing artifacts | Worker writes; external product integration consumes |

Vector synchronization, language generation, object upload, and queue completion
are separate steps. I treat meeting processing as retryable work with partial
side effects, rather than a single transaction across PostgreSQL and GCS.

## Tradeoffs and current boundaries

- **One database for records, jobs, and vectors:** fewer infrastructure pieces,
  with shared database capacity and a need to tune retrieval and queue traffic.
- **Separate speech and worker processes:** request traffic and batch processing
  have distinct lifecycles, while model memory is duplicated across processes.
- **One GPU VM in the provided environment:** a straightforward deployment unit,
  with shared GPU resources and no multi-VM inference failover defined here.
- **Application-level workspace filters:** vector queries include the workspace
  ID; SQL migrations do not define PostgreSQL row-level security policies.
- **In-memory realtime sessions:** duplicate-session protection is local to a
  speech process. There is no distributed session registry in the current path.
- **Stateless agent requests:** each run starts with a system message and the
  supplied user message. The graph has no persistent conversation checkpointer.

The [jobs guide](jobs.md) describes retry guarantees, and the
[data model guide](data-model.md) distinguishes available schema from active
Python persistence paths.

## Source map

- [API composition](../app/src/api/router.py), [API lifecycle](../app/src/api/lifespan.py)
- [Speech application](../app/src/speech.py), [batch processing](../app/src/jobs/process.py)
- [Agent graph](../app/src/agent/graph.py), [settings](../app/src/core/config.py)
- [Environment composition](../terraform/envs/dev/main.tf), [Cloud Build](../cloudbuild.yaml)
