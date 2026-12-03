from __future__ import annotations

from typing import Any

from app.src.core.config import settings
from src.inferance.vllm.tools import (
    serialize_tool_calls,
    serialize_tools,
)
from app.src.schemas.llm import (
    ChatMessage,
    LLMRequest,
    MessageRole,
    StructuredLLMRequest,
)


def build_chat_request(
    request: LLMRequest,
    *,
    stream: bool = False,
) -> dict[str, Any]:
    payload: dict[str, Any] = {
        "model": settings.llm_model,
        "messages": [_serialize_message(message) for message in request.messages],
        "max_tokens": request.max_tokens,
        "temperature": request.temperature,
        "top_p": settings.llm_top_p,
        "stream": stream,
    }

    if request.tools:
        payload["tools"] = serialize_tools(request.tools)

        payload["tool_choice"] = "auto"

        # Start simple: maximum one tool call per generation.
        payload["parallel_tool_calls"] = False

    if stream:
        payload["stream_options"] = {
            "include_usage": True,
        }

    return payload


def build_structured_request(
    request: StructuredLLMRequest,
) -> dict[str, Any]:
    payload = build_chat_request(request)

    payload["response_format"] = {
        "type": "json_schema",
        "json_schema": {
            "name": request.schema_name,
            "strict": True,
            "schema": request.json_schema,
        },
    }

    return payload


def _serialize_message(
    message: ChatMessage,
) -> dict[str, Any]:
    result: dict[str, Any] = {
        "role": message.role.value,
    }

    if message.content is not None:
        result["content"] = message.content

    if message.role == MessageRole.TOOL and message.tool_call_id:
        result["tool_call_id"] = message.tool_call_id

    if message.tool_calls:
        if message.role != MessageRole.ASSISTANT:
            raise ValueError("Only assistant messages can contain tool calls.")

        result["tool_calls"] = serialize_tool_calls(message.tool_calls)

    return result
