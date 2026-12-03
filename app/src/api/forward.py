"""
Speech requests forwarded to the speech service.

Used by the API when speech_url is set: the API has no speech models, so these
routes pass the request body through unchanged and return the speech service's
response. The speech service validates the request.
"""

from __future__ import annotations

import httpx
from fastapi import APIRouter, Request, Response

from src.core.config import settings
from src.core.exceptions import ConfigurationError, SpeechUnavailableError

SPEECH_PATHS = ("/stt/transcribe", "/speakers/detect")

_FORWARDED_HEADERS = ("content-type", "content-length")


def speech_base_url() -> str:
    if not settings.speech_url:
        raise ConfigurationError("speech_url is required to forward speech requests.")
    return settings.speech_url


async def forward_to_speech(request: Request) -> Response:
    headers = {name: value for name in _FORWARDED_HEADERS if (value := request.headers.get(name))}

    if settings.internal_api_key is not None:
        headers["X-Internal-API-Key"] = settings.internal_api_key.get_secret_value()

    try:
        async with httpx.AsyncClient(timeout=settings.speech_timeout_seconds) as client:
            upstream = await client.post(
                f"{speech_base_url()}{request.url.path}",
                content=request.stream(),
                headers=headers,
            )
    except httpx.HTTPError as exc:
        raise SpeechUnavailableError("Speech service is unavailable.") from exc

    return Response(
        content=upstream.content,
        status_code=upstream.status_code,
        media_type=upstream.headers.get("content-type"),
    )


router = APIRouter(tags=["Speech"])

for _path in SPEECH_PATHS:
    router.add_api_route(_path, forward_to_speech, methods=["POST"])
