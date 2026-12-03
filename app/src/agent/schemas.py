from __future__ import annotations

from datetime import date, datetime
from enum import StrEnum
from typing import Literal
from uuid import UUID

from pydantic import Field

from app.src.schemas.common import BaseSchema, TokenUsage

ActionItemPriority = Literal["low", "normal", "high", "urgent"]


class ProposalKind(StrEnum):
    CREATE_ACTION_ITEM = "create_action_item"


class ProposalStatus(StrEnum):
    PENDING = "pending"
    REJECTED = "rejected"
    EXECUTED = "executed"
    EXPIRED = "expired"


class AgentRunRequest(BaseSchema):
    workspace_id: UUID
    user_id: UUID
    message: str = Field(min_length=2, max_length=4_000)

    # Optional scope: the agent can only read and act on these meetings.
    meeting_ids: list[UUID] | None = Field(default=None, min_length=1, max_length=50)


class AgentToolStep(BaseSchema):
    tool: str
    ok: bool


class AgentRunResponse(BaseSchema):
    run_id: UUID
    answer: str
    proposals: list[AgentProposal] = Field(default_factory=list)
    steps: list[AgentToolStep] = Field(default_factory=list)
    usage: TokenUsage = Field(default_factory=TokenUsage)


class CreateActionItemPayload(BaseSchema):
    meeting_id: UUID
    task: str = Field(min_length=3, max_length=500)
    assignee_name: str | None = Field(default=None, max_length=255)
    due_date: date | None = None
    priority: ActionItemPriority = "normal"


class AgentProposal(BaseSchema):
    id: UUID
    workspace_id: UUID
    agent_run_id: UUID
    kind: ProposalKind
    status: ProposalStatus
    summary: str
    payload: CreateActionItemPayload
    expires_at: datetime
    created_at: datetime
    decided_at: datetime | None = None
    result_entity_id: UUID | None = None


class ProposalDecisionRequest(BaseSchema):
    workspace_id: UUID
    user_id: UUID
    reason: str | None = Field(default=None, max_length=1_000)


AgentRunResponse.model_rebuild()