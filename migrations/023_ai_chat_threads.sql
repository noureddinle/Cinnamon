BEGIN;

CREATE TABLE ai_chat_threads (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    workspace_id UUID NOT NULL REFERENCES workspaces(id) ON DELETE CASCADE,
    meeting_id UUID REFERENCES meetings(id) ON DELETE CASCADE,
    created_by_user_id UUID REFERENCES users(id) ON DELETE SET NULL,
    scope VARCHAR(20) NOT NULL DEFAULT 'meeting',
    title VARCHAR(500),
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    deleted_at TIMESTAMPTZ,

    CONSTRAINT ai_chat_threads_scope_check
        CHECK (scope IN ('meeting', 'workspace')),
    CONSTRAINT ai_chat_threads_scope_meeting_check
        CHECK (
            (scope = 'meeting' AND meeting_id IS NOT NULL)
            OR scope = 'workspace'
        )
);

CREATE INDEX ai_chat_threads_workspace_updated_idx
    ON ai_chat_threads (workspace_id, updated_at DESC)
    WHERE deleted_at IS NULL;

CREATE INDEX ai_chat_threads_meeting_idx
    ON ai_chat_threads (meeting_id, updated_at DESC)
    WHERE meeting_id IS NOT NULL AND deleted_at IS NULL;

CREATE INDEX ai_chat_threads_creator_idx
    ON ai_chat_threads (created_by_user_id, updated_at DESC)
    WHERE created_by_user_id IS NOT NULL AND deleted_at IS NULL;

CREATE TRIGGER ai_chat_threads_set_updated_at
BEFORE UPDATE ON ai_chat_threads
FOR EACH ROW
EXECUTE FUNCTION set_updated_at();

COMMENT ON TABLE ai_chat_threads IS 'User-visible AI chat threads scoped to a meeting or workspace.';

COMMIT;
