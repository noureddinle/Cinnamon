# `@software/db`

The workspace's Kysely foundation: a PostgreSQL client and generated schema
types. The existing SQL migrations remain the schema source of truth.

## Generate schema types

Point `DATABASE_URL` at a database where the migrations have already been
applied, then run:

```bash
pnpm --filter @software/db db:generate
```

This updates `src/generated/database.ts`. Check for schema drift without
rewriting the file with:

```bash
pnpm --filter @software/db db:generate:check
```

## Create a client

```ts
import { createDatabase } from "@software/db";

const db = createDatabase({
  connectionString: process.env.DATABASE_URL!,
});

try {
  const users = await db.selectFrom("users").selectAll().execute();
} finally {
  await db.destroy();
}
```

The client uses Kysely's camel-case plugin, so TypeScript uses `camelCase`
while PostgreSQL keeps `snake_case`. Repositories can be added later by passing
the typed `db` instance into repository functions or classes.
