# @software/api-contract

Runtime-safe API contracts for the Meeting AI monorepo, built with Zod.

## Boundary

This package contains transport contracts only:

- REST endpoint request/response schemas
- path/query/form payload schemas
- standardized API errors and cursor pagination
- transcription WebSocket frames
- Pub/Sub job/result events
- outbound webhook event envelope
- endpoint metadata usable by clients and servers

It deliberately does **not** redefine persistent entities. Those come from `@software/types`.
It also contains no business logic, database code, AI implementation, GCP provisioning, or Terraform resources.

## Layout

```text
src/
├── shared/       # transport-wide helpers
├── http/         # REST contracts, grouped by endpoint resource
│   ├── auth/
│   ├── users/
│   ├── workspaces/
│   ├── meetings/
│   ├── notes/
│   ├── action-items/
│   ├── chat/
│   ├── integrations/
│   ├── calendar/
│   ├── billing/
│   ├── webhooks/
│   ├── api-keys/
│   ├── audit/
│   └── internal-ai/
├── websocket/    # realtime protocol contracts
├── events/       # Pub/Sub and webhook envelopes
├── contracts.ts  # endpoint registry
└── index.ts       # public exports
```

## Example

```ts
import {
  createMeetingBodySchema,
  createMeetingContract,
  type InferBody,
  type InferResponse,
} from "@software/api-contract";

type CreateMeetingBody = InferBody<typeof createMeetingContract>;
type CreateMeetingResponse = InferResponse<typeof createMeetingContract>;

const body = createMeetingBodySchema.parse(input);
```

## Design rules

1. Persistent/shared entities belong in `@software/types`.
2. Anything shaped by HTTP, WebSocket, Pub/Sub, or webhook transport belongs here.
3. Secrets stored in entities (`keyHash`, `secretHash`, ciphertext, invitation token hashes) are never exposed by public response contracts.
4. Internal AI endpoints are explicitly marked with `auth: "internal"`.
5. Infrastructure resource creation is not part of this package. GCP resources remain Terraform-managed.
