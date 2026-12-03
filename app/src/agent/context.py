from __future__ import annotations

from dataclasses import dataclass, field
from uuid import UUID

from app.src.agent.schemas import AgentProposal
from app.src.core.exceptions import ToolInputError


@dataclass(slots=True)
class AgentContext:
    workspace_id: UUID
    user_id: UUID
    run_id: UUID
    meeting_ids: list[UUID] | None = None
    proposals: list[AgentProposal] = field(default_factory=list)

    def scoped_meeting_ids(self, requested: list[UUID] | None) -> list[UUID] | None:
        """Restrict requested meetings to the run's scope. None means no restriction."""
        if self.meeting_ids is None:
            return requested

        if requested is None:
            return list(self.meeting_ids)

        allowed = [meeting_id for meeting_id in requested if meeting_id in self.meeting_ids]

        if not allowed:
            raise ToolInputError("Those meetings are outside the scope of this conversation.")

        return allowed

    def require_in_scope(self, meeting_id: UUID) -> None:
        if self.meeting_ids is not None and meeting_id not in self.meeting_ids:
            raise ToolInputError("That meeting is outside the scope of this conversation.")