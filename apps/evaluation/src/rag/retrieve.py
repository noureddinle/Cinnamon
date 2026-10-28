from __future__ import annotations

from src.core.config import settings
from src.embedding.query import (
    embed_query,
)
from src.rag.sources import (
    select_sources,
)
from src.schemas.embedding import (
    QueryEmbeddingRequest,
)
from src.schemas.rag import (
    RAGQuestionRequest,
    RAGSource,
)
from src.schemas.vector import (
    VectorSearchRequest,
)
from src.vector.search import (
    search_chunks,
)


async def retrieve_sources(
    request: RAGQuestionRequest,
) -> list[RAGSource]:
    query_embedding = await embed_query(QueryEmbeddingRequest(query=request.question))

    # Retrieve more candidates than necessary because the
    # selection stage removes redundant overlapping chunks.
    candidate_limit = min(
        request.top_k * 3,
        50,
    )

    minimum_score = (
        request.min_score if request.min_score is not None else settings.rag_default_min_score
    )

    search = await search_chunks(
        VectorSearchRequest(
            workspace_id=(request.workspace_id),
            meeting_ids=(request.meeting_ids),
            query_embedding=(query_embedding.embedding),
            embedding_model=(query_embedding.model),
            limit=candidate_limit,
            min_score=minimum_score,
        )
    )

    return select_sources(
        search.results,
        limit=request.top_k,
    )
