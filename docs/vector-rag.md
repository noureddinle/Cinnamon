# Vectors and retrieval-augmented generation

[Project overview](../README.md) · [Processing](processing.md) · [Agent](agents.md)

I use transcript embeddings to find meeting passages by meaning, then supply
those passages as evidence for an answer. Indexing and answering are separate
workflows connected through `meeting_vector_chunks`.

## Indexing pipeline

```mermaid
flowchart LR
    Transcript["Speaker-labeled segments"] --> Split["Split oversized segments"]
    Split --> Group["Group by token budget, gaps, and speaker boundaries"]
    Group --> Overlap["Add bounded overlap"]
    Overlap --> Metadata["Keep times, speakers, and segment IDs"]
    Metadata --> Embed["BGE-M3 document embeddings"]
    Embed --> Sync["Delete stale chunks + upsert current chunks"]
    Sync --> DB[("pgvector · VECTOR 1024")]
```

### Chunk construction

Chunks use the embedding model's tokenizer. I count the formatted text,
including speaker labels, rather than estimating token length from characters.

| Option | Default | Purpose |
| --- | --- | --- |
| `targetTokens` | 350 | Prefer a boundary after this size when a speaker changes or a gap is at least one second |
| `maxTokens` | 500 | Hard limit, including overlap and formatting |
| `minTokens` | 100 | Merge a small final group into its predecessor when the result fits |
| `overlapTokens` | 60 | Carry a bounded tail from the preceding group |
| `maxGapSeconds` | 8 | Start a new group across a larger silence |

Oversized segments are split at sentence boundaries where possible, followed by
a hard token split when necessary. Subsegment times are interpolated by token
weight; they are approximate positions within the original segment. Speaker
formatting groups consecutive text under the same label.

Every final chunk retains sequence, text, start/end time, token count, speakers,
source segment IDs, and overlap segment IDs. The builder checks the hard token
limit before returning. Chunking options are a Python contract, not environment
variables in the current settings model.

### Embeddings

The default model is `BAAI/bge-m3` with 1,024 dimensions and normalized vectors.
Document indexing calls `encode_document`; question retrieval calls
`encode_query`. Inference runs outside the event loop, and the output is checked
for shape, dimensionality, count, and finite numeric values before storage.

I persist the model ID with each chunk and filter retrieval by the query model.
Changing the model requires reindexing. Changing dimensions also requires a SQL
migration because the column is explicitly `VECTOR(1024)`.

### Vector storage

The primary key is `(workspace_id, meeting_id, chunk_id)`. Batch chunk IDs use
`<meeting-id>:<sequence>`, so repeated processing can update the same chunk slots.
A unique index also covers workspace, meeting, embedding model, and sequence.

`sync_meeting_chunks` validates all incoming vectors, deletes obsolete chunk IDs,
and upserts the supplied chunks in one transaction. An empty chunk list deletes
all vector chunks for that workspace and meeting. The module also provides an
explicit `delete_meeting_chunks` function; no public vector-management route is
registered.

The schema defines an HNSW index with `vector_cosine_ops`. Search orders by
cosine distance and returns similarity as:

```sql
1 - (embedding <=> $1) AS score
```

Whether PostgreSQL chooses the index depends on its query plan and data. This
repository does not include retrieval-scale benchmark results.

## Question-answering pipeline

```mermaid
flowchart TB
    Question["Question + workspace + optional meetings"] --> Query["Embed query"]
    Query --> Search["Cosine search with scope and model filters"]
    Search --> Select["Remove duplicate and overlapping candidates"]
    Select --> Evidence{"Relevant sources?"}
    Evidence -->|"no"| Empty["Return insufficient-evidence response"]
    Evidence -->|"yes"| Context["Label sources and fit token budget"]
    Context --> LLM["Generate structured answer + source IDs"]
    LLM --> Validate["Validate JSON and resolve supplied source IDs"]
    Validate --> Response["Answer + cited source metadata + token usage"]
```

### Retrieval and scope

`RAGQuestionRequest` requires `workspaceId` and a question. Optional `meetingIds`
restricts the search. `topK` defaults to 8 and supports 1–20. `minScore`
defaults to the configured threshold of 0.25 when omitted.

The retriever requests `min(topK × 3, 50)` candidates because source selection
can remove redundant hits. The SQL filters by workspace, optional meeting IDs,
embedding model, and minimum similarity before returning ranked candidates.

The direct RAG route trusts the authorized product API to supply the correct
workspace and meeting scope. It has no `userId` membership check. The agent
adds a workspace membership check and narrows tool requests to its run scope.

Vector search does not join the `meetings` soft-delete flag. The product's
deletion flow must coordinate vector cleanup or prevent access to deleted
meetings; passing an authorized scope remains part of that integration.

### Source selection

Candidates already arrive in similarity order. Selection removes repeated text
using a whitespace-normalized lowercase fingerprint. Within a meeting, a
candidate is redundant when the Jaccard overlap of segment IDs with a selected
chunk is at least 0.75.

Selected sources get local IDs such as `S1` and `S2`. These IDs are specific to
the retrieval response, not permanent database identifiers. Each source includes
the underlying chunk and meeting IDs, sequence, text, time range, speakers,
segment IDs, and similarity score.

### Context and token budgets

I format evidence as labeled `<source>` blocks. Each block includes its meeting,
time range, speakers, and text. The LLM tokenizer enforces these default budgets:

| Budget | Default |
| --- | --- |
| Total evidence context | 12,000 tokens |
| Maximum per source block | 2,500 tokens |
| Answer generation | 1,800 tokens |
| Safety margin | 2,048 tokens |

The truncator preserves a head and tail within its token allowance. The answer
path checks the full chat-template token count plus output reservation and
safety margin against `LLM_CONTEXT_LIMIT`. Settings validation also checks
that the configured RAG reservations fit the overall limit.

`core/token.py` contains a reusable priority allocator, but the current RAG path
uses `rag/context.py` and the vLLM tokenizer directly. The agent has its own turn
limit and does not use that allocator for its full tool history.

### Answer validation

The prompt asks the model to use only supplied evidence, cite it as `[S1]`, and
treat source content as untrusted text. Structured output contains `answer` and
`source_ids`. Python validates the JSON, rejects unknown source IDs, and
deduplicates the returned source list.

When retrieval returns nothing, the function returns an insufficient-evidence
answer without calling the LLM. It also handles an empty fitted context.

Citation checks establish that returned IDs were supplied to the model. They do
not score whether a claim is supported, require every sentence to have a
citation, or compare inline citations against `source_ids`. These remain answer
quality concerns for evaluation.

## Source map

- [Chunk construction](../app/src/chunking/chunks.py), [chunk options](../app/src/schemas/chunking.py)
- [Document embeddings](../app/src/embedding/documents.py), [query embeddings](../app/src/embedding/query.py)
- [Vector synchronization](../app/src/vector/sync.py), [similarity search](../app/src/vector/search.py)
- [Retrieval](../app/src/rag/retrieve.py), [source selection](../app/src/rag/sources.py)
- [Context builder](../app/src/rag/context.py), [answer validation](../app/src/rag/answer.py)
- [Vector schema](../migrations/021_meeting_vector_chunks.sql)
