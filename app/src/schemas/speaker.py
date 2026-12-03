from __future__ import annotations

from pydantic import Field, model_validator

from app.src.schemas.common import BaseSchema


class SpeakerTurn(BaseSchema):
    speaker: str = Field(
        min_length=1,
        max_length=100,
    )

    start: float = Field(ge=0)

    end: float = Field(gt=0)

    @model_validator(mode="after")
    def validate_times(self) -> SpeakerTurn:
        if self.end <= self.start:
            raise ValueError("Speaker turn end must be greater than start.")

        return self

    @property
    def duration(self) -> float:
        return self.end - self.start


class SpeakerDetectionRequest(BaseSchema):
    num_speakers: int | None = Field(
        default=None,
        ge=1,
        le=20,
    )

    min_speakers: int | None = Field(
        default=None,
        ge=1,
        le=20,
    )

    max_speakers: int | None = Field(
        default=None,
        ge=1,
        le=20,
    )

    @model_validator(mode="after")
    def validate_speaker_limits(
        self,
    ) -> SpeakerDetectionRequest:
        if self.num_speakers is not None and (
            self.min_speakers is not None or self.max_speakers is not None
        ):
            raise ValueError("num_speakers cannot be combined with min_speakers or max_speakers.")

        if (
            self.min_speakers is not None
            and self.max_speakers is not None
            and self.min_speakers > self.max_speakers
        ):
            raise ValueError("min_speakers cannot be greater than max_speakers.")

        return self


class SpeakerDetectionResponse(BaseSchema):
    speaker_count: int = Field(ge=0)

    turns: list[SpeakerTurn] = Field(
        default_factory=list,
    )
