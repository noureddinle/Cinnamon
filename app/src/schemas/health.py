from __future__ import annotations

from enum import StrEnum

from pydantic import Field

from src.schemas.common import BaseSchema


class ServiceStatus(StrEnum):
    HEALTHY = "healthy"
    DEGRADED = "degraded"
    UNHEALTHY = "unhealthy"


class DependencyHealth(BaseSchema):
    name: str
    status: ServiceStatus
    latency_ms: float | None = None


class HealthResponse(BaseSchema):
    service: str = "cinnamon"

    status: ServiceStatus

    dependencies: list[DependencyHealth] = Field(
        default_factory=list,
    )
