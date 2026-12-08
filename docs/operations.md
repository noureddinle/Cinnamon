# Development, verification, and deployment

[Project overview](../README.md) · [Configuration](configuration.md) · [Architecture](architecture.md)

I keep local development, model inference, and cloud deployment as separate
profiles. Starting the base API should not require downloading model weights;
running a complete meeting pipeline does.

## Local API setup

Requirements: Python 3.12, `uv`, and Docker for PostgreSQL. Start from the
repository root:

```bash
docker compose -f docker/compose/postgres.yml up -d
docker compose -f docker/compose/postgres.yml exec postgres pg_isready -U postgres -d cinnamon
```

Once PostgreSQL is ready:

```bash
cd app
uv sync --locked --group test
cp .env.example .env
uv run --locked --no-default-groups python -m src.migrate
uv run --locked --no-default-groups uvicorn src.main:app --host 127.0.0.1 --port 8000
```

The example DSN matches the local container. Copy the environment example only
for a new setup; keep existing local configuration when one already exists.
The database's named volume preserves data across container restarts.

```bash
curl http://127.0.0.1:8000/health/live
curl http://127.0.0.1:8000/health/ready
```

Readiness checks PostgreSQL and vLLM. A 503 is expected when no model server is
running, even if liveness succeeds. These probes do not load or test every
speech and embedding model. Visit `http://127.0.0.1:8000/docs` for local HTTP
contracts.

## Model-enabled development

From `app/`, install the full feature profile used by the worker:

```bash
uv sync --locked --no-default-groups \
  --extra asr --extra speakers --extra embeddings --extra llm --extra gcp
```

Supply model access where required and point `LLM_BASE_URL` at a compatible
running model server. For CPU speech experiments, set `WHISPER_DEVICE=cpu` and
`WHISPER_COMPUTE_TYPE=int8`; set `SPEAKER_DEVICE=cpu` and
`EMBEDDING_DEVICE=cpu` for the other local models.

The `llm` extra provides tokenizer/local tooling. It does not install and start
the vLLM server. The provided [vLLM Compose file](../docker/compose/vllm.yml)
needs a compatible image, model, tool parser, model access, and NVIDIA runtime.
After supplying its required interpolation variables:

```bash
docker compose --env-file app/.env -f docker/compose/vllm.yml up -d
```

Run that command from the repository root. Align the application's model name
and context limit with the server. Installing additional extras can consume
substantial disk and model memory; choose the feature set needed for the run.

## Run the speech service

From `app/`, with `asr` and `speakers` installed:

```bash
uv run --locked --no-sync uvicorn src.speech:app --host 127.0.0.1 --port 8090
```

Set `SPEECH_URL=http://127.0.0.1:8090` in the API's environment before starting
the API to use forwarding. Set the same internal key in both services for
authenticated HTTP forwarding, and the same realtime secret for WebSocket
handshakes. A local API with no `SPEECH_URL` uses speech inference in its own
process.

## Run the worker

Configure `JOBS_DATABASE_URL` or the fallback `VECTOR_DATABASE_URL`, then choose
one result-storage profile:

| Profile | Settings |
| --- | --- |
| Local development/test | `JOBS_RESULT_DIRECTORY=./artifacts`, with `ENVIRONMENT=development` or `test` |
| Cloud artifacts | `GCP_PROJECT_ID`, `JOBS_RESULT_BUCKET`, suitable Application Default Credentials, and `gcp` dependencies |

From `app/`:

```bash
uv run --locked --no-sync python -m src.jobs.worker
```

The worker waits for rows in `ai_job_executions`; starting it does not create a
job. A producer must enqueue a valid `meeting.process` payload referencing
existing workspace/meeting records. See [jobs](jobs.md) for the producer contract.

## Checks

From `app/`:

```bash
uv sync --locked --group test
uv run ruff check src tests
uv run mypy
uv run pytest
```

The default development group supplies Ruff and mypy. Base checks need no real
model weights. `uv sync` selects the requested dependency profile; use the
model-enabled sync command again before a later inference session when needed.

| Test area | Evidence covered |
| --- | --- |
| Imports | Application modules import without optional model packages or live cloud clients |
| Settings/authentication | Environment validation, key handling, realtime token rejection |
| HTTP/lifecycle | Multipart aliases, response fields, health behavior, dependency cleanup |
| WebSockets/audio | Canonical messages, token binding, window timing, PCM validation |
| LLM adapters | Request serialization, streamed usage parsing, controlled provider responses |
| Web search | Query-pattern checks, request shape, response mapping, provider failures |
| Worker failures | Retry classification, lease loss, completion, cancellation, release |
| PostgreSQL integration | Migrations, transactional enqueueing, competing claims, retries, leases, notifications, vectors, and artifacts |

This table describes test coverage in the repository, not a claim that the
suite was run in every environment. There is no dedicated proposal/agent
approval test module in this checkout.

### Disposable PostgreSQL integration tests

The tests create and remove random `cinnamon_check_*` and `cinnamon_queue_*`
databases. The supplied connection is an administrative connection whose user
must be able to create and drop databases; the fixtures do not migrate or
truncate that supplied database.

From `app/`:

```bash
docker run --detach --rm --name cinnamon-test-db \
  -e POSTGRES_USER=cinnamon_test \
  -e POSTGRES_PASSWORD=disposable_test_password \
  -e POSTGRES_DB=cinnamon_test \
  -p 127.0.0.1:55439:5432 pgvector/pgvector:0.8.7-pg16

docker exec cinnamon-test-db pg_isready -U cinnamon_test
```

Once the container reports ready:

```bash
CINNAMON_TEST_DATABASE_URL=postgresql://cinnamon_test:disposable_test_password@127.0.0.1:55439/cinnamon_test \
  uv run pytest

docker stop cinnamon-test-db
```

Without `CINNAMON_TEST_DATABASE_URL`, PostgreSQL tests skip. The complete pipeline
test uses real schema migrations, queue operations, vector search, and local
gzip artifacts with controlled inference substitutes. It does not measure real
transcription accuracy, retrieval quality on a corpus, GPU capacity, GCS
delivery, or deployed end-to-end acceptance.

## Containers and Compose

| Definition | Runtime profile |
| --- | --- |
| `docker/api/Dockerfile` | Python API, CPU embedding/tokenizer tooling, and cloud clients |
| `docker/speech/Dockerfile` | CUDA runtime, audio system libraries, ASR, and diarization |
| `docker/worker/Dockerfile` | CUDA runtime with speech, embeddings, tokenizer, and cloud clients |
| `docker/migrations/Dockerfile` | Base Python dependencies and SQL migration files |
| `docker/compose/postgres.yml` | Local PostgreSQL 16 with pgvector |
| `docker/compose/vllm.yml` | External vLLM image, GPU access, model options, and health check |
| Other Compose files | Independently composable API, speech, worker, and migration services |

Images use multiple build stages and run the application as a non-root user.
Model directories are writable volumes/caches; weights are loaded at runtime.

For a composed container stack, application service definitions read
`docker/compose/.env.app`. Use container hostnames such as `postgres` and `vllm`
in that file rather than `localhost`. Compose variable interpolation is supplied
separately through the shell or `--env-file`. There is no single root Compose
file that provisions a complete product frontend/API.

## Terraform ownership

`terraform/bootstrap` manages a versioned, protected GCS state bucket.
`terraform/envs/dev` composes reusable modules for APIs, IAM accounts, networking,
registry, secrets, database, buckets, GPU compute, Cloud Run, and migrations.

Both directories declare a GCS backend. On a new project, the state bucket must
exist before that backend can initialize: seed/import it or bootstrap with local
state and then migrate. Terraform initialization cannot create the bucket used
to store its own initial state.

With the state bucket available, configure project/model/secrets through local
Terraform inputs or the environment, then prepare the environment plan:

```bash
terraform -chdir=terraform/envs/dev init \
  -backend-config="bucket=${CINNAMON_PROJECT_ID}-cinnamon-tfstate"
terraform -chdir=terraform/envs/dev validate
terraform -chdir=terraform/envs/dev plan -out=cinnamon.tfplan
```

`CINNAMON_PROJECT_ID` above is a shell value for the backend name; Terraform's
`project_id` input must also be set. Review the saved plan before applying it.
Sensitive Terraform inputs/state and generated `.env.app` files remain private
deployment material, not portfolio artifacts.

The provided environment defines:

- Cloud Run API with direct VPC access, IAM invokers, and liveness/startup probes.
- A private GPU VM running vLLM, speech, and worker through Docker Compose.
- PostgreSQL 16 with private IP, encrypted connections, backups, point-in-time
  recovery, and deletion protection by default.
- Audio, result, and build buckets with configured deletion ages of 90, 30, and
  7 days respectively.
- Secret Manager entries and per-service reader bindings.
- A Cloud Run migration job and a deployment service account.

Default API scaling is 0–3 instances with concurrency 40 and a 3,600-second
request timeout, which also bounds a Cloud Run WebSocket session. The default
GPU configuration is `g2-standard-48` with four-way vLLM tensor parallelism.
The startup script selects individual GPU IDs for speech and worker, while
vLLM sees all GPUs. These workloads share GPU memory; the configuration does
not reserve physically exclusive GPUs for each service.

The initial Cloud Run images are placeholders replaced by Cloud Build. The GPU
startup starts speech and worker after their deployed image metadata is set.
Infrastructure creation alone does not deploy the finished application.

## Cloud Build delivery

```mermaid
flowchart TB
    Source["Source checkout"] --> BM["Build + push migrations image"]
    Source --> BA["Build + push API image"]
    Source --> BS["Build + push speech image"]
    Source --> BW["Build + push worker image"]
    BM --> Migrate["Update + execute migration job"]
    BA --> API["Update Cloud Run API image"]
    Migrate --> API
    BS --> GPU["Set speech/worker image metadata"]
    BW --> GPU
    Migrate --> GPU
    GPU --> Startup["Run VM startup script through IAP SSH"]
    Startup --> Compose["Pull images + reconcile Compose containers"]
```

`cloudbuild.yaml` builds the four application images in parallel. Migration
success gates both deployment paths. API deployment updates the Cloud Run image.
GPU deployment writes image metadata and reruns the startup script over IAP SSH.
The script reads secrets, writes private environment files, pulls images, and
reconciles the VM's Compose services.

The pipeline does not build vLLM; its image is a Terraform input. An unchanged
vLLM configuration can keep its container while speech/worker images change.
Application builds use `latest` as a cache tag as well as `_TAG`; the default
`_TAG=manual` should be overridden with a unique release identifier when
traceable releases are required.

The build configuration deploys existing resources; it does not run Terraform,
linting, mypy, pytest, post-deployment smoke tests, or an automatic rollback.
Those are separate delivery gates.

## Health, logs, and troubleshooting

The worker and migration runner configure Python logging. Cloud Build sends
logs to Cloud Logging. Logging/monitoring IAM permissions and optional telemetry
packages are present, but the app does not register a `/metrics` route or a full
tracing setup.

| Symptom | What I check |
| --- | --- |
| API fails during startup | PostgreSQL DSN/reachability and settings validation |
| Liveness works, readiness is 503 | PostgreSQL and the vLLM `/health` endpoint independently |
| Internal calls return 401 | Key configured in caller and service, including forwarded speech HTTP |
| Realtime handshake fails | Shared secret, token issuer/audience, expiry, session subject, and scope claims |
| Audio backpressure | Capture rate, frame size, queue saturation, inference duration, and GPU contention |
| Worker stays idle | Committed job row, status, `run_after`, queue DSN, and the producer integration |
| Jobs repeatedly retry | Attempt count, stored error code/message, model availability, storage credentials, and lease timing |
| RAG finds no evidence | Indexed chunks, workspace/meeting scope, model ID, threshold, and vector dimensionality |
| Proposal cannot execute | Membership role, pending status, expiry, and current meeting analysis |
| Migration checksum error | Applied SQL was edited; restore it and add a forward migration |

## Source map

- [Python profiles/checks](../app/pyproject.toml), [environment example](../app/.env.example)
- [Test suite](../app/tests/), [Docker definitions](../docker/)
- [Terraform environment](../terraform/envs/dev/main.tf), [VM startup](../terraform/modules/gpu/startup.sh.tftpl)
- [Build and deployment configuration](../cloudbuild.yaml)
