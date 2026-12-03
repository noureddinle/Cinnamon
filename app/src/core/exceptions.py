from __future__ import annotations

from typing import Any


class AppError(Exception):
    """
    Base exception for expected application errors.

    `code` is stable and suitable for:
    - API responses
    - logs
    - Node.js integration
    """

    code = "application_error"

    def __init__(
        self,
        message: str,
        *,
        details: dict[str, Any] | None = None,
    ) -> None:
        super().__init__(message)

        self.message = message
        self.details = details or {}

    def __str__(self) -> str:
        return self.message


# =============================================================================
# Configuration
# =============================================================================


class ConfigurationError(AppError):
    code = "configuration_error"


# =============================================================================
# AI
# =============================================================================


class AIError(AppError):
    code = "ai_error"


class LLMError(AIError):
    code = "llm_error"


class LLMUnavailableError(LLMError):
    code = "llm_unavailable"


class LLMTimeoutError(LLMError):
    code = "llm_timeout"


class LLMResponseError(LLMError):
    code = "llm_invalid_response"


# =============================================================================
# Transcription
# =============================================================================


class TranscriptionError(AIError):
    code = "transcription_error"


class InvalidAudioError(TranscriptionError):
    code = "invalid_audio"


class AudioTooLargeError(TranscriptionError):
    code = "audio_too_large"


# =============================================================================
# Search
# =============================================================================


class SearchError(AIError):
    code = "search_error"


class SearchUnavailableError(SearchError):
    code = "search_unavailable"


# =============================================================================
# Token budget
# =============================================================================


class TokenBudgetError(AIError):
    code = "token_budget_error"


class TokenBudgetExceededError(TokenBudgetError):
    code = "token_budget_exceeded"


# =============================================================================
# Integration
# =============================================================================


class IntegrationError(AppError):
    code = "integration_error"


class NodeAPIError(IntegrationError):
    code = "node_api_error"


class SpeechUnavailableError(IntegrationError):
    code = "speech_unavailable"

# =============================================================================
# Agent
# =============================================================================

class AgentError(AIError):
    code = "agent_error"


class AgentStepLimitError(AgentError):
    code = "agent_step_limit"


class ToolInputError(AgentError):
    """
    A tool rejected its input. The message is sent back to the model
    so it can correct itself; it never reaches the API caller.
    """

    code = "tool_invalid_input"


class WorkspaceAccessError(AppError):
    code = "workspace_access_denied"


class ProposalNotFoundError(AppError):
    code = "proposal_not_found"


class ProposalStateError(AppError):
    code = "proposal_invalid_state"
