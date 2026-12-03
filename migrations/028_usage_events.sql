BEGIN;

CREATE TABLE usage_events (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    workspace_id UUID NOT NULL REFERENCES workspaces(id) ON DELETE CASCADE,
    user_id UUID REFERENCES users(id) ON DELETE SET NULL,
    meeting_id UUID REFERENCES meetings(id) ON DELETE SET NULL,
    event_type VARCHAR(100) NOT NULL,
    quantity NUMERIC(20,6) NOT NULL,
    unit VARCHAR(50) NOT NULL,
    idempotency_key VARCHAR(255),
    metadata JSONB NOT NULL DEFAULT '{}'::jsonb,
    occurred_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),

    CONSTRAINT usage_events_quantity_check
        CHECK (quantity >= 0),
    CONSTRAINT usage_events_metadata_object
        CHECK (jsonb_typeof(metadata) = 'object')
);

CREATE UNIQUE INDEX usage_events_workspace_idempotency_uq
    ON usage_events (workspace_id, idempotency_key)
    WHERE idempotency_key IS NOT NULL;

CREATE INDEX usage_events_workspace_type_time_idx
    ON usage_events (workspace_id, event_type, occurred_at DESC);

CREATE INDEX usage_events_meeting_idx
    ON usage_events (meeting_id, occurred_at DESC)
    WHERE meeting_id IS NOT NULL;

CREATE INDEX usage_events_user_idx
    ON usage_events (user_id, occurred_at DESC)
    WHERE user_id IS NOT NULL;

COMMENT ON TABLE usage_events IS 'Append-only metering events for quotas, analytics, and billing.';

COMMIT;
