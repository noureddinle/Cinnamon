from __future__ import annotations

import asyncio
import json
from uuid import UUID

import httpx
import pytest
import respx
from fastapi import FastAPI
from fastapi.testclient import TestClient
from pydantic import SecretStr
from starlette.websockets import WebSocketDisconnect

from src.api import forward
from src.api.errors import register_exception_handlers
from src.core.config import settings
from src.core.exceptions import ProposalStateError, WorkspaceAccessError
from src.speech import app as speech_app
from src.websocket import relay
from src.websocket.auth import create_realtime_token

SPEECH_URL = "http://speech:8090"

INTERNAL_KEY = "internal-key-with-at-least-32-characters"


@pytest.fixture
def speech_service(monkeypatch):
    monkeypatch.setattr(settings, "speech_url", SPEECH_URL)
    monkeypatch.setattr(settings, "internal_api_key", SecretStr(INTERNAL_KEY))
    monkeypatch.setattr(
        settings,
        "realtime_token_secret",
        SecretStr("test-realtime-secret-with-at-least-32-characters"),
    )


def api_app() -> FastAPI:
    app = FastAPI()
    register_exception_handlers(app)
    app.include_router(forward.router, prefix="/v1")
    app.include_router(relay.router)
    return app


def token() -> str:
    return create_realtime_token(
        session_id="session1",
        workspace_id=UUID("22222222-2222-4222-8222-222222222222"),
        meeting_id=UUID("33333333-3333-4333-8333-333333333333"),
    )


def test_speech_service_serves_only_speech_routes(speech_service):
    paths = set(speech_app.openapi()["paths"])

    assert paths == {"/health/live", "/v1/stt/transcribe", "/v1/speakers/detect"}

    # The realtime endpoint exists and authenticates.
    with (
        pytest.raises(WebSocketDisconnect) as error,
        TestClient(speech_app).websocket_connect("/ws/transcription/session1"),
    ):
        pytest.fail("Unauthenticated connection was accepted")
    assert error.value.code == 1008


@pytest.mark.asyncio
@respx.mock
async def test_api_forwards_speech_requests_unchanged(speech_service):
    route = respx.post(f"{SPEECH_URL}/v1/stt/transcribe").mock(
        return_value=httpx.Response(200, json={"text": "hello"})
    )

    async with httpx.AsyncClient(
        transport=httpx.ASGITransport(app=api_app()), base_url="http://api"
    ) as client:
        response = await client.post(
            "/v1/stt/transcribe",
            files={"audio": ("meeting.wav", b"RIFF audio", "audio/wav")},
            data={"wordTimestamps": "false"},
        )

    assert response.status_code == 200
    assert response.json() == {"text": "hello"}

    forwarded = route.calls.last.request
    assert forwarded.headers["X-Internal-API-Key"] == INTERNAL_KEY
    assert forwarded.headers["content-type"].startswith("multipart/form-data; boundary=")
    assert b"RIFF audio" in forwarded.content
    assert b"wordTimestamps" in forwarded.content


@pytest.mark.asyncio
@respx.mock
async def test_unreachable_speech_service_returns_503(speech_service):
    respx.post(f"{SPEECH_URL}/v1/speakers/detect").mock(side_effect=httpx.ConnectError("down"))

    async with httpx.AsyncClient(
        transport=httpx.ASGITransport(app=api_app()), base_url="http://api"
    ) as client:
        response = await client.post(
            "/v1/speakers/detect", files={"audio": ("a.wav", b"x", "audio/wav")}
        )

    assert response.status_code == 503
    assert response.json()["code"] == "speech_unavailable"


class FakeSpeech:
    """Stands in for the speech service's WebSocket: answers like the real one."""

    def __init__(self) -> None:
        self.received: list[str | bytes] = []
        self.close_code: int | None = None
        self.close_reason: str | None = None
        self._outgoing: asyncio.Queue[str | None] = asyncio.Queue()

    async def __aenter__(self) -> FakeSpeech:
        return self

    async def __aexit__(self, *_: object) -> None:
        self.close_code = self.close_code or 1000

    async def send(self, message: str | bytes) -> None:
        self.received.append(message)
        if isinstance(message, bytes):
            await self._outgoing.put(json.dumps({"type": "transcript"}))
        elif json.loads(message)["type"] == "start":
            await self._outgoing.put(json.dumps({"type": "ready"}))
        else:
            await self._outgoing.put(json.dumps({"type": "stopped"}))
            await self._outgoing.put(None)

    def __aiter__(self) -> FakeSpeech:
        return self

    async def __anext__(self) -> str:
        message = await self._outgoing.get()
        if message is None:
            self.close_code = 1000
            raise StopAsyncIteration
        return message


def test_realtime_session_is_relayed_to_speech_service(speech_service, monkeypatch):
    connections: list[tuple[str, FakeSpeech]] = []

    async def connect(url, **_):
        speech = FakeSpeech()
        connections.append((url, speech))
        return speech

    monkeypatch.setattr(relay, "connect", connect)
    value = token()

    with TestClient(api_app()).websocket_connect(
        f"/ws/transcription/session1?token={value}"
    ) as websocket:
        websocket.send_json({"type": "start", "sampleRate": 16000})
        assert websocket.receive_json() == {"type": "ready"}
        websocket.send_bytes(b"\x00\x00" * 8)
        assert websocket.receive_json() == {"type": "transcript"}
        websocket.send_json({"type": "stop"})
        assert websocket.receive_json() == {"type": "stopped"}
        with pytest.raises(WebSocketDisconnect) as closed:
            websocket.receive_json()

    assert closed.value.code == 1000
    url, speech = connections[0]
    assert url == f"ws://speech:8090/ws/transcription/session1?token={value}"
    assert speech.received[1] == b"\x00\x00" * 8


def test_unreachable_speech_service_closes_realtime_session(speech_service, monkeypatch):
    async def connect(url, **_):
        raise OSError("down")

    monkeypatch.setattr(relay, "connect", connect)

    with (
        pytest.raises(WebSocketDisconnect) as error,
        TestClient(api_app()).websocket_connect(f"/ws/transcription/session1?token={token()}"),
    ):
        pytest.fail("Connection was accepted without a speech service")

    assert error.value.code == 1013


def test_unauthenticated_realtime_session_is_not_relayed(speech_service, monkeypatch):
    async def connect(url, **_):
        pytest.fail("Unauthenticated session reached the speech service")

    monkeypatch.setattr(relay, "connect", connect)

    with (
        pytest.raises(WebSocketDisconnect) as error,
        TestClient(api_app()).websocket_connect("/ws/transcription/session1"),
    ):
        pytest.fail("Unauthenticated connection was accepted")

    assert error.value.code == 1008


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("exc", "status_code"),
    [
        (WorkspaceAccessError("denied"), 403),
        (ProposalStateError("expired"), 409),
    ],
)
async def test_access_and_proposal_errors_map_to_http_status(exc, status_code):
    app = FastAPI()
    register_exception_handlers(app)

    @app.get("/fail")
    async def fail() -> None:
        raise exc

    async with httpx.AsyncClient(
        transport=httpx.ASGITransport(app=app), base_url="http://api"
    ) as client:
        response = await client.get("/fail")

    assert response.status_code == status_code
    assert response.json()["code"] == exc.code
