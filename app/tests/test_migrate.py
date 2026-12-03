from __future__ import annotations

import os
import shutil
from urllib.parse import urlsplit, urlunsplit
from uuid import uuid4

import asyncpg
import pytest
import pytest_asyncio
from conftest import MIGRATIONS

from src.migrate import MigrationChangedError, load_migrations, migrate

pytestmark = pytest.mark.integration


@pytest_asyncio.fixture
async def connection():
    url = os.environ.get("CINNAMON_TEST_DATABASE_URL")
    if not url:
        pytest.skip("Set CINNAMON_TEST_DATABASE_URL to enable disposable PostgreSQL tests")

    name = "cinnamon_migrate_" + uuid4().hex
    admin = await asyncpg.connect(url)
    await admin.execute(f'CREATE DATABASE "{name}"')
    value = None

    try:
        value = await asyncpg.connect(urlunsplit(urlsplit(url)._replace(path="/" + name)))
        yield value
    finally:
        if value is not None:
            await value.close()
        await admin.execute(f'DROP DATABASE "{name}" WITH (FORCE)')
        await admin.close()


@pytest.mark.asyncio
async def test_migrations_apply_once_in_order(connection):
    migration_set = load_migrations(MIGRATIONS)

    applied = await migrate(connection, migration_set)

    assert applied == [migration.name for migration in migration_set.migrations]
    assert applied == sorted(applied)
    assert "999_verify_schema.sql" not in applied
    assert await migrate(connection, migration_set) == []
    assert await connection.fetchval("SELECT to_regclass('public.proposals')") == "proposals"


@pytest.mark.asyncio
async def test_changed_migration_stops_the_run(connection, tmp_path):
    directory = tmp_path / "migrations"
    shutil.copytree(MIGRATIONS, directory)
    await migrate(connection, load_migrations(directory))

    changed = directory / "033_proposals.sql"
    changed.write_text(changed.read_text() + "\n-- edited\n")

    with pytest.raises(MigrationChangedError, match=r"033_proposals\.sql"):
        await migrate(connection, load_migrations(directory))
