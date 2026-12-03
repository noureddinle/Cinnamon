from __future__ import annotations

from fastapi import FastAPI

from app.src.api.errors import (
    register_exception_handlers,
)
from app.src.api.lifespan import (
    manage_lifespan,
)
from app.src.api.router import (
    api_router,
)
from app.src.core.config import settings
from app.src.websocket.endpoint import (
    router as websocket_router,
)

app = FastAPI(
    title="Meeting Engine",
    version="1.0.0",
    debug=settings.debug,
    lifespan=manage_lifespan,
    docs_url=(None if settings.environment == "production" else "/docs"),
    redoc_url=(None if settings.environment == "production" else "/redoc"),
)


register_exception_handlers(app)


app.include_router(api_router)


app.include_router(websocket_router)
