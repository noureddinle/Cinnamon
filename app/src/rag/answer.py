from __future__ import annotations

from src.core.config import settings
from src.core.exceptions import (
    LLMResponseError,
    TokenBudgetExceededError,
)
from src.inference.vllm.builder import (
    build_structured_request,
)
from src.inference.vllm.client import (
    vllm_client,
)
from src.inference.vllm.parser import (
    parse_chat_response,
)
from src.inference.vllm.tokenizer import (
    count_message_tokens,
)
from src.rag.context import (
    build_context,
)
from src.rag.messages import (
    build_rag_messages,
)
from src.rag.retrieve import (
    retrieve_sources,
)
from src.schemas.llm import (
    ChatMessage,
    StructuredLLMRequest,
)
from src.schemas.rag import (
    GroundedAnswer,
    RAGAnswerResponse,
    RAGQuestionRequest,
    RAGSource,
)


async def answer_question(
    request: RAGQuestionRequest,
) -> RAGAnswerResponse:
    sources = await retrieve_sources(request)

    if not sources:
        return RAGAnswerResponse(
            answer=("I couldn't find relevant information in the available meeting evidence."),
            sources=[],
        )

    context = build_context(sources)

    if not context.sources:
        return RAGAnswerResponse(
            answer=("I couldn't fit relevant meeting evidence into the available context window."),
            sources=[],
        )

    messages = build_rag_messages(
        question=request.question,
        context=context,
    )

    _validate_token_budget(messages)

    structured_request = StructuredLLMRequest(
        messages=messages,
        max_tokens=(settings.rag_answer_tokens),
        temperature=0.1,
        tools=[],
        schema_name=("grounded_meeting_answer"),
        json_schema=(GroundedAnswer.model_json_schema(by_alias=False)),
    )

    payload = build_structured_request(structured_request)

    raw = await vllm_client.post(
        "chat/completions",
        payload,
    )

    response = parse_chat_response(raw)

    if not response.content:
        raise LLMResponseError("RAG generation returned an empty response.")

    try:
        grounded = GroundedAnswer.model_validate_json(response.content)

    except ValueError as exc:
        raise LLMResponseError("RAG response failed structured validation.") from exc

    cited_sources = _resolve_cited_sources(
        grounded.source_ids,
        context.sources,
    )

    return RAGAnswerResponse(
        answer=grounded.answer,
        sources=cited_sources,
        usage=response.usage,
    )


def _validate_token_budget(
    messages: list[ChatMessage],
) -> None:
    input_tokens = count_message_tokens(messages)

    total_reserved = input_tokens + settings.rag_answer_tokens + settings.llm_safety_margin

    if total_reserved > settings.llm_context_limit:
        raise TokenBudgetExceededError(
            (
                "RAG request exceeds the LLM context "
                f"window: {total_reserved} > "
                f"{settings.llm_context_limit}."
            ),
            details={
                "input_tokens": input_tokens,
                "output_tokens": (settings.rag_answer_tokens),
                "safety_margin": (settings.llm_safety_margin),
            },
        )


def _resolve_cited_sources(
    source_ids: list[str],
    available: list[RAGSource],
) -> list[RAGSource]:
    lookup = {source.source_id: source for source in available}

    result: list[RAGSource] = []

    seen: set[str] = set()

    for source_id in source_ids:
        if source_id in seen:
            continue

        source = lookup.get(source_id)

        if source is None:
            raise LLMResponseError(f"RAG model referenced an unknown source: {source_id}")

        seen.add(source_id)

        result.append(source)

    return result
