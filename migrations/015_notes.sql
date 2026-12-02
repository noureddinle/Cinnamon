BEGIN;

CREATE TABLE notes (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    meeting_id UUID NOT NULL REFERENCES meetings(id) ON DELETE CASCADE,
    author_user_id UUID REFERENCES users(id) ON DELETE SET NULL,
    title VARCHAR(500),
    status VARCHAR(20) NOT NULL DEFAULT 'active',
    current_version INTEGER NOT NULL DEFAULT 0,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    deleted_at TIMESTAMPTZ,

    CONSTRAINT notes_status_check
        CHECK (status IN ('active', 'archived')),
    CONSTRAINT notes_current_version_check
        CHECK (current_version >= 0)
);

CREATE INDEX notes_meeting_updated_idx
    ON notes (meeting_id, updated_at DESC)
    WHERE deleted_at IS NULL;

CREATE INDEX notes_author_idx
    ON notes (author_user_id, updated_at DESC)
    WHERE author_user_id IS NOT NULL AND deleted_at IS NULL;

CREATE TRIGGER notes_set_updated_at
BEFORE UPDATE ON notes
FOR EACH ROW
EXECUTE FUNCTION set_updated_at();

COMMENT ON TABLE notes IS 'Editable meeting notes; content is stored in immutable note_versions.';

COMMIT;
