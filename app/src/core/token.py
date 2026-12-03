from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from enum import IntEnum

from app.src.core.config import settings
from app.src.core.exceptions import TokenBudgetExceededError

TokenCounter = Callable[[str], int]
TokenTruncator = Callable[[str, int], str]


class Priority(IntEnum):
    """
    Higher value means more important.

    Typical order:

        SYSTEM
        USER
        NOTES
        RAG
        TRANSCRIPT
        WEB
        HISTORY
    """

    LOW = 10
    MEDIUM = 20
    HIGH = 30
    CRITICAL = 40


@dataclass(frozen=True, slots=True)
class ContextItem:
    name: str
    content: str

    priority: Priority = Priority.MEDIUM

    required: bool = False

    max_tokens: int | None = None


@dataclass(frozen=True, slots=True)
class AllocatedContext:
    name: str

    content: str

    original_tokens: int

    used_tokens: int

    truncated: bool


@dataclass(frozen=True, slots=True)
class TokenBudgetResult:
    items: tuple[AllocatedContext, ...]

    input_tokens: int

    input_limit: int

    output_tokens: int

    safety_margin: int

    @property
    def remaining_tokens(self) -> int:
        return max(
            self.input_limit - self.input_tokens,
            0,
        )

    @property
    def was_truncated(self) -> bool:
        return any(item.truncated for item in self.items)


class TokenBudget:
    """
    Small deterministic token-budget allocator.

    It does NOT:
    - call Gemma
    - summarize text
    - perform RAG
    - perform web search

    It only decides how much context may be sent to the LLM.
    """

    def __init__(
        self,
        *,
        counter: TokenCounter,
        truncator: TokenTruncator,
        context_limit: int | None = None,
        output_tokens: int | None = None,
        safety_margin: int | None = None,
    ) -> None:
        self.counter = counter
        self.truncator = truncator

        self.context_limit = context_limit or settings.llm_context_limit

        self.output_tokens = output_tokens or settings.llm_output_limit

        self.safety_margin = (
            safety_margin if safety_margin is not None else settings.llm_safety_margin
        )

        self._validate()

    # =========================================================================
    # Limits
    # =========================================================================

    @property
    def input_limit(self) -> int:
        return self.context_limit - self.output_tokens - self.safety_margin

    def _validate(self) -> None:
        if self.context_limit <= 0:
            raise ValueError("context_limit must be positive.")

        if self.output_tokens <= 0:
            raise ValueError("output_tokens must be positive.")

        if self.safety_margin < 0:
            raise ValueError("safety_margin cannot be negative.")

        if self.input_limit <= 0:
            raise ValueError("Token budget leaves no room for input.")

    # =========================================================================
    # Allocation
    # =========================================================================

    def allocate(
        self,
        items: list[ContextItem],
    ) -> TokenBudgetResult:
        if not items:
            return TokenBudgetResult(
                items=(),
                input_tokens=0,
                input_limit=self.input_limit,
                output_tokens=self.output_tokens,
                safety_margin=self.safety_margin,
            )

        measured = [
            (
                item,
                self.counter(item.content),
            )
            for item in items
            if item.content.strip()
        ]

        # Highest priority first.
        measured.sort(
            key=lambda entry: (
                -entry[0].priority,
                not entry[0].required,
            )
        )

        remaining = self.input_limit

        allocated: list[AllocatedContext] = []

        for item, original_tokens in measured:
            if remaining <= 0:
                if item.required:
                    raise TokenBudgetExceededError(
                        f"Required context '{item.name}' does not fit in the token budget."
                    )

                continue

            allowed = remaining

            if item.max_tokens is not None:
                allowed = min(
                    allowed,
                    item.max_tokens,
                )

            if original_tokens <= allowed:
                allocated.append(
                    AllocatedContext(
                        name=item.name,
                        content=item.content,
                        original_tokens=original_tokens,
                        used_tokens=original_tokens,
                        truncated=False,
                    )
                )

                remaining -= original_tokens
                continue

            if allowed <= 0:
                if item.required:
                    raise TokenBudgetExceededError(
                        f"Required context '{item.name}' received no available tokens."
                    )

                continue

            truncated_content = self.truncator(
                item.content,
                allowed,
            )

            used_tokens = self.counter(truncated_content)

            if used_tokens > allowed:
                raise TokenBudgetExceededError(
                    f"Token truncator violated its contract: {used_tokens} > {allowed}."
                )

            if not truncated_content.strip() and item.required:
                raise TokenBudgetExceededError(
                    f"Required context '{item.name}' could not be preserved."
                )

            if truncated_content.strip():
                allocated.append(
                    AllocatedContext(
                        name=item.name,
                        content=truncated_content,
                        original_tokens=original_tokens,
                        used_tokens=used_tokens,
                        truncated=True,
                    )
                )

                remaining -= used_tokens

        total = sum(item.used_tokens for item in allocated)

        if total > self.input_limit:
            raise TokenBudgetExceededError(
                "Final allocated context exceeds the available input budget."
            )

        return TokenBudgetResult(
            items=tuple(allocated),
            input_tokens=total,
            input_limit=self.input_limit,
            output_tokens=self.output_tokens,
            safety_margin=self.safety_margin,
        )
