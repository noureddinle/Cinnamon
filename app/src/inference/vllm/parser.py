from __future__ import annotations

from typing import Any

from app.src.core.exceptions import LLMResponseError
from src.inferance.vllm.tools import (
    parse_tool_calls,
)
from app.src.schemas.common import TokenUsage
from app.src.schemas.llm import LLMResponse


def parse_chat_response(
    data: dict[str, Any],
) -> LLMResponse:
    choices = data.get("choices")

    if not isinstance(choices, list):
        raise LLMResponseError("vLLM response has no choices.")

    if not choices:
        raise LLMResponseError("vLLM returned an empty choices list.")

    choice = choices[0]

    if not isinstance(choice, dict):
        raise LLMResponseError("Invalid vLLM choice.")

    message = choice.get("message")

    if not isinstance(message, dict):
        raise LLMResponseError("vLLM response has no message.")

    content = message.get("content")

    if content is not None and not isinstance(content, str):
        raise LLMResponseError("Invalid LLM response content.")

    return LLMResponse(
        content=content,
        tool_calls=parse_tool_calls(message.get("tool_calls")),
        usage=_parse_usage(data.get("usage")),
        finish_reason=choice.get("finish_reason"),
    )


def _parse_usage(
    raw: Any,
) -> TokenUsage:
    if not isinstance(raw, dict):
        return TokenUsage()

    return TokenUsage(
        input_tokens=_safe_int(raw.get("prompt_tokens")),
        output_tokens=_safe_int(raw.get("completion_tokens")),
    )


def _safe_int(
    value: Any,
) -> int:
    if isinstance(value, bool):
        return 0

    if isinstance(value, int):
        return max(value, 0)

    return 0
