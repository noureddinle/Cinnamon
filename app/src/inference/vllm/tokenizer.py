from __future__ import annotations

from functools import lru_cache
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from transformers import PreTrainedTokenizerBase

from app.src.core.config import settings
from app.src.core.exceptions import ConfigurationError
from app.src.schemas.llm import ChatMessage


@lru_cache(maxsize=1)
def get_llm_tokenizer() -> PreTrainedTokenizerBase:
    try:
        from transformers import AutoTokenizer
    except ImportError as exc:
        raise ConfigurationError(
            "Install tokenizer dependencies with uv sync --extra llm."
        ) from exc

    token = None

    if settings.huggingface_token:
        token = settings.huggingface_token.get_secret_value()

    return AutoTokenizer.from_pretrained(
        settings.llm_model,
        token=token,
        use_fast=True,
    )


def count_text_tokens(
    text: str,
) -> int:
    if not text:
        return 0

    tokenizer = get_llm_tokenizer()

    return len(
        tokenizer.encode(
            text,
            add_special_tokens=False,
        )
    )


def truncate_text(
    text: str,
    *,
    max_tokens: int,
) -> str:
    if not text or max_tokens <= 0:
        return ""

    tokenizer = get_llm_tokenizer()

    token_ids = tokenizer.encode(
        text,
        add_special_tokens=False,
    )

    if len(token_ids) <= max_tokens:
        return text

    head_size = max_tokens // 2

    tail_size = max_tokens - head_size

    selected = [
        *token_ids[:head_size],
        *token_ids[-tail_size:],
    ]

    result = tokenizer.decode(
        selected,
        skip_special_tokens=True,
        clean_up_tokenization_spaces=False,
    )

    if not isinstance(result, str):
        raise TypeError("Tokenizer decode must return a string.")
    return result.strip()


def count_message_tokens(
    messages: list[ChatMessage],
) -> int:
    if not messages:
        return 0

    tokenizer = get_llm_tokenizer()

    raw_messages = [
        {
            "role": message.role.value,
            "content": (message.content or ""),
        }
        for message in messages
    ]

    tokens = tokenizer.apply_chat_template(
        raw_messages,
        tokenize=True,
        add_generation_prompt=True,
    )

    return len(tokens)
