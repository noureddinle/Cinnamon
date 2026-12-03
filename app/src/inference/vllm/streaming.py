from __future__ import annotations

import json
from collections.abc import AsyncIterator
from dataclasses import dataclass
from typing import Any

import httpx

from app.src.core.exceptions import LLMResponseError
from src.inferance.vllm.builder import (
    build_chat_request,
)
from src.inferance.vllm.client import vllm_client
from app.src.schemas.common import TokenUsage
from app.src.schemas.llm import (
    LLMRequest,
    LLMStreamEvent,
    ToolCall,
)


@dataclass
class _ToolBuffer:
    id: str = ""
    name: str = ""
    arguments: str = ""


async def stream_chat(
    request: LLMRequest,
) -> AsyncIterator[LLMStreamEvent]:
    payload = build_chat_request(
        request,
        stream=True,
    )

    buffers: dict[int, _ToolBuffer] = {}

    async with vllm_client.stream(
        "chat/completions",
        payload,
    ) as response:
        async for data in _read_sse(response):
            usage = data.get("usage")

            if isinstance(usage, dict):
                yield LLMStreamEvent(
                    type="usage",
                    usage=TokenUsage(
                        input_tokens=_safe_int(usage.get("prompt_tokens")),
                        output_tokens=_safe_int(usage.get("completion_tokens")),
                    ),
                )

            choices = data.get("choices")

            if (
                not isinstance(
                    choices,
                    list,
                )
                or not choices
            ):
                continue

            choice = choices[0]

            if not isinstance(choice, dict):
                continue

            delta = choice.get(
                "delta",
                {},
            )

            if not isinstance(delta, dict):
                continue

            content = delta.get("content")

            if isinstance(content, str) and content:
                yield LLMStreamEvent(type="text", text=content)

            _collect_tool_calls(
                delta.get("tool_calls"),
                buffers,
            )

            finish_reason = choice.get("finish_reason")

            if finish_reason:
                for tool_call in _finish_tool_calls(buffers):
                    yield LLMStreamEvent(
                        type="tool_call",
                        tool_call=tool_call,
                    )

                yield LLMStreamEvent(
                    type="done",
                    finish_reason=str(finish_reason),
                )

                # Usage can arrive in a separate frame after finish_reason.
                buffers.clear()


async def _read_sse(
    response: httpx.Response,
) -> AsyncIterator[dict[str, Any]]:
    async for line in response.aiter_lines():
        if not line:
            continue

        if not line.startswith("data:"):
            continue

        content = line[5:].strip()

        if content == "[DONE]":
            return

        try:
            data = json.loads(content)

        except json.JSONDecodeError as exc:
            raise LLMResponseError("Invalid vLLM streaming JSON.") from exc

        if isinstance(data, dict):
            yield data


def _collect_tool_calls(
    calls: Any,
    buffers: dict[int, _ToolBuffer],
) -> None:
    if not isinstance(calls, list):
        return

    for raw in calls:
        if not isinstance(raw, dict):
            continue

        index = raw.get("index", 0)

        if not isinstance(index, int):
            continue

        buffer = buffers.setdefault(
            index,
            _ToolBuffer(),
        )

        call_id = raw.get("id")

        if isinstance(call_id, str):
            buffer.id += call_id

        function = raw.get("function")

        if not isinstance(function, dict):
            continue

        name = function.get("name")

        if isinstance(name, str):
            buffer.name += name

        arguments = function.get("arguments")

        if isinstance(arguments, str):
            buffer.arguments += arguments


def _finish_tool_calls(
    buffers: dict[int, _ToolBuffer],
) -> list[ToolCall]:
    result: list[ToolCall] = []

    for index in sorted(buffers):
        buffer = buffers[index]

        if not buffer.id or not buffer.name:
            raise LLMResponseError("Incomplete streamed tool call.")

        try:
            arguments = json.loads(buffer.arguments or "{}")

        except json.JSONDecodeError as exc:
            raise LLMResponseError("Invalid streamed tool arguments.") from exc

        if not isinstance(arguments, dict):
            raise LLMResponseError("Tool arguments must be a JSON object.")

        result.append(
            ToolCall(
                id=buffer.id,
                name=buffer.name,
                arguments=arguments,
            )
        )

    return result


def _safe_int(
    value: Any,
) -> int:
    if isinstance(value, int) and not isinstance(value, bool):
        return max(value, 0)

    return 0
