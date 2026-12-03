from __future__ import annotations

import asyncio
from collections.abc import (
    Awaitable,
    Callable,
)
from contextlib import suppress

from src.inferance.transcription.session import (
    TranscriptionSession,
)
from app.src.schemas.transcription import (
    LiveTranscriptionChunk,
)

TranscriptHandler = Callable[
    [LiveTranscriptionChunk],
    Awaitable[None],
]

ErrorHandler = Callable[
    [Exception],
    Awaitable[None],
]


_SENTINEL = object()


class AudioQueueFullError(RuntimeError):
    pass


class AudioWorker:
    """
    Background audio consumer for one WebSocket session.

    The WebSocket receive loop can continue receiving audio
    while Whisper processes previous chunks.
    """

    def __init__(
        self,
        *,
        transcriber: TranscriptionSession,
        on_transcript: TranscriptHandler,
        on_error: ErrorHandler,
        queue_size: int = 32,
    ) -> None:
        self._transcriber = transcriber

        self._on_transcript = on_transcript

        self._on_error = on_error

        self._queue: asyncio.Queue[bytes | object] = asyncio.Queue(maxsize=queue_size)

        self._task: asyncio.Task[None] | None = None

        self._closed = False

    @property
    def queue_size(self) -> int:
        return self._queue.qsize()

    @property
    def running(self) -> bool:
        return self._task is not None and not self._task.done()

    def start(self) -> None:
        if self.running:
            return

        if self._closed:
            raise RuntimeError("Audio worker is closed.")

        self._task = asyncio.create_task(
            self._run(),
            name=(f"transcription-audio-worker:{self._transcriber.session_id}"),
        )

    def enqueue(
        self,
        audio: bytes,
    ) -> None:
        if self._closed:
            raise RuntimeError("Audio worker is closed.")

        if not audio:
            return

        try:
            self._queue.put_nowait(audio)

        except asyncio.QueueFull as exc:
            raise AudioQueueFullError("Audio processing queue is full.") from exc

    async def stop(self) -> None:
        if self._closed:
            return

        self._closed = True

        if self._task is None:
            return

        await self._queue.put(_SENTINEL)

        await self._task

    async def cancel(self) -> None:
        self._closed = True

        task = self._task

        if task is None or task.done():
            return

        task.cancel()

        with suppress(asyncio.CancelledError):
            await task

    async def _run(self) -> None:
        try:
            while True:
                item = await self._queue.get()

                try:
                    if item is _SENTINEL:
                        final_chunk = await self._transcriber.close()

                        if final_chunk is not None:
                            await self._on_transcript(final_chunk)

                        return

                    if not isinstance(
                        item,
                        bytes,
                    ):
                        continue

                    chunk = await self._transcriber.add_audio(item)

                    if chunk is not None:
                        await self._on_transcript(chunk)

                finally:
                    self._queue.task_done()

        except asyncio.CancelledError:
            raise

        except Exception as exc:
            self._closed = True

            await self._on_error(exc)
