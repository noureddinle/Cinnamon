from __future__ import annotations

from fastapi import (
    APIRouter,
    Depends,
)

from app.src.api.analyze import (
    router as meeting_router,
)
from app.src.api.answer import (
    router as rag_router,
)
from app.src.api.authentication import (
    authenticate_internal_request,
)
from app.src.api.health import (
    router as health_router,
)
from app.src.api.speaker import (
    router as speakers_router,
)
from app.src.api.transcribe import (
    router as stt_router,
)
from app.src.api.agent import (
    router as agent_router,
)

api_router = APIRouter()
api_router.include_router(health_router)

v1_router = APIRouter(
    prefix="/v1",
    dependencies=[Depends(authenticate_internal_request)],
)
v1_router.include_router(stt_router)
v1_router.include_router(speakers_router)
v1_router.include_router(meeting_router)
v1_router.include_router(rag_router)
v1_router.include_router(agent_router)

api_router.include_router(v1_router)
