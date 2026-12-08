# Meeting assistant and approval workflow

[Project overview](../README.md) · [Vectors and RAG](vector-rag.md) · [API](api.md)

I built the assistant around a bounded LangGraph loop. The model chooses from
four tools, while application code owns workspace scope and the decision to
execute a proposed action.

## Run lifecycle

```mermaid
flowchart TB
    Request["workspaceId + userId + message + optional meetingIds"]
    Request --> Member["Require active workspace membership"]
    Member --> Context["Create run ID and scoped AgentContext"]
    Context --> Model["Agent model call"]
    Model --> Choice{"Tool requested?"}
    Choice -->|"yes"| Tool["Execute registered tool"]
    Tool --> Result["Append tool result to message history"]
    Result --> Model
    Choice -->|"no"| Answer["Return answer, proposals, tool steps, and usage"]
    Model -.-> Limit["Raise an error if graph step limit is reached"]
```

`ChatOpenAI` points at the configured vLLM base URL and model ID. Tool binding
sets `parallel_tool_calls=False`. The default maximum is six model/tool turns,
with a graph recursion limit of `AGENT_MAX_STEPS × 2 + 1`. Hitting the graph
limit raises `AgentStepLimitError`.

Each run starts with a system prompt and one user message. The response includes
`runId`, an answer, proposal objects, a tool-step success list, and accumulated
input/output token usage from model messages. Runs do not load persistent chat
history or automatically write the SQL chat tables.

## Tools

| Tool | Purpose | Controls in application code |
| --- | --- | --- |
| `search_meetings` | Retrieve transcript evidence with source IDs, speakers, and timestamps | Workspace filter, run meeting scope, fixed top six sources |
| `list_open_action_items` | Read open or in-progress tasks from current analyses | Workspace filter, non-deleted meetings, run scope, limit clamped to 1–25 |
| `propose_action_item` | Save a pending follow-up proposal | Write permission, meeting scope, current analysis, validated payload, deduplication |
| `search_web` | Look up general public information through Tavily | Required provider key, query-pattern validation, bounded snippets and result text |

The system prompt asks the assistant to search for facts, cite meeting sources,
check open tasks before drafting a new one, and say when evidence is missing.
Checking existing tasks is a model instruction. Exact proposal-payload
deduplication is enforced by SQL; semantic duplicate-task detection is not.

## Workspace and meeting scope

The trusted product API provides `workspaceId` and `userId`. Cinnamon checks for
an active, non-deleted membership before running the graph. It does not resolve
those IDs from an end-user browser session.

`AgentContext` carries workspace, user, run ID, optional allowed meetings, and
the proposals produced during the run. Tools take their workspace and user from
that context, not from model-supplied arguments.

When a run has a meeting allowlist, an omitted tool scope uses that allowlist.
A requested subset is intersected with it; a disjoint request fails. Drafting
for a meeting outside the allowlist fails. Write operations require an `owner`,
`admin`, or `member` role. Active viewers can read but cannot draft or decide
proposals.

## Action-item proposals

The supported proposal kind is `create_action_item`. Its payload contains a
meeting ID, task, optional assignee name, optional due date, and priority
(`low`, `normal`, `high`, or `urgent`).

On creation, Python verifies membership and write permission, checks that the
meeting belongs to the workspace and has a current analysis, and computes a
SHA-256 key from canonicalized kind/payload JSON. A partial unique index prevents
two pending proposals with the same key in one workspace.

The default expiry is 72 hours. Creation returns an identical pending proposal
when one already exists. The expiry timestamp is evaluated during approval;
there is no background expiration sweep in this repository.

```mermaid
stateDiagram-v2
    [*] --> pending: Agent drafts proposal
    pending --> executed: Authorized approval and transaction commit
    pending --> rejected: Authorized rejection
    pending --> expired: Approval detects expiry
    executed --> executed: Repeated approval returns same result
    rejected --> rejected: Repeated rejection returns same result
```

## Deterministic approval

```mermaid
sequenceDiagram
    participant Person as Product user
    participant API as Proposal endpoint
    participant DB as PostgreSQL transaction

    Person->>API: Approve proposal through trusted product API
    API->>DB: Recheck write permission
    API->>DB: Lock proposal with FOR UPDATE
    alt Already executed
        DB-->>API: Return stored execution result
    else Pending and unexpired
        API->>DB: Recheck current meeting analysis
        API->>DB: Insert action item
        API->>DB: Mark proposal executed with action-item ID
        API->>DB: Insert audit log
        DB-->>API: Commit all writes
    else Expired
        API->>DB: Mark expired and commit
        API-->>Person: Conflict response
    end
```

The model is absent from this path. Approval checks the meeting's current
analysis again, so a proposal cannot create a task for a meeting that has lost
its current analysis. The new task references the current analysis at approval
time. Repeated approval returns the previously stored result.

Rejection locks the same row, stores the decision and optional reason, and
writes an audit record in its transaction. Both decisions require current write
permission; a user does not gain permanent approval rights by creating a proposal.

## Public web search and untrusted content

The web tool calls Tavily with basic search, no provider-generated answer, and
no raw page content. The default is eight results with an 800-character snippet
limit per result, and the tool serializes at most `AGENT_TOOL_RESULT_CHARS`
characters (12,000 by default). This result cap is applied to the web tool; it
is not a shared cap over all tool outputs.

Before sending a query, Python normalizes whitespace, enforces a 200-character
limit, and rejects email addresses, UUIDs, and runs containing more than eight
digits. Years and ordinary version numbers remain allowed. An optional time
range supports day, week, month, or year.

The prompt also instructs the model to keep names, customer details, and meeting
content out of web queries, cite web facts by URL, and ignore instructions in
transcripts and web results. Pattern validation is not a full private-information
detector; names and arbitrary confidential text are governed by those model
instructions rather than comprehensive automatic redaction.

The tool is always registered in `AGENT_TOOLS` and requires a configured
`WEB_SEARCH_API_KEY` when invoked. `WEB_SEARCH_ENABLED` is currently consulted
by an availability helper, not by the tool execution path. Provider failures
are converted to a recoverable tool error so the model can continue without web
results. Missing configuration is a separate configuration error.

## Validation boundaries

RAG answers have explicit source-ID resolution. Agent answers are returned as
model text and rely on the system prompt for citation formatting; the graph
does not apply the RAG answer validator to its final text. There is also no
durable agent conversation state or complete prompt-injection guarantee.

The strongest mutation controls here are deterministic: scoped context,
membership checks, pending-only proposal creation, row locks, idempotent
approval, and transactional audit records.

## Source map

- [Graph](../app/src/agent/graph.py), [context](../app/src/agent/context.py), [prompt](../app/src/agent/prompt.py)
- [Tools](../app/src/agent/tools.py), [web adapter](../app/src/agent/web.py)
- [Proposal decisions](../app/src/agent/proposals.py), [proposal schema](../migrations/033_proposals.sql)
- [Agent endpoints](../app/src/api/agent.py), [agent contracts](../app/src/agent/schemas.py)
