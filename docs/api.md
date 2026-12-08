# API reference

[Project overview](../README.md) · [Agent](agents.md) · [Configuration](configuration.md)

I expose AI capabilities through internal FastAPI endpoints. The examples below
use illustrative IDs and meeting content; they are contract examples, not
recorded model responses. Database-backed calls need matching records.

## Authentication and conventions

- Send `X-Internal-API-Key` on `/v1` requests when `INTERNAL_API_KEY` is configured.
- Development and test allow an absent configured key. Staging rejects internal
  requests without configuration; production settings require a key at startup.
- Health endpoints are outside the `/v1` key dependency. Cloud Run IAM may still
  require an authorized caller at the infrastructure boundary.
- JSON uses camelCase. Unknown fields are forbidden by shared Pydantic schemas.
  Python construction also accepts snake_case.
- Timestamps are ISO 8601 values; audio offsets are seconds; IDs are UUIDs unless
  a field explicitly uses a session or chunk string.
- `/docs` and `/redoc` are enabled outside production. The default
  `/openapi.json` endpoint is not explicitly disabled by the application.

The product API authenticates end users and supplies authorized scope. The
internal key is service authentication, not an end-user identity. Direct RAG and
analysis endpoints do not independently authorize a browser user. Agent and
proposal endpoints additionally check the supplied user's workspace membership.

## Routes

| Method | Path | Input | Result |
| --- | --- | --- | --- |
| GET | `/health/live` | None | Process liveness |
| GET | `/health/ready` | None | PostgreSQL and vLLM health; 503 if either is unhealthy |
| POST | `/v1/stt/transcribe` | Multipart audio | Timestamped transcript |
| POST | `/v1/speakers/detect` | Multipart audio | Anonymous speaker turns |
| POST | `/v1/meetings/analyze` | `MeetingAnalysisRequest` | Title, summary, decisions, action items, topics |
| POST | `/v1/meetings/enhance-notes` | `EnhanceNotesRequest` | Markdown and supporting segment IDs |
| POST | `/v1/rag/answer` | `RAGQuestionRequest` | Grounded answer, sources, and usage |
| POST | `/v1/agent/runs` | `AgentRunRequest` | Answer, proposals, tool steps, and usage |
| GET | `/v1/agent/proposals/{proposal_id}` | `workspaceId` and `userId` query parameters | Proposal |
| POST | `/v1/agent/proposals/{proposal_id}/approve` | `ProposalDecisionRequest` | Executed proposal or existing result |
| POST | `/v1/agent/proposals/{proposal_id}/reject` | `ProposalDecisionRequest` | Rejected proposal |
| WS | `/ws/transcription/{session_id}?token=...` | Signed token, JSON controls, binary audio | Live transcript events |

The speech application exposes `/health/live`, the two speech HTTP routes, and
the transcription WebSocket. It does not expose meeting, RAG, agent, or readiness
routes. With `SPEECH_URL`, the main API forwards multipart bodies unchanged and
adds its configured internal key to upstream HTTP requests. Both WebSocket
endpoints validate the session token; WebSockets do not use the HTTP key dependency.

## Transcription

Required multipart field: `audio`. Optional fields: `language`,
`wordTimestamps` (default `true`), and `vadEnabled` (default `true`).

```bash
curl --request POST http://127.0.0.1:8000/v1/stt/transcribe \
  --header "X-Internal-API-Key: ${INTERNAL_API_KEY}" \
  --form 'audio=@meeting.wav' \
  --form 'language=en' \
  --form 'wordTimestamps=true' \
  --form 'vadEnabled=true'
```

Use a locally configured key; omit the header for keyless development. A
representative response shape is:

```json
{
  "language": "en",
  "languageProbability": 0.98,
  "duration": 12.0,
  "text": "Alex will send the launch checklist.",
  "segments": [
    {
      "id": 0,
      "start": 1.2,
      "end": 4.8,
      "text": "Alex will send the launch checklist.",
      "speaker": null,
      "words": []
    }
  ]
}
```

The transcription route alone does not perform diarization. The batch worker
combines the two capabilities.

## Speaker detection

Required multipart field: `audio`. Optional integer fields are `numSpeakers`,
`minSpeakers`, and `maxSpeakers` (1–20 when supplied).

```bash
curl --request POST http://127.0.0.1:8000/v1/speakers/detect \
  --header "X-Internal-API-Key: ${INTERNAL_API_KEY}" \
  --form 'audio=@meeting.wav' \
  --form 'numSpeakers=2'
```

The response contains `speakerCount` and `turns`; each turn has `speaker`,
`start`, and `end`.

## Meeting analysis

Request body for `POST /v1/meetings/analyze`:

```json
{
  "meeting": {
    "meetingId": "33333333-3333-4333-8333-333333333333",
    "title": "Launch planning",
    "startedAt": "2026-12-08T10:00:00Z",
    "participants": [{"name": "Alex", "speakerId": "SPEAKER_00"}]
  },
  "transcript": [
    {
      "id": 0,
      "start": 1.2,
      "end": 4.8,
      "text": "I will send the launch checklist.",
      "speaker": "SPEAKER_00"
    }
  ],
  "userNotes": "Confirm the checklist owner."
}
```

The transcript must contain at least one segment. The response has `meetingId`,
`title`, `summary`, `decisions`, `actionItems`, and `topics`. Summary contains
`overview`, `keyPoints`, and `sourceSegmentIds`; extracted items also carry
supporting segment IDs. This route returns analysis without persisting product
analysis rows.

For `POST /v1/meetings/enhance-notes`, use the same meeting/transcript structure
with a required, nonempty `userNotes`. The response is `markdown` plus
`sourceSegmentIds`.

## Retrieval-augmented answers

Request body for `POST /v1/rag/answer`:

```json
{
  "workspaceId": "22222222-2222-4222-8222-222222222222",
  "question": "Who agreed to send the launch checklist?",
  "meetingIds": ["33333333-3333-4333-8333-333333333333"],
  "topK": 8,
  "minScore": 0.25
}
```

`question` supports 2–4,000 characters. `meetingIds` is optional; omit it to
search the workspace. `topK` supports 1–20. Similarity thresholds support -1 to
1 and are retrieval scores, not answer-confidence probabilities.

A representative response shape is:

```json
{
  "answer": "Alex agreed to send the launch checklist. [S1]",
  "sources": [
    {
      "sourceId": "S1",
      "chunkId": "33333333-3333-4333-8333-333333333333:0",
      "meetingId": "33333333-3333-4333-8333-333333333333",
      "sequence": 0,
      "text": "SPEAKER_00: Alex will send the launch checklist.",
      "start": 1.2,
      "end": 4.8,
      "speakers": ["SPEAKER_00"],
      "segmentIds": [0],
      "score": 0.82
    }
  ],
  "usage": {"inputTokens": 420, "outputTokens": 24}
}
```

The response returns cited sources, which can be fewer than `topK`. No relevant
evidence produces a normal response with an explanatory answer and empty sources.

## Agent runs and decisions

Request body for `POST /v1/agent/runs`:

```json
{
  "workspaceId": "22222222-2222-4222-8222-222222222222",
  "userId": "44444444-4444-4444-8444-444444444444",
  "message": "Find any agreed follow-up about the launch checklist and draft a task.",
  "meetingIds": ["33333333-3333-4333-8333-333333333333"]
}
```

`message` supports 2–4,000 characters. When supplied, `meetingIds` has 1–50 IDs
and limits the run's meeting tools. The response contains `runId`, `answer`,
`proposals`, `steps` (`tool` and `ok`), and `usage`.

Read a proposal with both query parameters:

```text
GET /v1/agent/proposals/<proposal-id>?workspaceId=<workspace-id>&userId=<user-id>
```

Request body for the approval or rejection endpoint:

```json
{
  "workspaceId": "22222222-2222-4222-8222-222222222222",
  "userId": "44444444-4444-4444-8444-444444444444",
  "reason": "Reviewed the proposed follow-up."
}
```

`reason` is optional and stored for rejection; approval does not use it. A
proposal response includes `id`, `workspaceId`, `agentRunId`, `kind`, `status`,
`summary`, `payload`, `expiresAt`, `createdAt`, `decidedAt`, and
`resultEntityId`. See the [agent guide](agents.md) for state and permission rules.

## Error responses

Application, request-validation, and HTTP exceptions use this envelope:

```json
{
  "code": "invalid_api_key",
  "message": "Invalid internal API key.",
  "details": null
}
```

| HTTP status | Typical condition |
| --- | --- |
| 400 | Invalid audio input |
| 401 | Missing or invalid configured internal key |
| 403 | Workspace membership or role denied |
| 404 | Proposal missing from the specified workspace |
| 409 | Proposal cannot be decided in its current state, or is expired |
| 413 | Uploaded audio exceeds the size limit |
| 422 | Invalid request or token-budget overflow |
| 502 | Other AI adapter/model-response errors, including agent step-limit errors |
| 503 | Missing feature configuration, unavailable model/speech/search service, or failed readiness |
| 504 | LLM timeout |

Unexpected exceptions outside the registered application handlers may use
FastAPI's generic server-error response.

## Realtime token contract

Connect to `/ws/transcription/{session_id}?token=<signed-token>`. The token uses
HS256 and a shared `REALTIME_TOKEN_SECRET` of at least 32 characters. Required
claims are `sub`, `iat`, `exp`, `aud`, `iss`, `workspaceId`, and `meetingId`.

| Claim | Requirement |
| --- | --- |
| `sub` | Must equal the URL session ID |
| `iss` | `cinnamon-api` |
| `aud` | `cinnamon:transcription` |
| `workspaceId`, `meetingId` | Valid UUID strings |
| `iat`, `exp` | Token timing claims validated at connection |

`create_realtime_token` signs this format with a default 60-second lifetime and
allows 1–300 seconds. The product API must authorize meeting access before
issuing a token. Cinnamon has no token-issuance HTTP route. Expiry is checked
during the handshake; it does not impose continuous membership reauthorization
on an accepted connection.

## WebSocket messages

Send this JSON control message first:

```json
{
  "type": "start",
  "language": "en",
  "audioFormat": "pcm_s16le",
  "sampleRate": 16000,
  "channels": 1,
  "flushSeconds": 3.0
}
```

Wait for `ready`, then send binary mono PCM16 frames. Encoded WebM, WAV headers,
or browser MediaRecorder blobs are not the binary wire format.

| Direction | Type | Important fields |
| --- | --- | --- |
| Client → server | `start` | `language`, `audioFormat`, `sampleRate`, `channels`, `flushSeconds` |
| Server → client | `ready` | `sessionId`, `connectionId`, `audioFormat`, `sampleRate`, `channels` |
| Server → client | `transcript` | `chunk` with `sessionId`, `sequence`, `text`, `start`, `end`, `isFinal` |
| Client → server | `ping` | Optional `requestId` |
| Server → client | `pong` | Echoed `requestId` |
| Client → server | `stop` | Flushes buffered audio |
| Server → client | `stopped` | `sessionId`, followed by a normal close |
| Server → client | `error` | `code`, `message`, `retryable` |

Example transcript event:

```json
{
  "type": "transcript",
  "chunk": {
    "sessionId": "launch-session",
    "sequence": 0,
    "text": "Let's review the launch checklist.",
    "start": 0.0,
    "end": 3.0,
    "isFinal": true
  }
}
```

Common close codes are 1000 for a normal stop, 1001 for idle timeout, 1003 for an
unsupported sample rate, 1008 for invalid authentication or a duplicate session,
1009 for an oversized frame, 1011 for inference failure, and 1013 for unavailable
authentication/speech service or backpressure. Authentication closes occur
before acceptance; a client's WebSocket library may surface a failed handshake
instead of an accepted-session close event.

## Source map

- [Routes](../app/src/api/router.py), [authentication](../app/src/api/authentication.py), [errors](../app/src/api/errors.py)
- [Shared JSON conventions](../app/src/schemas/common.py), [request/response schemas](../app/src/schemas/)
- [WebSocket authentication](../app/src/websocket/auth.py), [messages](../app/src/schemas/websocket.py)
- [Speech forwarding](../app/src/api/forward.py), [realtime relay](../app/src/websocket/relay.py)
