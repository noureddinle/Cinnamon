from __future__ import annotations

import asyncio
from dataclasses import dataclass
from datetime import (
    UTC,
    datetime,
)


@dataclass(
    frozen=True,
    slots=True,
)
class ActiveSession:
    session_id: str

    connection_id: str

    started_at: datetime


class SessionRegistry:
    def __init__(self) -> None:
        self._sessions: dict[
            str,
            ActiveSession,
        ] = {}

        self._lock = asyncio.Lock()

    async def register(
        self,
        *,
        session_id: str,
        connection_id: str,
    ) -> bool:
        async with self._lock:
            if session_id in self._sessions:
                return False

            self._sessions[session_id] = ActiveSession(
                session_id=session_id,
                connection_id=connection_id,
                started_at=datetime.now(UTC),
            )

            return True

    async def unregister(
        self,
        session_id: str,
        *,
        connection_id: str | None = None,
    ) -> None:
        async with self._lock:
            session = self._sessions.get(session_id)

            if session is None:
                return

            if connection_id is not None and session.connection_id != connection_id:
                return

            self._sessions.pop(
                session_id,
                None,
            )

    async def get(
        self,
        session_id: str,
    ) -> ActiveSession | None:
        async with self._lock:
            return self._sessions.get(session_id)

    async def is_active(
        self,
        session_id: str,
    ) -> bool:
        return (await self.get(session_id)) is not None

    @property
    def active_count(self) -> int:
        return len(self._sessions)


session_registry = SessionRegistry()
