BEGIN;

CREATE TABLE workspace_invitations (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    workspace_id UUID NOT NULL REFERENCES workspaces(id) ON DELETE CASCADE,
    email CITEXT NOT NULL,
    role VARCHAR(20) NOT NULL DEFAULT 'member',
    token_hash CHAR(64) NOT NULL,
    invited_by_user_id UUID REFERENCES users(id) ON DELETE SET NULL,
    expires_at TIMESTAMPTZ NOT NULL,
    accepted_at TIMESTAMPTZ,
    revoked_at TIMESTAMPTZ,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),

    CONSTRAINT workspace_invitations_role_check
        CHECK (role IN ('admin', 'member', 'viewer')),
    CONSTRAINT workspace_invitations_expiry_check
        CHECK (expires_at > created_at)
);

CREATE UNIQUE INDEX workspace_invitations_token_hash_uq
    ON workspace_invitations (token_hash);

CREATE UNIQUE INDEX workspace_invitations_active_email_uq
    ON workspace_invitations (workspace_id, email)
    WHERE accepted_at IS NULL AND revoked_at IS NULL;

CREATE INDEX workspace_invitations_expires_at_idx
    ON workspace_invitations (expires_at)
    WHERE accepted_at IS NULL AND revoked_at IS NULL;

COMMENT ON TABLE workspace_invitations IS 'Pending workspace invitations. Invitation tokens are stored as hashes only.';

COMMIT;
