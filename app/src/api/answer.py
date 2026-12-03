from __future__ import annotations

from fastapi import APIRouter

from app.src.rag.answer import (
    answer_question,
)
from app.src.schemas.rag import (
    RAGAnswerResponse,
    RAGQuestionRequest,
)

router = APIRouter(
    prefix="/rag",
    tags=["RAG"],
)


@router.post(
    "/answer",
    response_model=RAGAnswerResponse,
)
async def answer_with_rag(
    request: RAGQuestionRequest,
) -> RAGAnswerResponse:
    return await answer_question(request)
