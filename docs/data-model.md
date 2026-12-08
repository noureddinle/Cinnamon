# Data model and migrations

[Project overview](../README.md) · [Jobs](jobs.md) · [Migration quickstart](../migrations/README.md)

I keep the application schema in numbered SQL migrations. It defines 33 product
tables, plus the migration runner's `schema_migrations` bookkeeping table.
PostgreSQL provides relational constraints, queue coordination, and pgvector
storage in the same database.

## Main relationships

This diagram focuses on meeting knowledge and agent actions. The complete table
inventory follows it.

```mermaid
erDiagram
    users ||--o{ workspace_members : joins
    workspaces ||--o{ workspace_members : contains
    workspaces ||--o{ meetings : owns
    meetings ||--o{ speakers : identifies
    meetings ||--o{ meeting_assets : stores
    meetings ||--o{ transcript_versions : versions
    transcript_versions ||--o{ transcript_segments : contains
    meetings ||--o{ meeting_analyses : analyzes
    transcript_versions ||--o{ meeting_analyses : grounds
    meeting_analyses ||--o{ decisions : records
    meeting_analyses ||--o{ action_items : tracks
    meeting_analyses ||--o{ meeting_topics : categorizes
    topics ||--o{ meeting_topics : labels
    meetings ||--o{ notes : has
    notes ||--o{ note_versions : versions
    meetings ||--o{ meeting_vector_chunks : indexes
    workspaces ||--o{ ai_job_executions : queues
    workspaces ||--o{ proposals : reviews
    ai_chat_threads ||--o{ ai_chat_messages : contains
    ai_chat_messages ||--o{ ai_chat_sources : cites
    meeting_vector_chunks ||--o{ ai_chat_sources : grounds
```

The diagram shows required parent relationships for the selected tables. Some
additional references, such as a proposal's resulting action-item ID, are stored
as metadata rather than declared foreign keys.

## Complete application table inventory

| Migration | Table | Purpose |
| --- | --- | --- |
| 001 | `users` | User identity and account profile |
| 002 | `user_sessions` | Product user-session records |
| 003 | `workspaces` | Tenant identity and ownership |
| 004 | `workspace_members` | Membership, status, and workspace roles |
| 005 | `workspace_invitations` | Invitations and their lifecycle |
| 006 | `integrations` | Connected-provider records and encrypted credentials |
| 007 | `meetings` | Workspace meetings and lifecycle metadata |
| 008 | `speakers` | Meeting speaker labels and optional user associations |
| 009 | `meeting_participants` | Participants and their speaker/user associations |
| 010 | `meeting_assets` | Metadata for recordings and other meeting files |
| 011 | `transcript_versions` | Versioned transcript metadata |
| 012 | `transcript_segments` | Timestamped transcript text and speaker references |
| 013 | `ai_runs` | Model-operation metadata, usage, timing, and errors |
| 014 | `meeting_analyses` | Versioned title/summary analysis grounded in a transcript version |
| 015 | `notes` | Meeting notes and author information |
| 016 | `note_versions` | Note revision content and provenance |
| 017 | `decisions` | Extracted decisions attached to an analysis |
| 018 | `action_items` | Follow-up tasks, assignees, due dates, priorities, and status |
| 019 | `topics` | Workspace topic vocabulary |
| 020 | `meeting_topics` | Analysis-to-topic associations and evidence |
| 021 | `meeting_vector_chunks` | Transcript chunks, provenance, and 1,024-dimensional vectors |
| 022 | `ai_job_executions` | Durable queue payloads, attempts, leases, outcomes, and result pointers |
| 023 | `ai_chat_threads` | Meeting- or workspace-scoped chat threads |
| 024 | `ai_chat_messages` | User-visible chat content and usage metadata |
| 025 | `ai_chat_sources` | Chat-message citations referencing vector chunks |
| 026 | `calendar_events` | Calendar synchronization records |
| 027 | `subscriptions` | Workspace subscription records |
| 028 | `usage_events` | Usage-accounting records |
| 029 | `audit_logs` | Actor, action, entity, and audit metadata |
| 030 | `webhook_endpoints` | Outbound endpoint configuration |
| 031 | `webhook_deliveries` | Webhook delivery state and attempts |
| 032 | `api_keys` | Workspace API-key metadata and hashes |
| 033 | `proposals` | Pending, rejected, executed, or expired agent action proposals |

`000_extensions.sql` installs `pgcrypto`, `citext`, and `vector`, and defines
the shared `set_updated_at` trigger function. `999_verify_schema.sql` checks
that expected application tables exist and reports extension/table information.

## Which records the Python application writes

| Workflow | Active persistence in this repository |
| --- | --- |
| Meeting batch processing | Queue state, meeting vector chunks, and result artifact |
| Direct meeting analysis and note enhancement | Returns validated output to the caller |
| Direct RAG answers | Returns answer, sources, and usage to the caller |
| Agent runs | Reads workspace/meeting/task data and persists drafted proposals |
| Proposal approval | Writes action item, proposal execution result, and audit record atomically |
| Proposal rejection | Writes proposal decision and audit record atomically |
| Migration runner | Writes checksummed migration history |

The external product API owns the integration that consumes completed job
artifacts and creates transcript versions, segments, analyses, decisions, and
other product-facing records. The Python worker does not perform that import.

Similarly, SQL support for sessions, integrations, calendars, billing, chat,
webhooks, API keys, and inference metadata is a schema foundation. This checkout
does not implement full feature services or automatic persistence for all of
those tables. An agent response's `runId` is not automatically an `ai_runs` row.

## Versioning and provenance

Transcript versions belong to meetings. Analyses reference a specific transcript
version, and the analysis table permits only one current row per meeting through
a partial unique index. Decisions, action items, and topic associations attach
to analyses. Notes have their own version history.

Chunks retain source segment IDs, overlap IDs, speaker labels, and time ranges.
Although the vector table has an optional `transcript_version_id`, the current
worker's vector synchronization does not populate it. Current chunk IDs are
meeting/sequence based, and reindexing replaces the meeting's indexed chunks.

`ai_chat_sources` references the vector chunk composite key and uses cascading
deletion. Deleting a chunk therefore removes citations that reference it. A
stable historical citation snapshot is not implemented by that foreign key.

The schema comments explicitly exclude persistence of hidden model reasoning;
chat and inference tables are intended for visible content and operational
metadata.

## Workspace boundaries and deletion

Workspace-owned records use explicit workspace IDs or derive ownership through
their meeting. Retrieval and proposal operations apply workspace predicates.
The migrations do not install row-level security policies; application scope
and the authorized product caller remain part of the access boundary.

Foreign keys specify deletion behavior explicitly. Many dependent meeting
records cascade on hard deletion, while selected user references become null
or restrict deletion. Product soft-deletion fields preserve history but do not
activate foreign-key cascades. In particular, soft-deleting a meeting does not
automatically remove its vectors.

Secret-oriented tables define hash/ciphertext fields. These schema choices do
not implement provider credential encryption or key issuance inside the Python
service.

## Migration execution

From `app/`, with the intended `VECTOR_DATABASE_URL` configured:

```bash
uv run --locked --no-default-groups python -m src.migrate
```

The runner:

1. Acquires a PostgreSQL advisory lock to serialize migration runs.
2. Creates `schema_migrations` if needed.
3. Reads SQL files in lexical order and computes SHA-256 checksums.
4. Skips matching recorded files and refuses a changed applied file.
5. Executes each pending SQL file, then records its checksum.
6. Runs `999_verify_schema.sql` after every migration run without recording it.
7. Releases the advisory lock.

Each numbered SQL file manages its own transaction. The bookkeeping insert is
performed after that file commits, so the file and its history record are not
one atomic transaction. The JSON manifest documents the pack; the runner
discovers `.sql` files from the directory rather than executing the manifest.

I add forward migrations instead of editing already-applied files. Changes to
embedding dimensions need a dedicated migration and corresponding reindexing.

## Source map

- [Migration inventory](../migrations/manifest.json), [SQL directory](../migrations/)
- [Runner](../app/src/migrate.py), [verification](../migrations/999_verify_schema.sql)
- [Analysis versioning](../migrations/014_meeting_analyses.sql), [vector keys](../migrations/021_meeting_vector_chunks.sql)
- [Queue state](../migrations/022_ai_job_executions.sql), [proposal constraints](../migrations/033_proposals.sql)
