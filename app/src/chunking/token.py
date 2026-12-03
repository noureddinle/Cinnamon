from __future__ import annotations

from functools import lru_cache
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from transformers import PreTrainedTokenizerBase

from app.src.embedding.model import get_embedding_model


@lru_cache(maxsize=1)
def get_chunk_tokenizer() -> PreTrainedTokenizerBase:
    model = get_embedding_model()

    tokenizer = model.tokenizer

    if tokenizer is None:
        raise RuntimeError("Embedding model has no tokenizer.")

    return tokenizer


def count_tokens(
    text: str,
) -> int:
    if not text:
        return 0

    tokenizer = get_chunk_tokenizer()

    encoded = tokenizer(
        text,
        add_special_tokens=True,
        truncation=False,
        return_attention_mask=False,
    )

    return len(encoded["input_ids"])


def split_text_by_tokens(
    text: str,
    *,
    max_tokens: int,
) -> list[str]:
    """
    Hard token split.

    Used only when a single transcript unit is too large.
    """

    if not text.strip():
        return []

    if max_tokens <= 0:
        raise ValueError("max_tokens must be positive.")

    tokenizer = get_chunk_tokenizer()

    if count_tokens(text) <= max_tokens:
        return [text.strip()]

    special_token_count = len(
        tokenizer(
            "",
            add_special_tokens=True,
            return_attention_mask=False,
        )["input_ids"]
    )

    content_limit = max_tokens - special_token_count

    if content_limit <= 0:
        raise ValueError("max_tokens is smaller than tokenizer overhead.")

    token_ids = tokenizer.encode(
        text,
        add_special_tokens=False,
    )

    pieces: list[str] = []

    for start in range(
        0,
        len(token_ids),
        content_limit,
    ):
        ids = token_ids[start : start + content_limit]

        piece = tokenizer.decode(
            ids,
            skip_special_tokens=True,
            clean_up_tokenization_spaces=False,
        ).strip()

        if piece:
            pieces.append(piece)

    return pieces
