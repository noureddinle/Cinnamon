from __future__ import annotations

import pytest
from fastapi import HTTPException
from pydantic import SecretStr

from apps.evaluation.src.api.authentication import authenticate_internal_request
from src.core.config import settings


@pytest.fixture
def internal_key(monkeypatch):
    key = SecretStr("test-only-internal-key-" + "a" * 32)
    monkeypatch.setattr(settings, "internal_api_key", key)
    return key.get_secret_value()


@pytest.mark.asyncio
@pytest.mark.usefixtures("internal_key")
@pytest.mark.parametrize(
    ("api_key", "error_code"),
    [
        (None, "missing_api_key"),
        ("", "missing_api_key"),
        ("incorrect-key", "invalid_api_key"),
        (" " * 32, "invalid_api_key"),
        ("é" * 32, "invalid_api_key"),
        ("🙂" * 32, "invalid_api_key"),
        ("a" * 31 + "\n", "invalid_api_key"),
        ("\x00" * 32, "invalid_api_key"),
    ],
)
async def test_invalid_keys_are_rejected(api_key, error_code):
    with pytest.raises(HTTPException) as error:
        await authenticate_internal_request(api_key=api_key)

    assert error.value.status_code == 401
    assert error.value.detail["code"] == error_code


@pytest.mark.asyncio
async def test_valid_key_is_accepted(internal_key):
    await authenticate_internal_request(api_key=internal_key)


@pytest.mark.asyncio
@pytest.mark.parametrize("environment", ["staging", "production"])
async def test_missing_server_key_fails_closed(monkeypatch, environment):
    monkeypatch.setattr(settings, "environment", environment)
    monkeypatch.setattr(settings, "internal_api_key", None)

    with pytest.raises(HTTPException) as error:
        await authenticate_internal_request(api_key=None)

    assert error.value.status_code == 503
    assert error.value.detail["code"] == "authentication_not_configured"