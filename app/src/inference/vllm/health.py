from __future__ import annotations

from time import perf_counter

from src.inferance.vllm.client import vllm_client
from app.src.schemas.health import (
    DependencyHealth,
    ServiceStatus,
)


def _health_url() -> str:
    base_url = vllm_client._client.base_url

    value = str(base_url).rstrip("/")

    if value.endswith("/v1"):
        value = value[:-3]

    return value.rstrip("/") + "/health"


async def check_vllm_health() -> DependencyHealth:
    started = perf_counter()

    try:
        response = await vllm_client.get(_health_url())

        latency = (perf_counter() - started) * 1000

        if response.is_success:
            return DependencyHealth(
                name="vllm",
                status=(ServiceStatus.HEALTHY),
                latency_ms=latency,
            )

        return DependencyHealth(
            name="vllm",
            status=(ServiceStatus.UNHEALTHY),
            latency_ms=latency,
        )

    except Exception:
        latency = (perf_counter() - started) * 1000

        return DependencyHealth(
            name="vllm",
            status=(ServiceStatus.UNHEALTHY),
            latency_ms=latency,
        )
