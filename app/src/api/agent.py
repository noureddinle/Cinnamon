from __future__ import annotations

from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Query

from app.src.agent.graph import run_agent
from app.src.agent.proposals import (
    approve_proposal,
    get_proposal,
    reject_proposal,
)
from app.src.agent.schemas import (
    AgentProposal,
    AgentRunRequest,
    AgentRunResponse,
    ProposalDecisionRequest,
)

router = APIRouter(
    prefix="/agent",
    tags=["Agent"],
)


@router.post(
    "/runs",
    response_model=AgentRunResponse,
)
async def create_agent_run(
    request: AgentRunRequest,
) -> AgentRunResponse:
    return await run_agent(request)


@router.get(
    "/proposals/{proposal_id}",
    response_model=AgentProposal,
)
async def read_proposal(
    proposal_id: UUID,
    workspace_id: Annotated[UUID, Query(alias="workspaceId")],
    user_id: Annotated[UUID, Query(alias="userId")],
) -> AgentProposal:
    return await get_proposal(
        proposal_id,
        workspace_id=workspace_id,
        user_id=user_id,
    )


# Approval and rejection are plain code paths. The model is never involved.


@router.post(
    "/proposals/{proposal_id}/approve",
    response_model=AgentProposal,
)
async def approve_agent_proposal(
    proposal_id: UUID,
    request: ProposalDecisionRequest,
) -> AgentProposal:
    return await approve_proposal(
        proposal_id,
        workspace_id=request.workspace_id,
        user_id=request.user_id,
    )


@router.post(
    "/proposals/{proposal_id}/reject",
    response_model=AgentProposal,
)
async def reject_agent_proposal(
    proposal_id: UUID,
    request: ProposalDecisionRequest,
    ) -> AgentProposal:
    return await reject_proposal(
        proposal_id,
        workspace_id=request.workspace_id,
        user_id=request.user_id,
        reason=request.reason,
    )