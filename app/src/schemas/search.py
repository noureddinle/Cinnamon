from __future__ import annotations

from datetime import datetime
from enum import StrEnum

from pydantic import Field, HttpUrl

from app.src.schemas.common import BaseSchema


class SearchSource(StrEnum):
    WEB = "web"
    MEETING = "meeting"


class SearchRequest(BaseSchema):
    query: str = Field(
        min_length=2,
        max_length=1000,
    )

    max_results: int = Field(
        default=8,
        ge=1,
        le=20,
    )


class WebSearchResult(BaseSchema):
    title: str

    url: HttpUrl

    snippet: str

    published_at: datetime | None = None


class MeetingSearchResult(BaseSchema):
    meeting_id: str

    meeting_title: str | None = None

    content: str

    similarity: float = Field(
        ge=0,
        le=1,
    )

    start: float | None = Field(
        default=None,
        ge=0,
    )

    end: float | None = Field(
        default=None,
        ge=0,
    )


class SearchResponse(BaseSchema):
    query: str

    web_results: list[WebSearchResult] = Field(
        default_factory=list,
    )

    meeting_results: list[MeetingSearchResult] = Field(
        default_factory=list,
    )
