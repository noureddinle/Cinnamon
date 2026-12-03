from __future__ import annotations

from datetime import UTC, datetime, timedelta
from types import SimpleNamespace
from uuid import UUID

import jwt
import pytest
from conftest import wire_contract
from fastapi.testclient import TestClient
from pydantic import SecretStr
from starlette.websockets import WebSocketDisconnect

from src.core.config import settings
from src.inference.transcription import session
from src.main import app
from src.schemas.websocket import ReadyMessage, TranscriptMessage
from src.websocket.auth import create_realtime_token


@pytest.fixture
def secret(monkeypatch):
    value = "test-realtime-secret-with-at-least-32-characters"
    monkeypatch.setattr(settings, "realtime_token_secret", SecretStr(value))
    return value


def token():
    return create_realtime_token(
        session_id="session1",
        workspace_id=UUID("22222222-2222-4222-8222-222222222222"),
        meeting_id=UUID("33333333-3333-4333-8333-333333333333"),
    )


def test_missing_websocket_token_is_rejected(secret):
    with (
        pytest.raises(WebSocketDisconnect) as error,
        TestClient(app).websocket_connect("/ws/transcription/session1"),
    ):
        pytest.fail("Unauthenticated connection was accepted")
    assert error.value.code == 1008


def test_realtime_token_is_bound_to_session(secret):
    with (
        pytest.raises(WebSocketDisconnect) as error,
        TestClient(app).websocket_connect(f"/ws/transcription/other-session?token={token()}"),
    ):
        pytest.fail("Token was accepted for the wrong session")
    assert error.value.code == 1008


def test_expired_realtime_token_is_rejected(secret):
    claims = jwt.decode(token(), secret, algorithms=["HS256"], audience="cinnamon:transcription")
    claims["exp"] = datetime.now(UTC) - timedelta(seconds=1)
    expired = jwt.encode(claims, secret, algorithm="HS256")
    with (
        pytest.raises(WebSocketDisconnect),
        TestClient(app).websocket_connect(f"/ws/transcription/session1?token={expired}"),
    ):
        pytest.fail("Expired token was accepted")


def test_authenticated_audio_session_uses_canonical_frames(secret, monkeypatch):
    class Whisper:
        def transcribe(self, waveform, **kwargs):
            return iter([SimpleNamespace(text="hello")]), None

    monkeypatch.setattr(session, "get_whisper_model", Whisper)
    with TestClient(app).websocket_connect(
        f"/ws/transcription/session1?token={token()}"
    ) as websocket:
        websocket.send_json({"type": "start", "sampleRate": 16000, "flushSeconds": 0.5})
        ready = websocket.receive_json()
        assert wire_contract(ReadyMessage, ready)["type"] == "ready"
        websocket.send_bytes(b"\x00\x00" * 8000)
        result = websocket.receive_json()
        assert wire_contract(TranscriptMessage, result)["chunk"]["isFinal"] is True
        websocket.send_json({"type": "stop"})
        assert websocket.receive_json() == {"type": "stopped", "sessionId": "session1"}
