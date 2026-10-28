BEGIN;

CREATE TABLE workspace_members (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    workspace_id UUID NOT NULL REFERENCES workspaces(id) ON DELETE CASCADE,
    user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    role VARCHAR(20) NOT NULL DEFAULT 'member',
    status VARCHAR(20) NOT NULL DEFAULT 'active',
    joined_at TIMESTAMPTZ,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    deleted_at TIMESTAMPTZ,

    CONSTRAINT workspace_members_role_check
        CHECK (role IN ('owner', 'admin', 'member', 'viewer')),
    CONSTRAINT workspace_members_status_check
        CHECK (status IN ('active', 'invited', 'suspended'))
);

CREATE UNIQUE INDEX workspace_members_workspace_user_uq
    ON workspace_members (workspace_id, user_id)
    WHERE deleted_at IS NULL;

CREATE INDEX workspace_members_user_idx
    ON workspace_members (user_id, workspace_id)
    WHERE deleted_at IS NULL;

CREATE INDEX workspace_members_workspace_role_idx
    ON workspace_members (workspace_id, role, status)
    WHERE deleted_at IS NULL;

CREATE TRIGGER workspace_members_set_updated_at
BEFORE UPDATE ON workspace_members
FOR EACH ROW
EXECUTE FUNCTION set_updated_at();

COMMENT ON TABLE workspace_members IS 'Workspace membership and tenant-scoped role assignment.';

COMMIT;
