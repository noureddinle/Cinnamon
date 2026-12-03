from __future__ import annotations

import json
from typing import Any

from app.src.core.exceptions import LLMResponseError
from app.src.schemas.llm import (
    ChatMessage,
    MessageRole,
    ToolCall,
    ToolDefinition,
)


def serialize_tools(
    tools: list[ToolDefinition],
) -> list[dict[str, Any]]:
    """
    Convert our tool schemas into the OpenAI/vLLM format.

    `strict=True` lets vLLM constrain tool arguments
    according to the JSON schema when supported.
    """

    return [
        {
            "type": "function",
            "function": {
                "name": tool.name,
                "description": tool.description,
                "parameters": tool.parameters,
                "strict": True,
            },
        }
        for tool in tools
    ]


def serialize_tool_calls(
    tool_calls: list[ToolCall],
) -> list[dict[str, Any]]:
    """
    Serialize an assistant's previous tool calls so they
    can be replayed in the next model request.
    """

    return [
        {
            "id": call.id,
            "type": "function",
            "function": {
                "name": call.name,
                "arguments": json.dumps(
                    call.arguments,
                    ensure_ascii=False,
                    separators=(",", ":"),
                ),
            },
        }
        for call in tool_calls
    ]


def parse_tool_calls(
    raw_calls: Any,
) -> list[ToolCall]:
    if raw_calls is None:
        return []

    if not isinstance(raw_calls, list):
        raise LLMResponseError("Invalid tool_calls response.")

    result: list[ToolCall] = []

    for raw in raw_calls:
        if not isinstance(raw, dict):
            raise LLMResponseError("Invalid tool call.")

        function = raw.get("function")

        if not isinstance(function, dict):
            raise LLMResponseError("Tool call is missing function data.")

        call_id = raw.get("id")
        name = function.get("name")
        arguments = function.get(
            "arguments",
            "{}",
        )

        if not isinstance(call_id, str):
            raise LLMResponseError("Tool call is missing an ID.")

        if not isinstance(name, str):
            raise LLMResponseError("Tool call is missing a name.")

        try:
            parsed_arguments = arguments if isinstance(arguments, dict) else json.loads(arguments)

        except json.JSONDecodeError as exc:
            raise LLMResponseError(f"Invalid arguments for tool '{name}'.") from exc

        if not isinstance(
            parsed_arguments,
            dict,
        ):
            raise LLMResponseError(f"Arguments for tool '{name}' must be a JSON object.")

        result.append(
            ToolCall(
                id=call_id,
                name=name,
                arguments=parsed_arguments,
            )
        )

    return result


def tool_result_message(
    *,
    tool_call_id: str,
    result: str,
) -> ChatMessage:
    return ChatMessage(
        role=MessageRole.TOOL,
        tool_call_id=tool_call_id,
        content=result,
    )
