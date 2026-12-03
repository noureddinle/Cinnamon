from __future__ import annotations

from time import perf_counter

from app.src.schemas.health import (
    DependencyHealth,
    ServiceStatus,
)
from app.src.vector.connection import (
    vector_database,
)


async def check_vector_health() -> DependencyHealth:
    started = perf_counter()

    try:
        async with vector_database.connection() as connection:
            await connection.fetchval("SELECT 1")

        status = ServiceStatus.HEALTHY

    except Exception:
        status = ServiceStatus.UNHEALTHY

    latency_ms = (perf_counter() - started) * 1000

    return DependencyHealth(
        name="vector_database",
        status=status,
        latency_ms=latency_ms,
    )
