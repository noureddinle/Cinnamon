from __future__ import annotations

import asyncio
from contextlib import suppress
from dataclasses import dataclass

from fastapi import WebSocket
from pydantic import BaseModel
from starlette.websockets import (
    WebSocketState,
)


@dataclass(slots=True)
class ManagedConnection:
    websocket: WebSocket
    send_lock: asyncio.Lock


class Connection:
    def __init__(self) -> None:
        self._connections: dict[
            str,
            ManagedConnection,
        ] = {}

        self._lock = asyncio.Lock()

    async def connect(
        self,
        connection_id: str,
        websocket: WebSocket,
    ) -> None:
        await websocket.accept()

        connection = ManagedConnection(
            websocket=websocket,
            send_lock=asyncio.Lock(),
        )

        async with self._lock:
            self._connections[connection_id] = connection

    async def send(
        self,
        connection_id: str,
        message: BaseModel,
    ) -> bool:
        connection = await self._get(connection_id)

        if connection is None:
            return False

        websocket = connection.websocket

        if websocket.client_state == WebSocketState.DISCONNECTED:
            return False

        try:
            async with connection.send_lock:
                await websocket.send_text(message.model_dump_json())

        except RuntimeError:
            return False
        else:
            return True

    async def disconnect(
        self,
        connection_id: str,
        *,
        code: int = 1000,
    ) -> None:
        async with self._lock:
            connection = self._connections.pop(
                connection_id,
                None,
            )

        if connection is None:
            return

        websocket = connection.websocket

        if websocket.application_state == WebSocketState.DISCONNECTED:
            return

        with suppress(RuntimeError):
            await websocket.close(code=code)

    async def is_connected(
        self,
        connection_id: str,
    ) -> bool:
        return (await self._get(connection_id)) is not None

    @property
    def connection_count(self) -> int:
        return len(self._connections)

    async def _get(
        self,
        connection_id: str,
    ) -> ManagedConnection | None:
        async with self._lock:
            return self._connections.get(connection_id)


connection = Connection()
