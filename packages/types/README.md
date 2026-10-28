# @software/types

Shared runtime-validated TypeScript types for the meeting AI monorepo.

## Boundary

This package contains only independent reusable data elements:

- persisted entities
- entity-specific enums
- independent scalar/value schemas (`uuid.ts`, `date-time.ts`, `json.ts`, etc.)

It intentionally does **not** contain:

- HTTP request/response DTOs
- endpoint payloads
- pagination contracts
- API error contracts
- WebSocket transport messages
- Pub/Sub transport messages
- service commands
- repository interfaces

Those belong in `packages/api-contract` or the owning service.

## Conventions

- Zod 4 is the runtime validation source of truth.
- Each element lives in its own file.
- TypeScript types are inferred from Zod schemas.
- Field names are camelCase.
- PostgreSQL `TIMESTAMPTZ` values are represented as RFC 3339 strings.
- PostgreSQL `DATE` values are represented as ISO dates (`YYYY-MM-DD`).
- PostgreSQL `NUMERIC` values are represented as decimal strings to avoid precision loss.
- PostgreSQL `BYTEA` values are represented as Base64 strings.
- PostgreSQL `BIGINT` values that can exceed JS safe integer range are represented as decimal integer strings.
- Database adapters are responsible for mapping snake_case columns to these camelCase elements.
- Sensitive storage fields are typed here only because they exist as persisted elements; never expose raw hashes/ciphertext through API contracts.

## Example

```ts
import { meetingSchema, type Meeting } from "@software/types";

const meeting: Meeting = meetingSchema.parse(value);
```
