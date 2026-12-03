from __future__ import annotations

from datetime import UTC, datetime
from functools import lru_cache
from typing import Any
from uuid import uuid4

from langchain.messages import AIMessage, HumanMessage, SystemMessage, ToolMessage
from langchain_core.language_models import BaseChatModel
from langchain_openai import ChatOpenAI
from langgraph.errors import GraphRecursionError
from langgraph.graph import START, MessagesState, StateGraph
from langgraph.prebuilt import ToolNode, tools_condition
from pydantic import SecretStr, ValidationError

from src.agent.context import AgentContext
from src.agent.prompt import build_system_prompt
from src.agent.proposals import require_workspace_member
from src.agent.schemas import AgentRunRequest, AgentRunResponse, AgentToolStep
from src.agent.tools import AGENT_TOOLS
from src.core.config import settings
from src.core.exceptions import AgentStepLimitError, LLMResponseError, ToolInputError
from src.schemas.common import TokenUsage


def build_chat_model() -> BaseChatModel:
    # vLLM ignores the key unless it was started with --api-key.
    api_key = settings.llm_api_key or SecretStr("EMPTY")

    return ChatOpenAI(
        model_name=settings.llm_model,
        openai_api_base=settings.llm_base_url,
        openai_api_key=api_key,
        temperature=settings.agent_temperature,
        max_tokens=settings.agent_max_tokens,
        request_timeout=settings.llm_timeout_seconds,
    )


def build_graph(model: BaseChatModel | None = None) -> Any:
    llm = (model or build_chat_model()).bind_tools(AGENT_TOOLS, parallel_tool_calls=False)

    async def call_model(state: MessagesState) -> dict[str, Any]:
        return {"messages": [await llm.ainvoke(state["messages"])]}

    builder = StateGraph(MessagesState, context_schema=AgentContext)

    builder.add_node("agent", call_model)

    builder.add_node(
        "tools",
        ToolNode(AGENT_TOOLS, handle_tool_errors=(ToolInputError, ValidationError)),
    )

    builder.add_edge(START, "agent")
    builder.add_conditional_edges("agent", tools_condition)
    builder.add_edge("tools", "agent")

    return builder.compile()


@lru_cache(maxsize=1)
def _default_graph() -> Any:
    return build_graph()


async def run_agent(
    request: AgentRunRequest,
    *,
    graph: Any | None = None,
) -> AgentRunResponse:
    await require_workspace_member(request.workspace_id, request.user_id, write=False)

    context = AgentContext(
        workspace_id=request.workspace_id,
        user_id=request.user_id,
        run_id=uuid4(),
        meeting_ids=request.meeting_ids,
    )

    messages = [
        SystemMessage(build_system_prompt(today=datetime.now(UTC).date())),
        HumanMessage(request.message),
    ]

    # Each turn is two graph steps (agent, then tools), plus the final answer.
    config = {"recursion_limit": settings.agent_max_steps * 2 + 1}

    try:
        result = await (graph or _default_graph()).ainvoke(
            {"messages": messages},
            config=config,
            context=context,
        )
    except GraphRecursionError as exc:
        raise AgentStepLimitError(
            "Agent did not finish within the step limit.",
            details={"max_steps": settings.agent_max_steps},
        ) from exc

    history = result["messages"]
    final = history[-1]
    answer = final.text.strip() if isinstance(final, AIMessage) else ""

    if not answer:
        raise LLMResponseError("Agent returned an empty answer.")

    return AgentRunResponse(
        run_id=context.run_id,
        answer=answer,
        proposals=context.proposals,
        steps=[
            AgentToolStep(tool=message.name or "unknown", ok=message.status != "error")
            for message in history
            if isinstance(message, ToolMessage)
        ],
        usage=_total_usage(history),
    )


def _total_usage(history: list[Any]) -> TokenUsage:
    input_tokens = output_tokens = 0

    for message in history:
        if isinstance(message, AIMessage) and message.usage_metadata:
            input_tokens += message.usage_metadata["input_tokens"]
            output_tokens += message.usage_metadata["output_tokens"]

    return TokenUsage(input_tokens=input_tokens, output_tokens=output_tokens)
