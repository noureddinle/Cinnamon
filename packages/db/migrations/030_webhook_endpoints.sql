BEGIN;

CREATE TABLE webhook_endpoints (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    workspace_id UUID NOT NULL REFERENCES workspaces(id) ON DELETE CASCADE,
    created_by_user_id UUID REFERENCES users(id) ON DELETE SET NULL,
    url TEXT NOT NULL,
    secret_hash CHAR(64) NOT NULL,
    subscribed_events TEXT[] NOT NULL DEFAULT '{}',
    status VARCHAR(20) NOT NULL DEFAULT 'active',
    failure_count INTEGER NOT NULL DEFAULT 0,
    last_success_at TIMESTAMPTZ,
    last_failure_at TIMESTAMPTZ,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    deleted_at TIMESTAMPTZ,

    CONSTRAINT webhook_endpoints_url_check
        CHECK (url ~ '^https://'),
    CONSTRAINT webhook_endpoints_status_check
        CHECK (status IN ('active', 'disabled')),
    CONSTRAINT webhook_endpoints_failure_count_check
        CHECK (failure_count >= 0)
);

CREATE UNIQUE INDEX webhook_endpoints_workspace_url_uq
    ON webhook_endpoints (workspace_id, url)
    WHERE deleted_at IS NULL;

CREATE INDEX webhook_endpoints_workspace_status_idx
    ON webhook_endpoints (workspace_id, status)
    WHERE deleted_at IS NULL;

CREATE INDEX webhook_endpoints_events_gin_idx
    ON webhook_endpoints USING GIN (subscribed_events)
    WHERE deleted_at IS NULL;

CREATE TRIGGER webhook_endpoints_set_updated_at
BEFORE UPDATE ON webhook_endpoints
FOR EACH ROW
EXECUTE FUNCTION set_updated_at();

COMMENT ON TABLE webhook_endpoints IS 'Workspace-configured outbound webhook destinations. Secrets are stored as hashes.';

COMMIT;