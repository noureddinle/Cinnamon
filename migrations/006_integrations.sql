BEGIN;

CREATE TABLE integrations (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    workspace_id UUID NOT NULL REFERENCES workspaces(id) ON DELETE CASCADE,
    created_by_user_id UUID REFERENCES users(id) ON DELETE SET NULL,
    provider VARCHAR(50) NOT NULL,
    external_account_id VARCHAR(255),
    display_name VARCHAR(255),
    credentials_ciphertext BYTEA,
    configuration JSONB NOT NULL DEFAULT '{}'::jsonb,
    status VARCHAR(20) NOT NULL DEFAULT 'active',
    token_expires_at TIMESTAMPTZ,
    last_synced_at TIMESTAMPTZ,
    sync_cursor TEXT,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    deleted_at TIMESTAMPTZ,

    CONSTRAINT integrations_provider_not_blank
        CHECK (btrim(provider) <> ''),
    CONSTRAINT integrations_status_check
        CHECK (status IN ('active', 'reauth_required', 'disabled', 'error')),
    CONSTRAINT integrations_configuration_object
        CHECK (jsonb_typeof(configuration) = 'object')
);

CREATE UNIQUE INDEX integrations_workspace_provider_account_uq
    ON integrations (workspace_id, provider, external_account_id)
    WHERE deleted_at IS NULL AND external_account_id IS NOT NULL;

CREATE INDEX integrations_workspace_provider_idx
    ON integrations (workspace_id, provider, status)
    WHERE deleted_at IS NULL;

CREATE INDEX integrations_token_expiry_idx
    ON integrations (token_expires_at)
    WHERE deleted_at IS NULL AND status = 'active';

CREATE TRIGGER integrations_set_updated_at
BEFORE UPDATE ON integrations
FOR EACH ROW
EXECUTE FUNCTION set_updated_at();

COMMENT ON TABLE integrations IS 'External account connections such as calendars or conferencing providers. Sensitive credentials must be encrypted before persistence.';

COMMIT;
