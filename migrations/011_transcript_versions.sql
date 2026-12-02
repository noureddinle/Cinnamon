BEGIN;

CREATE TABLE transcript_versions (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    meeting_id UUID NOT NULL REFERENCES meetings(id) ON DELETE CASCADE,
    version INTEGER NOT NULL,
    source VARCHAR(30) NOT NULL DEFAULT 'stt',
    model_name VARCHAR(255),
    language VARCHAR(16),
    duration_seconds DOUBLE PRECISION,
    status VARCHAR(20) NOT NULL DEFAULT 'completed',
    is_current BOOLEAN NOT NULL DEFAULT FALSE,
    created_by_user_id UUID REFERENCES users(id) ON DELETE SET NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),

    CONSTRAINT transcript_versions_version_check
        CHECK (version > 0),
    CONSTRAINT transcript_versions_duration_check
        CHECK (duration_seconds IS NULL OR duration_seconds >= 0),
    CONSTRAINT transcript_versions_status_check
        CHECK (status IN ('processing', 'completed', 'failed'))
);

CREATE UNIQUE INDEX transcript_versions_meeting_version_uq
    ON transcript_versions (meeting_id, version);

CREATE UNIQUE INDEX transcript_versions_current_uq
    ON transcript_versions (meeting_id)
    WHERE is_current = TRUE;

CREATE INDEX transcript_versions_meeting_created_idx
    ON transcript_versions (meeting_id, created_at DESC);

COMMENT ON TABLE transcript_versions IS 'Versioned transcripts. Exactly one version may be marked current per meeting.';

COMMIT;
