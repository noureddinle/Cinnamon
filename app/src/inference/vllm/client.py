from __future__ import annotations

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from typing import Any

import httpx

from app.src.core.config import settings
from app.src.core.exceptions import (
    LLMResponseError,
    LLMTimeoutError,
    LLMUnavailableError,
)


class VLLMClient:
    """
    Async HTTP client for the vLLM server.

    Responsibilities:
    - connection pooling
    - authentication
    - timeouts
    - HTTP error handling

    Nothing else.
    """

    def __init__(self) -> None:
        headers = {
            "Accept": "application/json",
            "Content-Type": "application/json",
        }

        if settings.llm_api_key:
            headers["Authorization"] = "Bearer " + settings.llm_api_key.get_secret_value()

        self._client = httpx.AsyncClient(
            base_url=(settings.llm_base_url.rstrip("/") + "/"),
            headers=headers,
            timeout=httpx.Timeout(settings.llm_timeout_seconds),
            limits=httpx.Limits(
                max_connections=100,
                max_keepalive_connections=20,
            ),
        )

    async def post(
        self,
        path: str,
        payload: dict[str, Any],
    ) -> dict[str, Any]:
        try:
            response = await self._client.post(
                path,
                json=payload,
            )

        except httpx.TimeoutException as exc:
            raise LLMTimeoutError("vLLM request timed out.") from exc

        except httpx.RequestError as exc:
            raise LLMUnavailableError("Unable to connect to vLLM.") from exc

        await self._raise_for_status(response)

        try:
            data = response.json()

        except ValueError as exc:
            raise LLMResponseError("vLLM returned invalid JSON.") from exc

        if not isinstance(data, dict):
            raise LLMResponseError("vLLM returned an invalid response.")

        return data

    @asynccontextmanager
    async def stream(
        self,
        path: str,
        payload: dict[str, Any],
    ) -> AsyncIterator[httpx.Response]:
        try:
            async with self._client.stream(
                "POST",
                path,
                json=payload,
            ) as response:
                await self._raise_for_status(response)

                yield response

        except httpx.TimeoutException as exc:
            raise LLMTimeoutError("vLLM streaming request timed out.") from exc

        except httpx.RequestError as exc:
            raise LLMUnavailableError("vLLM streaming connection failed.") from exc

    async def get(
        self,
        url: str,
    ) -> httpx.Response:
        try:
            return await self._client.get(url)

        except httpx.TimeoutException as exc:
            raise LLMTimeoutError("vLLM request timed out.") from exc

        except httpx.RequestError as exc:
            raise LLMUnavailableError("Unable to connect to vLLM.") from exc

    async def close(self) -> None:
        await self._client.aclose()

    @staticmethod
    async def _raise_for_status(
        response: httpx.Response,
    ) -> None:
        if response.status_code < 400:
            return

        body = await response.aread()

        message = body.decode(errors="replace")[:2000]

        if response.status_code in {
            408,
            504,
        }:
            raise LLMTimeoutError(message or "vLLM request timed out.")

        if response.status_code in {
            429,
            502,
            503,
        }:
            raise LLMUnavailableError(message or "vLLM is temporarily unavailable.")

        raise LLMResponseError(message or (f"vLLM returned HTTP {response.status_code}."))


vllm_client = VLLMClient()
