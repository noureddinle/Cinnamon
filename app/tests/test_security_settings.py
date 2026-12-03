from __future__ import annotations

import pytest
from pydantic import SecretStr, ValidationError

from app.src.core.config import Settings


@pytest.mark.parametrize("environment", ["development", "test", "staging", "production"])
@pytest.mark.parametrize(
    "key",
    ["", " " * 32, "short", "a" * 31, "a" * 31 + "\n", "é" * 32],
)
def test_invalid_internal_api_keys_are_rejected(environment, key):
    with pytest.raises(ValidationError, match="internal_api_key must contain"):
        Settings(
            _env_file=None,
            environment=environment,
            internal_api_key=key,
            gcp_project_id="test-project",
        )


@pytest.mark.parametrize("environment", ["development", "test", "staging", "production"])
def test_valid_internal_api_key_is_preserved(environment):
    key = SecretStr("test-only-key-" + "a" * 32)
    configuration = Settings(
        _env_file=None,
        environment=environment,
        internal_api_key=key,
        gcp_project_id="test-project",
    )
    assert configuration.internal_api_key == key


def test_production_still_requires_an_internal_api_key():
    with pytest.raises(ValidationError, match="internal_api_key is required"):
        Settings(
            _env_file=None,
            environment="production",
            internal_api_key=None,
            gcp_project_id="test-project",
        )


def test_invalid_key_is_hidden_in_validation_error():
    key = "private-test-value-" + "a" * 32 + "\n"
    with pytest.raises(ValidationError) as error:
        Settings(_env_file=None, environment="test", internal_api_key=key)
    assert "private-test-value-" not in str(error.value)