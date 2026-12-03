from __future__ import annotations

import logging
from typing import Any

from fastapi import FastAPI, Request, status
from fastapi.encoders import jsonable_encoder
from fastapi.exceptions import (
    RequestValidationError,
)
from fastapi.responses import JSONResponse
from starlette.exceptions import (
    HTTPException as StarletteHTTPException,
)

from src.core.exceptions import (
    AIError,
    AppError,
    AudioTooLargeError,
    ConfigurationError,
    InvalidAudioError,
    LLMTimeoutError,
    LLMUnavailableError,
    ProposalNotFoundError,
    ProposalStateError,
    SearchUnavailableError,
    SpeechUnavailableError,
    TokenBudgetExceededError,
    WorkspaceAccessError,
)
from src.schemas.api import (
    APIErrorResponse,
)

logger = logging.getLogger(__name__)


def register_exception_handlers(
    app: FastAPI,
) -> None:
    app.add_exception_handler(
        AppError,
        _handle_app_error,
    )

    app.add_exception_handler(
        RequestValidationError,
        _handle_validation_error,
    )

    app.add_exception_handler(
        StarletteHTTPException,
        _handle_http_error,
    )


async def _handle_app_error(
    request: Request,
    exc: Exception,
) -> JSONResponse:
    if not isinstance(exc, AppError):
        raise TypeError("AppError handler received a different exception type.")
    status_code = _status_for_error(exc)

    if status_code >= 500:
        logger.error(
            "Application request failed.",
            extra={
                "path": request.url.path,
                "error_code": exc.code,
                "details": exc.details,
            },
            exc_info=exc,
        )

    response = APIErrorResponse(
        code=exc.code,
        message=exc.message,
        details=(exc.details if exc.details else None),
    )

    return JSONResponse(
        status_code=status_code,
        content=response.model_dump(mode="json"),
    )


async def _handle_validation_error(
    request: Request,
    exc: Exception,
) -> JSONResponse:
    if not isinstance(exc, RequestValidationError):
        raise TypeError("Validation handler received a different exception type.")
    response = APIErrorResponse(
        code="validation_error",
        message=("Request validation failed."),
        details=jsonable_encoder(exc.errors()),
    )

    return JSONResponse(
        status_code=(status.HTTP_422_UNPROCESSABLE_ENTITY),
        content=response.model_dump(mode="json"),
    )


async def _handle_http_error(
    request: Request,
    exc: Exception,
) -> JSONResponse:
    if not isinstance(exc, StarletteHTTPException):
        raise TypeError("HTTP handler received a different exception type.")
    code = "http_error"
    message = "Request failed."
    details: Any | None = None
    detail: Any = exc.detail

    if isinstance(
        detail,
        dict,
    ):
        code = str(
            detail.get(
                "code",
                code,
            )
        )

        message = str(
            detail.get(
                "message",
                message,
            )
        )

        details = detail.get("details")

    elif isinstance(
        detail,
        str,
    ):
        message = detail

    response = APIErrorResponse(
        code=code,
        message=message,
        details=details,
    )

    return JSONResponse(
        status_code=exc.status_code,
        content=response.model_dump(mode="json"),
        headers=exc.headers,
    )


def _status_for_error(
    exc: AppError,
) -> int:
    if isinstance(exc, WorkspaceAccessError):
        return status.HTTP_403_FORBIDDEN

    if isinstance(exc, ProposalNotFoundError):
        return status.HTTP_404_NOT_FOUND

    if isinstance(exc, ProposalStateError):
        return status.HTTP_409_CONFLICT

    if isinstance(
        exc,
        InvalidAudioError,
    ):
        return status.HTTP_400_BAD_REQUEST

    if isinstance(
        exc,
        AudioTooLargeError,
    ):
        return status.HTTP_413_CONTENT_TOO_LARGE

    if isinstance(
        exc,
        TokenBudgetExceededError,
    ):
        return status.HTTP_422_UNPROCESSABLE_ENTITY

    if isinstance(
        exc,
        LLMTimeoutError,
    ):
        return status.HTTP_504_GATEWAY_TIMEOUT

    if isinstance(
        exc,
        (
            LLMUnavailableError,
            SearchUnavailableError,
            SpeechUnavailableError,
        ),
    ):
        return status.HTTP_503_SERVICE_UNAVAILABLE

    if isinstance(
        exc,
        ConfigurationError,
    ):
        return status.HTTP_503_SERVICE_UNAVAILABLE

    if isinstance(
        exc,
        AIError,
    ):
        return status.HTTP_502_BAD_GATEWAY

    return status.HTTP_500_INTERNAL_SERVER_ERROR
