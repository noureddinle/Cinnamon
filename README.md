# Software

Meeting AI monorepo with shared TypeScript schemas, PostgreSQL/pgvector schema
and database access, and a Python AI service under development.

## Requirements

- Node.js 22 or newer; `.nvmrc` pins the development version to 24.22.1.
- pnpm 10.28.2, as declared in the root `packageManager` field.
- Python 3.12 for work on `apps/evaluation`, managed separately from pnpm.

If pnpm reports an older Node version than `node --version`, check which pnpm
executable is running. Standalone pnpm distributions carry their own Node
runtime. Use a Node-based pnpm installation with the selected Node version so
package engine checks and script execution use the same runtime.

## Install and validate

Run from the repository root:

```bash
pnpm install --frozen-lockfile
pnpm check
```

The root `pnpm-lock.yaml` is the single JavaScript dependency lockfile. Run
`pnpm install` from the root after intentionally changing package dependencies,
and include the resulting lockfile changes with the manifest changes.

| Command | Purpose |
| --- | --- |
| `pnpm build` | Build implemented workspace packages in dependency order |
| `pnpm typecheck` | Typecheck packages with a typecheck script; build first on a fresh checkout |
| `pnpm smoke` | Import built public package entrypoints in their supported module formats |
| `pnpm test` | Run existing workspace tests; build first |
| `pnpm check` | Run build, typecheck, import checks, and tests in that order |
| `pnpm check:python` | Build shared contracts, lint/typecheck Python, and run tests without a database |
| `pnpm check:all` | Run TypeScript checks followed by Python lint, source typechecking, and tests |
| `pnpm test:python:integration` | Run disposable PostgreSQL/pgvector integration tests with `EVALUATION_TEST_DATABASE_URL` |

The smoke checks cover ESM and CommonJS for `@software/types` and
`@software/api-contract`, and ESM for `@software/db`. Contract regression tests
verify invitation response validation and token-hash redaction.

These commands require no database connection, model weights, cloud credentials,
or service environment files. The root check validates the implemented
TypeScript packages. It does not validate Python startup, migrations, model
inference, cloud integrations, or deployment.

## Workspace

| Path | Package or service | Status |
| --- | --- | --- |
| `packages/types` | `@software/types` | Shared runtime-validated entities and value schemas |
| `packages/api-contract` | `@software/api-contract` | HTTP, WebSocket, and event contracts |
| `packages/db` | `@software/db` | Kysely client, generated database types, and SQL migrations; repositories remain to be implemented |
| `packages/infra` | `@software/infrastructure` | Empty infrastructure scaffold |
| `apps/api` | `@software/api` | Empty product API scaffold |
| `apps/evaluation` | Python meeting AI service | Lazy inference loading, shared wire contracts, and batch-worker integration checks |

pnpm discovers JavaScript packages under `apps/*` and `packages/*`. The Python
service has its own `pyproject.toml` and is not a pnpm package. Empty scaffolds
have no placeholder build or test scripts. No root development server is
configured yet.

## Database and configuration

See [the database package](packages/db/README.md) for client usage and code
generation, and [the SQL migration documentation](packages/db/migrations/README.md)
for schema setup. SQL migrations remain the source of truth. Code generation
requires `DATABASE_URL` pointing to a database with those migrations applied.

Keep service environment files local. `.gitignore` excludes `.env*` files while
allowing `.env.example` and `.env.*.example` templates to be versioned. Service
startup and deployment instructions can be added as those implementations become
operational.

See [the Python service guide](apps/evaluation/README.md) for locked installation,
feature extras, HTTP/worker startup, realtime tokens, and disposable database
verification. Python checks require uv and Python 3.12. Model accuracy, actual
cloud delivery, and deployment are separate from these local checks.
# GCP
