from __future__ import annotations

from pydantic import BaseModel, ValidationError

from app.src.core.exceptions import LLMResponseError
from src.inferance.vllm.builder import (
    build_structured_request,
)
from src.inferance.vllm.client import vllm_client
from src.inferance.vllm.parser import (
    parse_chat_response,
)
from app.src.schemas.llm import (
    StructuredLLMRequest,
)


async def generate_structured[T: BaseModel](
    request: StructuredLLMRequest,
    response_model: type[T],
) -> T:
    """
    Generate JSON constrained by vLLM and then validate it
    again with Pydantic.

    vLLM constraint = generation safety
    Pydantic validation = application safety
    """

    payload = build_structured_request(request)

    raw = await vllm_client.post(
        "chat/completions",
        payload,
    )

    response = parse_chat_response(raw)

    if not response.content:
        raise LLMResponseError("Structured response is empty.")

    try:
        return response_model.model_validate_json(response.content)

    except ValidationError as exc:
        raise LLMResponseError("Structured response failed schema validation.") from exc

    except ValueError as exc:
        raise LLMResponseError("Structured response is not valid JSON.") from exc
