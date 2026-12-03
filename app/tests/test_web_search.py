from __future__ import annotations

import json

import httpx
import pytest
from pydantic import SecretStr

from src.agent import web
from src.core.config import settings
from src.core.exceptions import SearchUnavailableError, ToolInputError


@pytest.fixture(autouse=True)
def api_key(monkeypatch):
    monkeypatch.setattr(settings, "web_search_api_key", SecretStr("tvly-test"))
    monkeypatch.setattr(settings, "web_search_max_results", 3)


def client_returning(handler):
    return httpx.AsyncClient(transport=httpx.MockTransport(handler))


@pytest.mark.asyncio
async def test_search_sends_safe_request_and_maps_results():
    seen = {}

    def handler(request):
        seen["auth"] = request.headers["authorization"]
        seen["body"] = json.loads(request.content)
        return httpx.Response(
            200,
            json={
                "results": [
                    {"title": "SOC 2", "url": "https://example.com/soc2", "content": "x" * 2000},
                    {"title": "no url"},
                ]
            },
        )

    async with client_returning(handler) as client:
        response = await web.search_web("  SOC 2   Type II requirements ", client=client)

    assert seen["auth"] == "Bearer tvly-test"
    assert seen["body"]["query"] == "SOC 2 Type II requirements"
    assert seen["body"]["max_results"] == 3
    assert seen["body"]["include_raw_content"] is False
    assert "time_range" not in seen["body"]
    assert len(response.results) == 1
    assert response.results[0].url == "https://example.com/soc2"
    assert len(response.results[0].snippet) == web.MAX_SNIPPET_CHARS


@pytest.mark.asyncio
async def test_time_range_is_forwarded():
    seen = {}

    def handler(request):
        seen.update(json.loads(request.content))
        return httpx.Response(200, json={"results": []})

    async with client_returning(handler) as client:
        await web.search_web("EU AI Act news", time_range="week", client=client)

    assert seen["time_range"] == "week"


@pytest.mark.parametrize(
    "query",
    [
        "",
        "x" * 201,
        "contract for ada@acme.com",
        "invoice +212 6 12 34 56 78",
        "meeting 33333333-3333-4333-8333-333333333333",
    ],
)
@pytest.mark.asyncio
async def test_private_or_invalid_queries_never_leave(query):
    def handler(request):
        pytest.fail("No request may be sent")

    async with client_returning(handler) as client:
        with pytest.raises(ToolInputError):
            await web.search_web(query, client=client)


@pytest.mark.asyncio
async def test_provider_errors_become_search_unavailable():
    async with client_returning(lambda request: httpx.Response(500)) as client:
        with pytest.raises(SearchUnavailableError):
            await web.search_web("SOC 2", client=client)


def test_web_search_is_unavailable_without_a_key(monkeypatch):
    monkeypatch.setattr(settings, "web_search_api_key", None)
    assert not web.web_search_available()


def test_years_and_versions_are_allowed():
    assert web.check_query("EU AI Act 2024-2025 changes") == "EU AI Act 2024-2025 changes"
    assert web.check_query("PostgreSQL 16.4 release notes") == "PostgreSQL 16.4 release notes"
