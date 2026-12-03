from __future__ import annotations

from fastapi import (
    APIRouter,
    Depends,
)

from src.api.agent import (
    router as agent_router,
)
from src.api.analyze import (
    router as meeting_router,
)
from src.api.answer import (
    router as rag_router,
)
from src.api.authentication import (
    authenticate_internal_request,
)
from src.api.forward import (
    router as speech_forward_router,
)
from src.api.health import (
    router as health_router,
)
from src.api.speaker import (
    router as speakers_router,
)
from src.api.transcribe import (
    router as stt_router,
)
from src.core.config import settings

api_router = APIRouter()
api_router.include_router(health_router)

v1_router = APIRouter(
    prefix="/v1",
    dependencies=[Depends(authenticate_internal_request)],
)
if settings.speech_url:
    # Speech models run on the speech service; forward to it.
    v1_router.include_router(speech_forward_router)
else:
    v1_router.include_router(stt_router)
    v1_router.include_router(speakers_router)
v1_router.include_router(meeting_router)
v1_router.include_router(rag_router)
v1_router.include_router(agent_router)

api_router.include_router(v1_router)
