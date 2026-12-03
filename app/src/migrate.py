"""
Apply the SQL migrations.

    python -m src.migrate

Files in migrations_dir run once each, in lexical order, and are recorded in
schema_migrations with a checksum. A recorded file that has since changed stops
the run. 999_verify_schema.sql is not recorded: it checks the schema after
every run. An advisory lock keeps concurrent runs from overlapping.
"""

from __future__ import annotations

import asyncio
import hashlib
import logging
from dataclasses import dataclass
from pathlib import Path

import asyncpg

from src.core.config import settings
from src.core.exceptions import ConfigurationError

logger = logging.getLogger(__name__)

VERIFY_FILE = "999_verify_schema.sql"

# Any constant works, as long as every migration run uses the same one.
_LOCK_ID = 7_242_331

_CREATE_TABLE_SQL = """
CREATE TABLE IF NOT EXISTS schema_migrations (
    filename TEXT PRIMARY KEY,
    checksum CHAR(64) NOT NULL,
    applied_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
)
"""


class MigrationChangedError(ConfigurationError):
    code = "migration_changed"


@dataclass(frozen=True, slots=True)
class Migration:
    name: str
    sql: str

    @property
    def checksum(self) -> str:
        return hashlib.sha256(self.sql.encode()).hexdigest()


@dataclass(frozen=True, slots=True)
class MigrationSet:
    migrations: list[Migration]
    verify_sql: str | None


def migrations_dir() -> Path:
    return settings.migrations_dir or Path(__file__).resolve().parents[2] / "migrations"


def load_migrations(directory: Path) -> MigrationSet:
    files = sorted(directory.glob("*.sql"))
    migrations = [
        Migration(name=path.name, sql=path.read_text(encoding="utf-8"))
        for path in files
        if path.name != VERIFY_FILE
    ]

    if not migrations:
        raise ConfigurationError(f"No migrations found in {directory}.")

    verify = directory / VERIFY_FILE

    return MigrationSet(
        migrations=migrations,
        verify_sql=verify.read_text(encoding="utf-8") if verify.is_file() else None,
    )


async def migrate(connection: asyncpg.Connection, migration_set: MigrationSet) -> list[str]:
    """Apply pending migrations and return the files applied by this run."""
    await connection.execute("SELECT pg_advisory_lock($1)", _LOCK_ID)

    try:
        await connection.execute(_CREATE_TABLE_SQL)

        recorded = {
            row["filename"]: row["checksum"]
            for row in await connection.fetch("SELECT filename, checksum FROM schema_migrations")
        }

        applied: list[str] = []

        for migration in migration_set.migrations:
            if migration.name in recorded:
                if recorded[migration.name] != migration.checksum:
                    raise MigrationChangedError(f"{migration.name} changed after it was applied.")
                continue

            logger.info("Applying migration.", extra={"migration": migration.name})

            # Each file manages its own transaction (BEGIN ... COMMIT).
            await connection.execute(migration.sql)
            await connection.execute(
                "INSERT INTO schema_migrations (filename, checksum) VALUES ($1, $2)",
                migration.name,
                migration.checksum,
            )
            applied.append(migration.name)

        if migration_set.verify_sql is not None:
            await connection.execute(migration_set.verify_sql)

        return applied

    finally:
        await connection.execute("SELECT pg_advisory_unlock($1)", _LOCK_ID)


async def main() -> None:
    logging.basicConfig(level=settings.log_level)

    migration_set = await asyncio.to_thread(load_migrations, migrations_dir())

    connection = await asyncpg.connect(settings.vector_database_url.get_secret_value())

    try:
        applied = await migrate(connection, migration_set)
    finally:
        await connection.close()

    logger.info("Migrations complete.", extra={"applied": len(applied)})


if __name__ == "__main__":
    asyncio.run(main())
