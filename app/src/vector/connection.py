from __future__ import annotations

import asyncio
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

import asyncpg
from pgvector.asyncpg import register_vector

from app.src.core.config import settings
from app.src.core.exceptions import ConfigurationError


async def _initialize_connection(
    connection: asyncpg.Connection,
) -> None:
    """
    Register pgvector codecs on every connection created
    by the asyncpg pool.
    """

    await register_vector(connection)


class VectorDatabase:
    def __init__(self) -> None:
        self._pool: asyncpg.Pool | None = None

        self._lock = asyncio.Lock()

    @property
    def connected(self) -> bool:
        return self._pool is not None

    async def connect(self) -> None:
        async with self._lock:
            if self._pool is not None:
                return

            try:
                self._pool = await asyncpg.create_pool(
                    dsn=(settings.vector_database_url.get_secret_value()),
                    min_size=(settings.vector_pool_min_size),
                    max_size=(settings.vector_pool_max_size),
                    command_timeout=(settings.vector_command_timeout_seconds),
                    init=(_initialize_connection),
                )

            except Exception as exc:
                raise ConfigurationError("Failed to connect to the vector database.") from exc

    async def close(self) -> None:
        async with self._lock:
            pool = self._pool

            self._pool = None

        if pool is not None:
            await pool.close()

    @asynccontextmanager
    async def connection(
        self,
    ) -> AsyncIterator[asyncpg.pool.PoolConnectionProxy]:
        pool = self._pool

        if pool is None:
            raise RuntimeError("Vector database has not been connected.")

        async with pool.acquire() as connection:
            yield connection


vector_database = VectorDatabase()
