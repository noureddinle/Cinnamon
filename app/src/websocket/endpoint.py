from __future__ import annotations

import asyncio
import logging
from uuid import uuid4

from fastapi import (
    APIRouter,
    WebSocket,
    WebSocketDisconnect,
)

from src.inference.transcription.session import (
    TranscriptionSession,
)
from app.src.schemas.transcription import LiveTranscriptionChunk
from app.src.schemas.websocket import (
    PingMessage,
    PongMessage,
    ReadyMessage,
    StartTranscriptionMessage,
    StoppedMessage,
    TranscriptMessage,
    WebSocketErrorMessage,
)
from app.src.websocket.audio import (
    AudioQueueFullError,
    AudioWorker,
)
from app.src.websocket.auth import authenticate_realtime
from app.src.websocket.connection import (
    connection,
)
from app.src.websocket.parser import (
    InvalidWebSocketMessageError,
    parse_client_message,
)
from app.src.websocket.session import (
    session_registry,
)

logger = logging.getLogger(__name__)


router = APIRouter()


MAX_AUDIO_FRAME_BYTES = 256 * 1024

AUDIO_QUEUE_SIZE = 32

IDLE_TIMEOUT_SECONDS = 60.0


@router.websocket("/ws/transcription/{session_id}")
async def transcription_websocket(
    websocket: WebSocket,
    session_id: str,
) -> None:
    if not await authenticate_realtime(websocket, session_id):
        return
    connection_id = uuid4().hex

    worker: AudioWorker | None = None

    session_registered = False

    await connection.connect(
        connection_id,
        websocket,
    )

    try:
        while True:
            try:
                frame = await asyncio.wait_for(
                    websocket.receive(),
                    timeout=(IDLE_TIMEOUT_SECONDS),
                )

            except TimeoutError:
                await _send_error(
                    connection_id,
                    code="idle_timeout",
                    message=("WebSocket connection timed out."),
                    retryable=True,
                )

                await connection.disconnect(
                    connection_id,
                    code=1001,
                )

                return

            frame_type = frame.get("type")

            if frame_type == "websocket.disconnect":
                return

            text = frame.get("text")
            binary = frame.get("bytes")

            if text is not None:
                should_close, worker = await _handle_text_frame(
                    connection_id=(connection_id),
                    session_id=session_id,
                    payload=text,
                    worker=worker,
                )

                if worker is not None and not session_registered:
                    session_registered = True

                if should_close:
                    return

                continue

            if binary is not None:
                should_close = await _handle_audio_frame(
                    connection_id=(connection_id),
                    audio=binary,
                    worker=worker,
                )

                if should_close:
                    return

                continue

            await _send_error(
                connection_id,
                code="invalid_frame",
                message=("Unsupported WebSocket frame."),
            )

    except WebSocketDisconnect:
        pass

    except Exception:
        logger.exception(
            "Unexpected WebSocket error.",
            extra={
                "connection_id": (connection_id),
                "session_id": session_id,
            },
        )

        await _send_error(
            connection_id,
            code="internal_error",
            message=("Unexpected server error."),
            retryable=True,
        )

    finally:
        if worker is not None:
            await worker.cancel()

        if session_registered:
            await session_registry.unregister(
                session_id,
                connection_id=(connection_id),
            )

        await connection.disconnect(connection_id)


async def _handle_text_frame(
    *,
    connection_id: str,
    session_id: str,
    payload: str,
    worker: AudioWorker | None,
) -> tuple[
    bool,
    AudioWorker | None,
]:
    try:
        message = parse_client_message(payload)

    except InvalidWebSocketMessageError:
        await _send_error(
            connection_id,
            code="invalid_message",
            message=("Invalid WebSocket message."),
        )

        return False, worker

    if isinstance(
        message,
        PingMessage,
    ):
        await connection.send(
            connection_id,
            PongMessage(request_id=(message.request_id)),
        )

        return False, worker

    if isinstance(
        message,
        StartTranscriptionMessage,
    ):
        if worker is not None:
            await _send_error(
                connection_id,
                code="already_started",
                message=("Transcription session has already started."),
            )

            return False, worker

        new_worker = await _start_session(
            connection_id=connection_id,
            session_id=session_id,
            message=message,
        )

        if new_worker is None:
            return True, None

        return False, new_worker

    if worker is None:
        await _send_error(
            connection_id,
            code="not_started",
            message=("Transcription session has not started."),
        )

        return False, worker

    await worker.stop()

    await connection.send(
        connection_id,
        StoppedMessage(session_id=session_id),
    )

    await session_registry.unregister(
        session_id,
        connection_id=connection_id,
    )

    await connection.disconnect(
        connection_id,
        code=1000,
    )

    return True, worker


async def _start_session(
    *,
    connection_id: str,
    session_id: str,
    message: StartTranscriptionMessage,
) -> AudioWorker | None:
    if message.sample_rate != 16_000:
        await _send_error(
            connection_id,
            code="unsupported_sample_rate",
            message=("Expected audio sample rate 16000 Hz."),
        )

        await connection.disconnect(
            connection_id,
            code=1003,
        )

        return None

    transcriber = TranscriptionSession(
        session_id=session_id,
        language=message.language,
        flush_seconds=message.flush_seconds,
    )

    registered = await session_registry.register(
        session_id=session_id,
        connection_id=connection_id,
    )

    if not registered:
        await _send_error(
            connection_id,
            code="session_already_active",
            message=("This transcription session is already active."),
        )

        await connection.disconnect(
            connection_id,
            code=1008,
        )

        return None

    async def on_transcript(
        chunk: LiveTranscriptionChunk,
    ) -> None:
        await connection.send(
            connection_id,
            TranscriptMessage(chunk=chunk),
        )

    async def on_error(
        exc: Exception,
    ) -> None:
        logger.error(
            "Audio worker failed.",
            exc_info=exc,
            extra={
                "connection_id": (connection_id),
                "session_id": session_id,
            },
        )

        await _send_error(
            connection_id,
            code="transcription_failed",
            message=("Audio transcription failed."),
            retryable=True,
        )

        await connection.disconnect(
            connection_id,
            code=1011,
        )

    worker = AudioWorker(
        transcriber=transcriber,
        on_transcript=on_transcript,
        on_error=on_error,
        queue_size=AUDIO_QUEUE_SIZE,
    )

    worker.start()

    await connection.send(
        connection_id,
        ReadyMessage(
            session_id=session_id,
            connection_id=connection_id,
            audio_format=(message.audio_format),
            sample_rate=(message.sample_rate),
            channels=message.channels,
        ),
    )

    return worker


async def _handle_audio_frame(
    *,
    connection_id: str,
    audio: bytes,
    worker: AudioWorker | None,
) -> bool:
    if worker is None:
        await _send_error(
            connection_id,
            code="not_started",
            message=("Send a start message before sending audio."),
        )

        return False

    if not audio:
        return False

    if len(audio) > MAX_AUDIO_FRAME_BYTES:
        await _send_error(
            connection_id,
            code="audio_frame_too_large",
            message=("Audio frame exceeds the maximum allowed size."),
        )

        await connection.disconnect(
            connection_id,
            code=1009,
        )

        return True

    try:
        worker.enqueue(audio)

    except AudioQueueFullError:
        await _send_error(
            connection_id,
            code="audio_backpressure",
            message=("Audio is arriving faster than it can be processed."),
            retryable=True,
        )

        await connection.disconnect(
            connection_id,
            code=1013,
        )

        return True

    return False


async def _send_error(
    connection_id: str,
    *,
    code: str,
    message: str,
    retryable: bool = False,
) -> None:
    await connection.send(
        connection_id,
        WebSocketErrorMessage(
            code=code,
            message=message,
            retryable=retryable,
        ),
    )
