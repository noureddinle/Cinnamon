# Cinnamon — PostgreSQL Migration Pack

I keep Cinnamon's application schema in SQL migrations targeting PostgreSQL
with pgvector. The pack defines 33 application tables; the runner adds its own
`schema_migrations` bookkeeping table.

See the [data model guide](../docs/data-model.md) for the full table inventory,
relationship diagram, versioning rules, and current Python persistence paths.
The [project overview](../README.md) connects the schema to the AI workflows.

## Principles

- One table per numbered `.sql` migration.
- Foreign keys use explicit `ON DELETE` behavior.
- Tenant-scoped tables are keyed/indexed by `workspace_id`.
- Soft-delete is used where product records may need recovery/history.
- Secret material is stored only as hashes or encrypted ciphertext.
- AI hidden reasoning / chain-of-thought is never persisted.
- `meeting_vector_chunks.embedding` is `VECTOR(1024)` for the current BGE-M3 embedding design.
- GCP resources (buckets, IAM, service accounts, etc.) are **not** created here; they are provisioned through Terraform.
- Application migrations own PostgreSQL tables only.

## Execution

Run the migration runner from `app/` with `VECTOR_DATABASE_URL` set:

```bash
uv run python -m src.migrate
```

It applies each file once, in lexical order, and records it in
`schema_migrations` with a checksum; editing an applied file stops the run.
`999_verify_schema.sql` is not recorded and checks the schema after every run.
The `migrations` image runs the same command as a Cloud Run job.

## Migration order

000 extensions/helper trigger  
001-006 identity, tenancy, integrations  
007-012 meetings, speakers, transcripts  
013-020 AI runs, analyses, notes, decisions, actions, topics  
021 vector chunks  
022 AI job queue  
023-025 AI chat and grounding sources  
026 calendar synchronization  
027-028 billing and usage  
029 audit log  
030-031 webhooks  
032 API keys  
033 agent proposals  
999 verification

## Important

The HNSW index uses cosine distance:

```sql
embedding vector_cosine_ops
```

and the application can calculate cosine similarity as:

```sql
1 - (embedding <=> $1)
```

If you change embedding models and vector dimensionality, create a dedicated schema migration; do not silently change `VECTOR(1024)`.
