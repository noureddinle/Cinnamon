BEGIN;

CREATE TABLE api_keys (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    workspace_id UUID NOT NULL REFERENCES workspaces(id) ON DELETE CASCADE,
    created_by_user_id UUID REFERENCES users(id) ON DELETE SET NULL,
    name VARCHAR(255) NOT NULL,
    key_prefix VARCHAR(32) NOT NULL,
    key_hash CHAR(64) NOT NULL,
    scopes TEXT[] NOT NULL DEFAULT '{}',
    last_used_at TIMESTAMPTZ,
    expires_at TIMESTAMPTZ,
    revoked_at TIMESTAMPTZ,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),

    CONSTRAINT api_keys_name_not_blank
        CHECK (btrim(name) <> '')
);

CREATE UNIQUE INDEX api_keys_hash_uq
    ON api_keys (key_hash);

CREATE UNIQUE INDEX api_keys_workspace_prefix_uq
    ON api_keys (workspace_id, key_prefix);

CREATE INDEX api_keys_workspace_active_idx
    ON api_keys (workspace_id, created_at DESC)
    WHERE revoked_at IS NULL;

CREATE INDEX api_keys_expiry_idx
    ON api_keys (expires_at)
    WHERE revoked_at IS NULL AND expires_at IS NOT NULL;

CREATE INDEX api_keys_scopes_gin_idx
    ON api_keys USING GIN (scopes);

COMMENT ON TABLE api_keys IS 'Hashed workspace API keys. The plaintext key must only be shown once at creation time.';

COMMIT;
