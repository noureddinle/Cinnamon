BEGIN;

CREATE TABLE topics (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    workspace_id UUID NOT NULL REFERENCES workspaces(id) ON DELETE CASCADE,
    name VARCHAR(255) NOT NULL,
    normalized_name TEXT GENERATED ALWAYS AS (lower(btrim(name))) STORED,
    description TEXT,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    deleted_at TIMESTAMPTZ,

    CONSTRAINT topics_name_not_blank
        CHECK (btrim(name) <> '')
);

CREATE UNIQUE INDEX topics_workspace_name_uq
    ON topics (workspace_id, normalized_name)
    WHERE deleted_at IS NULL;

CREATE INDEX topics_workspace_created_idx
    ON topics (workspace_id, created_at DESC)
    WHERE deleted_at IS NULL;

CREATE TRIGGER topics_set_updated_at
BEFORE UPDATE ON topics
FOR EACH ROW
EXECUTE FUNCTION set_updated_at();

COMMENT ON TABLE topics IS 'Workspace-level canonical topic vocabulary.';

COMMIT;
