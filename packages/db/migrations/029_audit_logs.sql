BEGIN;

CREATE TABLE audit_logs (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    workspace_id UUID REFERENCES workspaces(id) ON DELETE CASCADE,
    actor_user_id UUID REFERENCES users(id) ON DELETE SET NULL,
    action VARCHAR(150) NOT NULL,
    entity_type VARCHAR(100),
    entity_id UUID,
    request_id VARCHAR(255),
    ip_address INET,
    user_agent TEXT,
    metadata JSONB NOT NULL DEFAULT '{}'::jsonb,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),

    CONSTRAINT audit_logs_action_not_blank
        CHECK (btrim(action) <> ''),
    CONSTRAINT audit_logs_metadata_object
        CHECK (jsonb_typeof(metadata) = 'object')
);

CREATE INDEX audit_logs_workspace_created_idx
    ON audit_logs (workspace_id, created_at DESC)
    WHERE workspace_id IS NOT NULL;

CREATE INDEX audit_logs_actor_created_idx
    ON audit_logs (actor_user_id, created_at DESC)
    WHERE actor_user_id IS NOT NULL;

CREATE INDEX audit_logs_entity_idx
    ON audit_logs (entity_type, entity_id, created_at DESC)
    WHERE entity_type IS NOT NULL AND entity_id IS NOT NULL;

CREATE INDEX audit_logs_request_id_idx
    ON audit_logs (request_id)
    WHERE request_id IS NOT NULL;

CREATE INDEX audit_logs_metadata_gin_idx
    ON audit_logs USING GIN (metadata);

COMMENT ON TABLE audit_logs IS 'Append-only security and product audit trail.';

COMMIT;
