BEGIN;

CREATE TABLE note_versions (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    note_id UUID NOT NULL REFERENCES notes(id) ON DELETE CASCADE,
    version INTEGER NOT NULL,
    content_markdown TEXT NOT NULL,
    generated_by VARCHAR(20) NOT NULL DEFAULT 'user',
    created_by_user_id UUID REFERENCES users(id) ON DELETE SET NULL,
    ai_run_id UUID REFERENCES ai_runs(id) ON DELETE SET NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),

    CONSTRAINT note_versions_version_check
        CHECK (version > 0),
    CONSTRAINT note_versions_generated_by_check
        CHECK (generated_by IN ('user', 'ai', 'mixed'))
);

CREATE UNIQUE INDEX note_versions_note_version_uq
    ON note_versions (note_id, version);

CREATE INDEX note_versions_note_created_idx
    ON note_versions (note_id, created_at DESC);

CREATE INDEX note_versions_ai_run_idx
    ON note_versions (ai_run_id)
    WHERE ai_run_id IS NOT NULL;

COMMENT ON TABLE note_versions IS 'Immutable version history for meeting notes.';

COMMIT;
