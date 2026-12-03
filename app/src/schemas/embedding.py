from __future__ import annotations

from pydantic import Field, model_validator

from app.src.schemas.common import BaseSchema


class EmbeddingDocument(BaseSchema):
    id: str = Field(
        min_length=1,
        max_length=255,
    )

    text: str = Field(
        min_length=1,
    )


class DocumentEmbedding(BaseSchema):
    id: str

    embedding: list[float]


class DocumentEmbeddingRequest(BaseSchema):
    documents: list[EmbeddingDocument] = Field(
        min_length=1,
        max_length=256,
    )

    @model_validator(mode="after")
    def validate_unique_ids(
        self,
    ) -> DocumentEmbeddingRequest:
        ids = [document.id for document in self.documents]

        if len(ids) != len(set(ids)):
            raise ValueError("Document IDs must be unique.")

        return self


class DocumentEmbeddingResponse(BaseSchema):
    model: str

    dimension: int = Field(
        gt=0,
    )

    embeddings: list[DocumentEmbedding]


class QueryEmbeddingRequest(BaseSchema):
    query: str = Field(
        min_length=1,
    )


class QueryEmbeddingResponse(BaseSchema):
    model: str

    dimension: int = Field(
        gt=0,
    )

    embedding: list[float]


class SimilarityResult(BaseSchema):
    id: str

    score: float = Field(
        ge=-1,
        le=1,
    )
