from __future__ import annotations

from typing import Any

from app.src.schemas.common import BaseSchema


class APIErrorResponse(BaseSchema):
    code: str
    message: str
    details: Any | None = None
