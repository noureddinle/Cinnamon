"""
Proposal storage and the approval path.

The model can only create pending proposals. Approval is deterministic code:
it re-checks permissions, writes the action item and the audit log in one
transaction, and never calls the model. Approving twice returns the same
result instead of creating a second action item.
"""

from __future__ import annotations

import hashlib
import json
from datetime import UTC, datetime, timedelta
from typing import Any
from uuid import UUID

import asyncpg

from app.src.agent.schemas import (
    AgentProposal,
    CreateActionItemPayload,
    ProposalKind,
    ProposalStatus,
)
from app.src.core.config import settings
from app.src.core.exceptions import (
    ProposalNotFoundError,
    ProposalStateError,
    ToolInputError,
    WorkspaceAccessError,
)
from app.src.vector.connection import vector_database

_WRITE_ROLES = ("owner", "admin", "member")

_MEMBER_ROLE_SQL = """
SELECT role
FROM workspace_members
WHERE workspace_id = $1
  AND user_id = $2
  AND status = 'active'
  AND deleted_at IS NULL
"""

_CURRENT_ANALYSIS_SQL = """
SELECT ma.id
FROM meeting_analyses ma
JOIN meetings m ON m.id = ma.meeting_id
WHERE ma.meeting_id = $1
  AND m.workspace_id = $2
  AND m.deleted_at IS NULL
  AND ma.is_current
"""

_INSERT_PROPOSAL_SQL = """
INSERT INTO agent_proposals (
    workspace_id, requested_by_user_id, agent_run_id, kind,
    summary, payload, idempotency_key, expires_at
)
VALUES ($1, $2, $3, $4, $5, $6::jsonb, $7, $8)
ON CONFLICT (workspace_id, idempotency_key) WHERE status = 'pending'
DO NOTHING
RETURNING *
"""

_PENDING_BY_KEY_SQL = """
SELECT *
FROM agent_proposals
WHERE workspace_id = $1
  AND idempotency_key = $2
  AND status = 'pending'
"""

_GET_PROPOSAL_SQL = """
SELECT *
FROM agent_proposals
WHERE id = $1
  AND workspace_id = $2
"""

_LOCK_PROPOSAL_SQL = """
SELECT *
FROM agent_proposals
WHERE id = $1
  AND workspace_id = $2
FOR UPDATE
"""

_INSERT_ACTION_ITEM_SQL = """
INSERT INTO action_items (meeting_analysis_id, task, assignee_name, due_date, priority)
VALUES ($1, $2, $3, $4, $5)
RETURNING id
"""

_MARK_EXECUTED_SQL = """
UPDATE agent_proposals
SET status = 'executed',
    decided_by_user_id = $2,
    decided_at = NOW(),
    executed_at = NOW(),
    result_entity_type = 'action_item',
    result_entity_id = $3
WHERE id = $1
RETURNING *
"""

_MARK_REJECTED_SQL = """
UPDATE agent_proposals
SET status = 'rejected',
    decided_by_user_id = $2,
    decided_at = NOW(),
    rejection_reason = $3
WHERE id = $1
RETURNING *
"""

_MARK_EXPIRED_SQL = """
UPDATE agent_proposals
SET status = 'expired',
    decided_at = NOW()
WHERE id = $1
"""

_INSERT_AUDIT_SQL = """
INSERT INTO audit_logs (workspace_id, actor_user_id, action, entity_type, entity_id, metadata)
VALUES ($1, $2, $3, $4, $5, $6::jsonb)
"""


# =============================================================================
# Permissions
# =============================================================================


async def require_workspace_member(workspace_id: UUID, user_id: UUID, *, write: bool) -> None:
    async with vector_database.connection() as connection:
        await _require_member(connection, workspace_id, user_id, write=write)


async def _require_member(
    connection: asyncpg.pool.PoolConnectionProxy,
    workspace_id: UUID,
    user_id: UUID,
    *,
    write: bool,
) -> None:
    role = await connection.fetchval(_MEMBER_ROLE_SQL, workspace_id, user_id)

    if role is None:
        raise WorkspaceAccessError("User is not an active member of this workspace.")

    if write and role not in _WRITE_ROLES:
        raise WorkspaceAccessError("This workspace role cannot change data.")


# =============================================================================
# Creating proposals (called by agent tools)
# =============================================================================


async def create_action_item_proposal(
    *,
    workspace_id: UUID,
    user_id: UUID,
    run_id: UUID,
    payload: CreateActionItemPayload,
) -> AgentProposal:
    """Store a pending proposal, or return the identical one already pending."""
    key = _idempotency_key(ProposalKind.CREATE_ACTION_ITEM, payload)
    expires_at = datetime.now(UTC) + timedelta(hours=settings.agent_proposal_ttl_hours)

    async with vector_database.connection() as connection:
        await _require_member(connection, workspace_id, user_id, write=True)

        analysis_id = await connection.fetchval(
            _CURRENT_ANALYSIS_SQL, payload.meeting_id, workspace_id
        )

        if analysis_id is None:
            raise ToolInputError(
                "That meeting does not exist in this workspace or has not been analyzed yet."
            )

        row = await connection.fetchrow(
            _INSERT_PROPOSAL_SQL,
            workspace_id,
            user_id,
            run_id,
            ProposalKind.CREATE_ACTION_ITEM.value,
            _summarize(payload),
            _dump_payload(payload),
            key,
            expires_at,
        )

        if row is None:
            row = await connection.fetchrow(_PENDING_BY_KEY_SQL, workspace_id, key)

    if row is None:
        raise ProposalStateError("Proposal could not be stored.")

    return _to_proposal(row)


# =============================================================================
# Reading and deciding (called by the API, never by the model)
# =============================================================================


async def get_proposal(proposal_id: UUID, *, workspace_id: UUID, user_id: UUID) -> AgentProposal:
    async with vector_database.connection() as connection:
        await _require_member(connection, workspace_id, user_id, write=False)
        row = await connection.fetchrow(_GET_PROPOSAL_SQL, proposal_id, workspace_id)

    if row is None:
        raise ProposalNotFoundError("Proposal not found.")

    return _to_proposal(row)


async def approve_proposal(
    proposal_id: UUID, *, workspace_id: UUID, user_id: UUID
) -> AgentProposal:
    expired = False

    async with vector_database.connection() as connection, connection.transaction():
        await _require_member(connection, workspace_id, user_id, write=True)

        row = await connection.fetchrow(_LOCK_PROPOSAL_SQL, proposal_id, workspace_id)

        if row is None:
            raise ProposalNotFoundError("Proposal not found.")

        proposal = _to_proposal(row)

        # Idempotent: a repeated approval returns the original result.
        if proposal.status == ProposalStatus.EXECUTED:
            return proposal

        if proposal.status != ProposalStatus.PENDING:
            raise ProposalStateError(
                f"Proposal is {proposal.status.value} and cannot be approved."
            )

        if proposal.expires_at <= datetime.now(UTC):
            await connection.execute(_MARK_EXPIRED_SQL, proposal_id)
            expired = True

        else:
            analysis_id = await connection.fetchval(
                _CURRENT_ANALYSIS_SQL, proposal.payload.meeting_id, workspace_id
            )

            if analysis_id is None:
                raise ProposalStateError(
                    "The meeting for this proposal no longer has a current analysis."
                )

            action_item_id = await connection.fetchval(
                _INSERT_ACTION_ITEM_SQL,
                analysis_id,
                proposal.payload.task,
                proposal.payload.assignee_name,
                proposal.payload.due_date,
                proposal.payload.priority,
            )

            executed = await connection.fetchrow(
                _MARK_EXECUTED_SQL, proposal_id, user_id, action_item_id
            )

            await _audit(
                connection,
                workspace_id=workspace_id,
                user_id=user_id,
                action="agent_proposal.executed",
                entity_type="action_item",
                entity_id=action_item_id,
                proposal=proposal,
            )

            return _to_proposal(executed)

    # Raised after the transaction so the 'expired' status is committed.
    if expired:
        raise ProposalStateError("Proposal has expired and cannot be approved.")

    raise AssertionError("unreachable")


async def reject_proposal(
    proposal_id: UUID, *, workspace_id: UUID, user_id: UUID, reason: str | None
) -> AgentProposal:
    async with vector_database.connection() as connection, connection.transaction():
        await _require_member(connection, workspace_id, user_id, write=True)

        row = await connection.fetchrow(_LOCK_PROPOSAL_SQL, proposal_id, workspace_id)

        if row is None:
            raise ProposalNotFoundError("Proposal not found.")

        proposal = _to_proposal(row)

        if proposal.status == ProposalStatus.REJECTED:
            return proposal

        if proposal.status != ProposalStatus.PENDING:
            raise ProposalStateError(
                f"Proposal is {proposal.status.value} and cannot be rejected."
            )

        rejected = await connection.fetchrow(_MARK_REJECTED_SQL, proposal_id, user_id, reason)

        await _audit(
            connection,
            workspace_id=workspace_id,
            user_id=user_id,
            action="agent_proposal.rejected",
            entity_type="agent_proposal",
            entity_id=proposal_id,
            proposal=proposal,
        )

    return _to_proposal(rejected)


# =============================================================================
# Helpers
# =============================================================================


async def _audit(
    connection: asyncpg.pool.PoolConnectionProxy,
    *,
    workspace_id: UUID,
    user_id: UUID,
    action: str,
    entity_type: str,
    entity_id: UUID,
    proposal: AgentProposal,
) -> None:
    metadata = {
        "proposal_id": str(proposal.id),
        "agent_run_id": str(proposal.agent_run_id),
        "kind": proposal.kind.value,
    }

    await connection.execute(
        _INSERT_AUDIT_SQL,
        workspace_id,
        user_id,
        action,
        entity_type,
        entity_id,
        json.dumps(metadata),
    )


def _idempotency_key(kind: ProposalKind, payload: CreateActionItemPayload) -> str:
    canonical = json.dumps(
        {"kind": kind.value, "payload": json.loads(_dump_payload(payload))},
        sort_keys=True,
        separators=(",", ":"),
    )
    return hashlib.sha256(canonical.encode()).hexdigest()


def _dump_payload(payload: CreateActionItemPayload) -> str:
    # Stored in snake_case; the API still serializes it in camelCase.
    return payload.model_dump_json(by_alias=False)


def _summarize(payload: CreateActionItemPayload) -> str:
    parts = [f"Create action item: {payload.task}"]

    if payload.assignee_name:
        parts.append(f"assigned to {payload.assignee_name}")

    if payload.due_date:
        parts.append(f"due {payload.due_date.isoformat()}")

    return ", ".join(parts)


def _to_proposal(row: Any) -> AgentProposal:
    raw_payload = row["payload"]
    payload = json.loads(raw_payload) if isinstance(raw_payload, str) else raw_payload

    return AgentProposal(
        id=row["id"],
        workspace_id=row["workspace_id"],
        agent_run_id=row["agent_run_id"],
        kind=ProposalKind(row["kind"]),
        status=ProposalStatus(row["status"]),
        summary=row["summary"],
        payload=CreateActionItemPayload.model_validate(payload),
        expires_at=row["expires_at"],
        created_at=row["created_at"],
        decided_at=row["decided_at"],
        result_entity_id=row["result_entity_id"],
    )