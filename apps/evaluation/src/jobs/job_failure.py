from __future__ import annotations

from src.core.exceptions import (
    AudioTooLargeError,
    ConfigurationError,
    InvalidAudioError,
    LLMTimeoutError,
    LLMUnavailableError,
    SearchUnavailableError,
    TokenBudgetExceededError,
)

_NON_RETRYABLE = (
    InvalidAudioError,
    AudioTooLargeError,
    ConfigurationError,
    TokenBudgetExceededError,
)


_RETRYABLE = (
    LLMTimeoutError,
    LLMUnavailableError,
    SearchUnavailableError,
)


def is_retryable_job_failure(
    exc: Exception,
) -> bool:
    if isinstance(
        exc,
        _NON_RETRYABLE,
    ):
        return False

    if isinstance(
        exc,
        _RETRYABLE,
    ):
        return True

    # Unknown infrastructure/runtime failures
    # should reach Terraform-configured Pub/Sub
    # retry/DLQ policy rather than being silently lost.
    return True


def job_error_code(
    exc: Exception,
) -> str:
    code = getattr(
        exc,
        "code",
        None,
    )

    if isinstance(code, str):
        return code

    return exc.__class__.__name__.lower()
