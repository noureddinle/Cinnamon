from __future__ import annotations

from datetime import UTC, datetime, timedelta
from uuid import UUID

import jwt
from fastapi import WebSocket

from app.src.core.config import settings
from app.src.core.exceptions import ConfigurationError

_AUDIENCE = "meeting-ai:transcription"
_ISSUER = "software-api"


def _secret() -> str:
    configured = settings.realtime_token_secret
    if configured is None or len(configured.get_secret_value()) < 32:
        raise ConfigurationError("realtime_token_secret must contain at least 32 characters.")
    return configured.get_secret_value()


def create_realtime_token(
    *,
    session_id: str,
    workspace_id: UUID,
    meeting_id: UUID,
    lifetime_seconds: int = 60,
) -> str:
    """Issue a token after the product API has authorized workspace/meeting access."""
    if not 1 <= lifetime_seconds <= 300:
        raise ValueError("Realtime token lifetime must be between 1 and 300 seconds.")
    now = datetime.now(UTC)
    return jwt.encode(
        {
            "sub": session_id,
            "workspaceId": str(workspace_id),
            "meetingId": str(meeting_id),
            "iat": now,
            "exp": now + timedelta(seconds=lifetime_seconds),
            "aud": _AUDIENCE,
            "iss": _ISSUER,
        },
        _secret(),
        algorithm="HS256",
    )


async def authenticate_realtime(websocket: WebSocket, session_id: str) -> bool:
    try:
        secret = _secret()
    except ConfigurationError:
        await websocket.close(code=1013, reason="Realtime authentication is not configured.")
        return False
    token = websocket.query_params.get("token")
    if not token:
        await websocket.close(code=1008, reason="Realtime token is required.")
        return False
    try:
        claims = jwt.decode(
            token,
            secret,
            algorithms=["HS256"],
            audience=_AUDIENCE,
            issuer=_ISSUER,
            options={"require": ["sub", "exp", "iat", "aud", "iss", "workspaceId", "meetingId"]},
        )
        UUID(claims["workspaceId"])
        UUID(claims["meetingId"])
    except (jwt.InvalidTokenError, ValueError, TypeError):
        await websocket.close(code=1008, reason="Invalid realtime token.")
        return False
    if claims["sub"] != session_id:
        await websocket.close(code=1008, reason="Token belongs to a different session.")
        return False
    return True
