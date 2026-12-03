"""
Speech service: transcription, speaker detection and realtime transcription.

    uvicorn src.speech:app --host 0.0.0.0 --port 8090

Runs on the GPU VM next to the worker. The API forwards speech requests here
when speech_url is set.
"""

from __future__ import annotations

from fastapi import APIRouter, Depends, FastAPI

from src.api.authentication import authenticate_internal_request
from src.api.errors import register_exception_handlers
from src.api.health import liveness
from src.api.speaker import router as speakers_router
from src.api.transcribe import router as stt_router
from src.core.config import settings
from src.schemas.health import HealthResponse
from src.websocket.endpoint import router as websocket_router

app = FastAPI(
    title="Cinnamon speech",
    version="1.0.0",
    debug=settings.debug,
    docs_url=(None if settings.environment == "production" else "/docs"),
    redoc_url=(None if settings.environment == "production" else "/redoc"),
)


register_exception_handlers(app)


app.add_api_route(
    "/health/live",
    liveness,
    methods=["GET"],
    response_model=HealthResponse,
    tags=["Health"],
)


v1_router = APIRouter(
    prefix="/v1",
    dependencies=[Depends(authenticate_internal_request)],
)
v1_router.include_router(stt_router)
v1_router.include_router(speakers_router)

app.include_router(v1_router)


app.include_router(websocket_router)
