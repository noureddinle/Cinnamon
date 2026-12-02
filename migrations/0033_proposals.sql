BEGIN;

CREATE TABLE proposals (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    workspace_id UUID NOT NULL REFERENCES workspaces(id) ON DELETE CASCADE,
    requested_by_user_id UUID REFERENCES users(id) ON DELETE SET NULL,
    run_id UUID NOT NULL,
    kind VARCHAR(50) NOT NULL,
    status VARCHAR(20) NOT NULL DEFAULT 'pending',
    summary TEXT NOT NULL,
    payload JSONB NOT NULL,
    idempotency_key VARCHAR(64) NOT NULL,
    decided_by_user_id UUID REFERENCES users(id) ON DELETE SET NULL,
    decided_at TIMESTAMPTZ,
    executed_at TIMESTAMPTZ,
    result_entity_type VARCHAR(100),
    result_entity_id UUID,
    rejection_reason TEXT,
    expires_at TIMESTAMPTZ NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),

    CONSTRAINT proposals_kind_check
        CHECK (kind IN ('create_action_item')),
    CONSTRAINT proposals_status_check
        CHECK (status IN ('pending', 'rejected', 'executed', 'expired')),
    CONSTRAINT proposals_summary_not_blank
        CHECK (btrim(summary) <> ''),
    CONSTRAINT proposals_payload_object
        CHECK (jsonb_typeof(payload) = 'object'),
    CONSTRAINT proposals_idempotency_key_check
        CHECK (idempotency_key ~ '^[0-9a-f]{64}$'),
    CONSTRAINT proposals_decision_check
        CHECK ((status = 'pending') = (decided_at IS NULL)),
    CONSTRAINT proposals_execution_check
        CHECK ((status = 'executed') = (executed_at IS NOT NULL AND result_entity_id IS NOT NULL))
);

-- The same proposal can be pending only once per workspace.
CREATE UNIQUE INDEX proposals_pending_idempotency_uq
    ON proposals (workspace_id, idempotency_key)
    WHERE status = 'pending';

CREATE INDEX proposals_workspace_status_idx
    ON proposals (workspace_id, status, created_at DESC);

CREATE INDEX proposals_run_idx
    ON proposals (run_id);

CREATE TRIGGER proposals_set_updated_at
BEFORE UPDATE ON proposals
FOR EACH ROW
EXECUTE FUNCTION set_updated_at();

COMMENT ON TABLE proposals IS 'Actions drafted by the AI agent. Nothing executes until a workspace member approves.';

COMMIT;