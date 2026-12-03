from __future__ import annotations

from fastapi import FastAPI

from src.api.errors import (
    register_exception_handlers,
)
from src.api.lifespan import (
    manage_lifespan,
)
from src.api.router import (
    api_router,
)
from src.core.config import settings
from src.websocket.endpoint import (
    router as websocket_router,
)
from src.websocket.relay import (
    router as relay_router,
)

app = FastAPI(
    title="Cinnamon",
    version="1.0.0",
    debug=settings.debug,
    lifespan=manage_lifespan,
    docs_url=(None if settings.environment == "production" else "/docs"),
    redoc_url=(None if settings.environment == "production" else "/redoc"),
)


register_exception_handlers(app)


app.include_router(api_router)


# With a speech service, realtime transcription is relayed to it.
app.include_router(relay_router if settings.speech_url else websocket_router)
