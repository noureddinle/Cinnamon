from __future__ import annotations

from hmac import compare_digest

from fastapi import HTTPException, Security, status
from fastapi.security import APIKeyHeader

from src.core.config import settings

_internal_api_key = APIKeyHeader(
    name="X-Internal-API-Key",
    auto_error=False,
)


async def authenticate_internal_request(
    api_key: str | None = Security(_internal_api_key),
) -> None:
    configured_key = settings.internal_api_key

    if configured_key is None:
        if settings.environment in {
            "development",
            "test",
        }:
            return

        raise HTTPException(
            status_code=(status.HTTP_503_SERVICE_UNAVAILABLE),
            detail={
                "code": "authentication_not_configured",
                "message": ("Internal API authentication is not configured."),
            },
        )

    if api_key is None:
        raise HTTPException(
            status_code=(status.HTTP_401_UNAUTHORIZED),
            detail={
                "code": "missing_api_key",
                "message": ("Internal API key is required."),
            },
        )

    expected = configured_key.get_secret_value()

    if not compare_digest(
        api_key,
        expected,
    ):
        raise HTTPException(
            status_code=(status.HTTP_401_UNAUTHORIZED),
            detail={
                "code": "invalid_api_key",
                "message": ("Invalid internal API key."),
            },
        )
