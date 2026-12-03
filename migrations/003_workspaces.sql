BEGIN;

CREATE TABLE workspaces (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    owner_user_id UUID NOT NULL REFERENCES users(id) ON DELETE RESTRICT,
    name VARCHAR(255) NOT NULL,
    slug VARCHAR(100) NOT NULL,
    plan_code VARCHAR(50) NOT NULL DEFAULT 'free',
    status VARCHAR(20) NOT NULL DEFAULT 'active',
    default_timezone VARCHAR(64) NOT NULL DEFAULT 'UTC',
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    deleted_at TIMESTAMPTZ,

    CONSTRAINT workspaces_name_not_blank
        CHECK (btrim(name) <> ''),
    CONSTRAINT workspaces_slug_format
        CHECK (slug ~ '^[a-z0-9]+(?:-[a-z0-9]+)*$'),
    CONSTRAINT workspaces_status_check
        CHECK (status IN ('active', 'suspended', 'closed'))
);

CREATE UNIQUE INDEX workspaces_slug_uq
    ON workspaces (slug)
    WHERE deleted_at IS NULL;

CREATE INDEX workspaces_owner_idx
    ON workspaces (owner_user_id)
    WHERE deleted_at IS NULL;

CREATE INDEX workspaces_status_idx
    ON workspaces (status)
    WHERE deleted_at IS NULL;

CREATE TRIGGER workspaces_set_updated_at
BEFORE UPDATE ON workspaces
FOR EACH ROW
EXECUTE FUNCTION set_updated_at();

COMMENT ON TABLE workspaces IS 'Top-level tenant boundary.';

COMMIT;
