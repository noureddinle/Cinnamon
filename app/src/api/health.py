from __future__ import annotations

import asyncio

from fastapi import APIRouter, Response

from app.src.core.config import settings
from src.inferance.vllm.health import (
    check_vllm_health,
)
from app.src.schemas.health import (
    HealthResponse,
    ServiceStatus,
)
from app.src.vector.health import (
    check_vector_health,
)

router = APIRouter(
    prefix="/health",
    tags=["Health"],
)


@router.get(
    "/live",
    response_model=HealthResponse,
)
async def liveness() -> HealthResponse:
    return HealthResponse(
        service=settings.service_name,
        status=ServiceStatus.HEALTHY,
        dependencies=[],
    )


@router.get(
    "/ready",
    response_model=HealthResponse,
)
async def readiness(response: Response) -> HealthResponse:
    (
        vllm,
        vector_database,
    ) = await asyncio.gather(
        check_vllm_health(),
        check_vector_health(),
    )

    dependencies = [
        vllm,
        vector_database,
    ]

    healthy = all(dependency.status == ServiceStatus.HEALTHY for dependency in dependencies)

    if not healthy:
        response.status_code = 503

    return HealthResponse(
        service=settings.service_name,
        status=(ServiceStatus.HEALTHY if healthy else ServiceStatus.UNHEALTHY),
        dependencies=dependencies,
    )
