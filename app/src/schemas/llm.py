from __future__ import annotations

from enum import StrEnum
from typing import Any, Literal

from pydantic import Field

from app.src.schemas.common import (
    BaseSchema,
    TokenUsage,
)


class MessageRole(StrEnum):
    SYSTEM = "system"
    USER = "user"
    ASSISTANT = "assistant"
    TOOL = "tool"


class ChatMessage(BaseSchema):
    role: MessageRole

    content: str | None = None

    tool_call_id: str | None = None

    tool_calls: list[ToolCall] = Field(default_factory=list)


class ToolDefinition(BaseSchema):
    name: str = Field(
        min_length=1,
        max_length=100,
    )

    description: str

    parameters: dict[str, Any]


class ToolCall(BaseSchema):
    id: str

    name: str

    arguments: dict[str, Any]


ChatMessage.model_rebuild()


class LLMStreamEvent(BaseSchema):
    type: Literal["text", "usage", "tool_call", "done"]
    text: str | None = None
    usage: TokenUsage | None = None
    tool_call: ToolCall | None = None
    finish_reason: str | None = None


class LLMRequest(BaseSchema):
    messages: list[ChatMessage] = Field(
        min_length=1,
    )

    max_tokens: int = Field(
        default=4096,
        ge=1,
        le=8192,
    )

    temperature: float = Field(
        default=0.2,
        ge=0,
        le=2,
    )

    tools: list[ToolDefinition] = Field(
        default_factory=list,
    )


class LLMResponse(BaseSchema):
    content: str | None = None

    tool_calls: list[ToolCall] = Field(
        default_factory=list,
    )

    usage: TokenUsage = Field(
        default_factory=TokenUsage,
    )

    finish_reason: str | None = None


class StructuredLLMRequest(LLMRequest):
    schema_name: str

    json_schema: dict[str, Any]
