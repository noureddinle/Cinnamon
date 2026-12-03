"""
Web search through Tavily, used by the agent's search_web tool.

Queries leave our system, so they are checked for private details before
sending. Results are third-party text: the agent treats them as untrusted.
"""

from __future__ import annotations

import re
from typing import Literal

import httpx
from pydantic import Field

from src.core.config import settings
from src.core.exceptions import ConfigurationError, SearchUnavailableError, ToolInputError
from src.schemas.common import BaseSchema

TAVILY_URL = "https://api.tavily.com/search"

MAX_QUERY_CHARS = 200

MAX_SNIPPET_CHARS = 800

TimeRange = Literal["day", "week", "month", "year"]

# Things that must never leave the system inside a search query.
_EMAIL = re.compile(r"[\w.+-]+@[\w-]+\.[\w.-]+")

_UUID = re.compile(r"\b[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}\b", re.I)

_NUMBER_RUN = re.compile(r"\+?\d[\d\s().-]*\d")

# Phone, card and account numbers have 9+ digits; years and versions do not.
_MAX_DIGITS_IN_A_RUN = 8


class WebResult(BaseSchema):
    title: str
    url: str
    snippet: str
    published_date: str | None = None


class WebSearchResponse(BaseSchema):
    query: str
    results: list[WebResult] = Field(default_factory=list)


def web_search_available() -> bool:
    return settings.web_search_enabled and settings.web_search_api_key is not None


def check_query(query: str) -> str:
    """Reject queries that are empty, too long or carry private details."""
    query = " ".join(query.split())

    if not query:
        raise ToolInputError("The search query is empty.")

    if len(query) > MAX_QUERY_CHARS:
        raise ToolInputError(
            f"Keep the search query under {MAX_QUERY_CHARS} characters and general."
        )

    if _EMAIL.search(query) or _UUID.search(query) or _has_long_number(query):
        raise ToolInputError(
            "The query contains private details (emails, numbers or ids). "
            "Search only for general, public information."
        )

    return query


def _has_long_number(query: str) -> bool:
    return any(
        sum(char.isdigit() for char in run.group()) > _MAX_DIGITS_IN_A_RUN
        for run in _NUMBER_RUN.finditer(query)
    )


async def search_web(
    query: str,
    *,
    time_range: TimeRange | None = None,
    client: httpx.AsyncClient | None = None,
) -> WebSearchResponse:
    if settings.web_search_api_key is None:
        raise ConfigurationError("web_search_api_key is required for web search.")

    query = check_query(query)

    body: dict[str, object] = {
        "query": query,
        "max_results": settings.web_search_max_results,
        "search_depth": "basic",
        "topic": "general",
        "include_answer": False,
        "include_raw_content": False,
    }
    if time_range is not None:
        body["time_range"] = time_range

    headers = {"Authorization": f"Bearer {settings.web_search_api_key.get_secret_value()}"}

    try:
        if client is None:
            async with httpx.AsyncClient(timeout=settings.web_search_timeout_seconds) as owned:
                response = await owned.post(TAVILY_URL, json=body, headers=headers)
        else:
            response = await client.post(TAVILY_URL, json=body, headers=headers)
        response.raise_for_status()
        payload = response.json()
    except (httpx.HTTPError, ValueError) as exc:
        raise SearchUnavailableError("Web search is unavailable.") from exc

    results = [
        WebResult(
            title=str(item.get("title") or "")[:300],
            url=str(item["url"]),
            snippet=str(item.get("content") or "")[:MAX_SNIPPET_CHARS],
            published_date=item.get("published_date"),
        )
        for item in payload.get("results", [])
        if isinstance(item, dict) and item.get("url")
    ]

    return WebSearchResponse(query=query, results=results)
