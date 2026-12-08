# Configuration reference

[Project overview](../README.md) · [Operations](operations.md) · [API](api.md)

I centralize application settings in `src/core/config.py`. Settings read the
process environment and `.env` relative to the working directory, with
case-insensitive names. Environment values override `.env` values. Unknown
settings are ignored, and secret settings use Pydantic `SecretStr`.

The tables below show source-code defaults. Docker Compose and Terraform can
override them; deployment differences are listed at the end.

## Application and service authentication

| Variable | Default | Purpose |
| --- | --- | --- |
| `ENVIRONMENT` | `development` | `development`, `test`, `staging`, or `production` |
| `CINNAMON_DEBUG` | `false` | FastAPI debug setting; unrelated host `DEBUG` values are ignored |
| `SERVICE_NAME` | `cinnamon` | Name returned by health endpoints |
| `HOST` | `0.0.0.0` | Available application setting; explicit Uvicorn CLI options control binding in the supplied commands |
| `PORT` | `8000` | Application setting; API Docker entry point reads `PORT`, defaulting its image to 8080 |
| `INTERNAL_API_KEY` | Unset | `/v1` authentication; at least 32 printable ASCII characters without whitespace |
| `REALTIME_TOKEN_SECRET` | Unset | HS256 realtime signing secret; at least 32 characters when realtime is used |
| `LOG_LEVEL` | `INFO` | Worker and migration logging level |
| `REQUEST_TIMEOUT_SECONDS` | `30` | Available setting; no global HTTP timeout middleware uses it in this checkout |
| `NODE_API_URL` | `http://localhost:3000` | Available product-backend setting; the worker does not use it for result callbacks |

Production settings require a project ID and internal key, forbid debug mode,
and reject local result storage. Staging also rejects local result storage
when the artifact writer is used. Missing realtime signing configuration disables
new realtime connections; it is not mandatory for a non-realtime API process.

## Language model and tokenizer

| Variable | Default | Purpose |
| --- | --- | --- |
| `LLM_MODEL` | `google/gemma-4-26B-A4B-it` | Configured model ID for requests and local tokenizer loading |
| `LLM_BASE_URL` | `http://localhost:8100/v1` | OpenAI-compatible vLLM API base |
| `LLM_API_KEY` | Unset | Optional bearer key for a model server configured to require one |
| `LLM_CONTEXT_LIMIT` | `64000` | Operational context budget used by application checks |
| `LLM_OUTPUT_LIMIT` | `4096` | Default output reservation used by general evidence-budget logic |
| `LLM_SAFETY_MARGIN` | `2048` | Reserved context space |
| `LLM_TEMPERATURE` | `0.2` | Available general setting; current workflows set request temperatures directly |
| `LLM_TOP_P` | `0.9` | Sampling parameter in the custom vLLM request builder |
| `LLM_TIMEOUT_SECONDS` | `120` | vLLM HTTP timeout and agent request timeout |
| `HUGGINGFACE_TOKEN` | Unset | Access token for model/tokenizer loading where required |

The model ID above is a configured repository default, not a benchmark or a
claim that every vLLM version supports it. Serving needs a compatible pinned
image, model access, a suitable tool parser, and sufficient hardware. Keep the
server model ID and tokenizer configuration aligned.

`LLM_OUTPUT_LIMIT + LLM_SAFETY_MARGIN` must be smaller than
`LLM_CONTEXT_LIMIT`. Meeting tasks also set their own output limits and
temperatures; the agent uses its dedicated settings below.

## Speech and audio

| Variable | Default | Purpose |
| --- | --- | --- |
| `WHISPER_MODEL` | `large-v3-turbo` | faster-whisper model ID |
| `WHISPER_DEVICE` | `auto` | `auto`, `cpu`, or `cuda` |
| `WHISPER_COMPUTE_TYPE` | `float16` | CTranslate2 compute type; use `int8` for the documented CPU profile |
| `WHISPER_LANGUAGE` | Unset | Default language; absent means detect |
| `WHISPER_BEAM_SIZE` | `5` | Beam-search width |
| `WHISPER_WORD_TIMESTAMPS` | `true` | Enables file word timestamps when also requested |
| `SPEAKER_MODEL` | `pyannote/speaker-diarization-community-1` | Diarization pipeline ID |
| `SPEAKER_DEVICE` | `auto` | `auto`, `cpu`, or `cuda` |
| `AUDIO_SAMPLE_RATE` | `16000` | Shared audio-helper default; realtime endpoint requires 16 kHz explicitly |
| `AUDIO_CHANNELS` | `1` | Available audio setting; realtime protocol requires mono |
| `MAX_AUDIO_UPLOAD_MB` | `200` | Uploaded/file audio size limit in MiB-sized units |
| `SPEECH_URL` | Unset | Forward speech HTTP and WebSocket traffic to a separate service when set |
| `SPEECH_TIMEOUT_SECONDS` | `300` | Forwarded speech HTTP timeout |

Realtime frame size, queue size, idle timeout, and session flush limits are
defined in the WebSocket implementation and message schemas, not configurable
environment variables. See [processing](processing.md).

## Embeddings and PostgreSQL

| Variable | Default | Purpose |
| --- | --- | --- |
| `EMBEDDING_MODEL` | `BAAI/bge-m3` | Sentence Transformers model |
| `EMBEDDING_DEVICE` | `auto` | `auto`, `cpu`, or `cuda` |
| `EMBEDDING_BATCH_SIZE` | `32` | Document inference batch size |
| `EMBEDDING_DIMENSION` | `1024` | Required output size; must match the SQL vector column |
| `EMBEDDING_NORMALIZE` | `true` | Normalize generated vectors |
| `VECTOR_DATABASE_URL` | `postgresql://postgres:postgres@localhost:5432/cinnamon` | Local development DSN; supply a protected DSN for cloud use |
| `VECTOR_POOL_MIN_SIZE` | `2` | Minimum vector-pool connections |
| `VECTOR_POOL_MAX_SIZE` | `10` | Maximum vector-pool connections |
| `VECTOR_COMMAND_TIMEOUT_SECONDS` | `30` | Vector database command timeout |

The minimum pool size must not exceed the maximum. Changing only
`EMBEDDING_DIMENSION` does not migrate `VECTOR(1024)` or regenerate stored vectors.

## RAG and agent

| Variable | Default | Purpose |
| --- | --- | --- |
| `RAG_DEFAULT_MIN_SCORE` | `0.25` | Similarity threshold when absent from the request |
| `RAG_CONTEXT_TOKENS` | `12000` | Total source-block budget |
| `RAG_MAX_SOURCE_TOKENS` | `2500` | Per-source block budget |
| `RAG_ANSWER_TOKENS` | `1800` | RAG generation reservation |
| `AGENT_MAX_STEPS` | `6` | Bounded agent/model-tool turns |
| `AGENT_MAX_TOKENS` | `1024` | Output tokens per agent model request |
| `AGENT_TEMPERATURE` | `0.1` | Agent sampling temperature |
| `AGENT_TOOL_RESULT_CHARS` | `12000` | Current cap on serialized web-tool results |
| `AGENT_PROPOSAL_TTL_HOURS` | `72` | Proposal expiration interval |
| `WEB_SEARCH_ENABLED` | `true` | Read by the availability helper; does not remove or block the registered tool |
| `WEB_SEARCH_API_KEY` | Unset | Required Tavily provider key when the tool is invoked |
| `WEB_SEARCH_MAX_RESULTS` | `8` | Provider result count |
| `WEB_SEARCH_TIMEOUT_SECONDS` | `15` | Provider request timeout |

RAG context, answer reservation, and safety margin must fit inside the LLM
context limit. The full RAG request is checked again using chat-template tokens.
Agent history is bounded by turns, not by the RAG context allocator.

## Jobs, storage, and migrations

| Variable | Default | Purpose |
| --- | --- | --- |
| `JOBS_DATABASE_URL` | Unset | Queue DSN; falls back to `VECTOR_DATABASE_URL` |
| `JOBS_RESULT_BUCKET` | Unset | GCS bucket for result artifacts |
| `JOBS_RESULT_DIRECTORY` | Unset | Local artifact directory for development/test only |
| `JOBS_CONCURRENCY` | `1` | Parallel jobs in one worker |
| `JOBS_POLL_SECONDS` | `15` | Fallback queue polling interval |
| `JOBS_MAX_ATTEMPTS` | `5` | Default maximum attempts for new jobs |
| `JOBS_RETRY_BASE_SECONDS` | `30` | Exponential retry base |
| `JOBS_RETRY_MAX_SECONDS` | `900` | Retry-delay cap |
| `JOBS_LEASE_SECONDS` | `300` | Lease duration |
| `JOBS_LEASE_REFRESH_SECONDS` | `60` | Heartbeat interval |
| `JOBS_SHUTDOWN_SECONDS` | `30` | Grace period for in-flight jobs |
| `GCP_PROJECT_ID` | Unset | Cloud client project; required by production settings |
| `GCP_REGION` | `europe-west1` | Available region setting; Terraform supplies the deployment region |
| `GCP_STORAGE_BUCKET` | Unset | Shared audio-bucket configuration; batch downloads use the bucket in `audioUri` |
| `MIGRATIONS_DIR` | Repository `migrations/` | Override SQL directory discovery; migration image uses `/app/migrations` |

The lease must be at least twice the refresh interval. A worker needs a result
bucket or a development/test directory. The queue DSN can differ from the vector
DSN, but the databases must provide the referenced schema and records; setting
two URLs does not implement cross-database transactions.

## Optional dependency profiles

| Extra | What it installs/enables |
| --- | --- |
| `asr` | faster-whisper and audio libraries |
| `speakers` | pyannote.audio |
| `embeddings` | Sentence Transformers |
| `llm` | Transformers tokenizer and local model tooling; vLLM serving is separate |
| `rag` | Additional SQLAlchemy/database packages; active vector code uses asyncpg from base dependencies |
| `gcp` | Google Cloud clients used for object storage and available integrations |
| `redis` | Optional client dependency; current queue and session registry do not use Redis |
| `observability` | OpenTelemetry dependencies; installing them alone does not wire instrumentation |

## Deployment overrides

- The API image listens on 8080. Terraform sets `EMBEDDING_DEVICE=cpu` and
  forwards speech to the GPU VM.
- Speech and worker Compose services select CUDA for their speech models. The
  worker also selects CUDA for embeddings and reaches vLLM at
  `http://vllm:8100/v1`.
- Terraform uses `europe-west9` for application/data resources and
  `europe-west4-a` for the GPU VM by default. It supplies `LLM_CONTEXT_LIMIT`
  from `vllm_context`, defaulting to 32,768 rather than the Python default 64,000.
- The vLLM Compose file requires `VLLM_IMAGE`, `LLM_MODEL`,
  `HUGGINGFACE_TOKEN`, and `VLLM_TOOL_CALL_PARSER` for interpolation. Other
  container options include `VLLM_TENSOR_PARALLEL_SIZE`,
  `VLLM_GPU_MEMORY_UTILIZATION`, and `VLLM_MAX_MODEL_LEN`.
- Compose interpolation values and a service's `env_file` are different inputs.
  Container application services read `.env.app`; vLLM's command reads Compose
  interpolation variables. The VM startup script creates both files.

The source of truth for application validation is
[Settings](../app/src/core/config.py). Infrastructure defaults are in
[environment variables](../terraform/envs/dev/variables.tf) and the
[Compose files](../docker/compose/).
