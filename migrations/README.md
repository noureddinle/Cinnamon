# Meeting AI — PostgreSQL Migration Pack

This pack targets PostgreSQL with pgvector.

## Principles

- One table per numbered `.sql` migration.
- Foreign keys use explicit `ON DELETE` behavior.
- Tenant-scoped tables are keyed/indexed by `workspace_id`.
- Soft-delete is used where product records may need recovery/history.
- Secret material is stored only as hashes or encrypted ciphertext.
- AI hidden reasoning / chain-of-thought is never persisted.
- `meeting_vector_chunks.embedding` is `VECTOR(1024)` for the current BGE-M3 embedding design.
- GCP resources (Pub/Sub, buckets, IAM, service accounts, etc.) are **not** created here; they are provisioned through Terraform.
- Application migrations own PostgreSQL tables only.

## Execution

Run files in lexical order. Example on Linux/macOS:

```bash
for f in migrations/*.sql; do
  psql "$DATABASE_URL" -v ON_ERROR_STOP=1 -f "$f"
done
```

PowerShell:

```powershell
Get-ChildItem .\migrations\*.sql |
  Sort-Object Name |
  ForEach-Object {
    psql $env:DATABASE_URL -v ON_ERROR_STOP=1 -f $_.FullName
    if ($LASTEXITCODE -ne 0) { throw "Migration failed: $($_.Name)" }
  }
```

`999_verify_schema.sql` is optional but recommended after a fresh install.

## Migration order

000 extensions/helper trigger  
001-006 identity, tenancy, integrations  
007-012 meetings, speakers, transcripts  
013-020 AI runs, analyses, notes, decisions, actions, topics  
021 vector chunks  
022 async AI job execution state  
023-025 AI chat and grounding sources  
026 calendar synchronization  
027-028 billing and usage  
029 audit log  
030-031 webhooks  
032 API keys  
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
