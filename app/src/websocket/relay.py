"""
Realtime transcription relayed to the speech service.

Used by the API when speech_url is set. The API authenticates the client, then
passes frames both ways unchanged; the speech service checks the token again.
"""

from __future__ import annotations

import asyncio
import contextlib
import logging
from urllib.parse import quote, urlencode, urlsplit, urlunsplit

from fastapi import APIRouter, WebSocket, WebSocketDisconnect
from websockets.asyncio.client import ClientConnection, connect
from websockets.exceptions import InvalidHandshake

from src.api.forward import speech_base_url
from src.websocket.auth import authenticate_realtime

logger = logging.getLogger(__name__)

router = APIRouter()

OPEN_TIMEOUT_SECONDS = 10

# Close codes that cannot be sent in a close frame.
_RESERVED_CLOSE_CODES = {1005: 1000, 1006: 1011}


@router.websocket("/ws/transcription/{session_id}")
async def relay_transcription(websocket: WebSocket, session_id: str) -> None:
    if not await authenticate_realtime(websocket, session_id):
        return

    try:
        speech = await connect(
            speech_websocket_url(session_id, token=websocket.query_params["token"]),
            open_timeout=OPEN_TIMEOUT_SECONDS,
        )
    except (OSError, TimeoutError, InvalidHandshake):
        logger.warning("Speech service is unavailable.", exc_info=True)
        await websocket.close(code=1013, reason="Speech service is unavailable.")
        return

    await websocket.accept()

    async with speech:
        tasks = {
            asyncio.create_task(_client_to_speech(websocket, speech)),
            asyncio.create_task(_speech_to_client(speech, websocket)),
        }

        try:
            await asyncio.wait(tasks, return_when=asyncio.FIRST_COMPLETED)
            speech_closed = speech.close_code is not None
        finally:
            for task in tasks:
                task.cancel()
            await asyncio.gather(*tasks, return_exceptions=True)

    # When the client left first, there is nobody to close.
    if speech_closed:
        code = speech.close_code or 1000
        with contextlib.suppress(RuntimeError, OSError, WebSocketDisconnect):
            await websocket.close(
                code=_RESERVED_CLOSE_CODES.get(code, code),
                reason=speech.close_reason or "",
            )


def speech_websocket_url(session_id: str, *, token: str) -> str:
    base = urlsplit(speech_base_url())
    scheme = "wss" if base.scheme == "https" else "ws"
    path = f"{base.path}/ws/transcription/{quote(session_id, safe='')}"
    return urlunsplit((scheme, base.netloc, path, urlencode({"token": token}), ""))


async def _client_to_speech(websocket: WebSocket, speech: ClientConnection) -> None:
    while True:
        message = await websocket.receive()

        if message["type"] == "websocket.disconnect":
            return

        if (text := message.get("text")) is not None:
            await speech.send(text)
        elif (data := message.get("bytes")) is not None:
            await speech.send(data)


async def _speech_to_client(speech: ClientConnection, websocket: WebSocket) -> None:
    async for message in speech:
        if isinstance(message, str):
            await websocket.send_text(message)
        else:
            await websocket.send_bytes(message)
