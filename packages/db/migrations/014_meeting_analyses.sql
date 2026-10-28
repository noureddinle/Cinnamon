BEGIN;

CREATE TABLE meeting_analyses (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    meeting_id UUID NOT NULL REFERENCES meetings(id) ON DELETE CASCADE,
    transcript_version_id UUID NOT NULL REFERENCES transcript_versions(id) ON DELETE RESTRICT,
    ai_run_id UUID REFERENCES ai_runs(id) ON DELETE SET NULL,
    version INTEGER NOT NULL,
    generated_title VARCHAR(500),
    summary_overview TEXT NOT NULL,
    summary_key_points TEXT[] NOT NULL DEFAULT '{}',
    source_segment_ids INTEGER[] NOT NULL DEFAULT '{}',
    is_current BOOLEAN NOT NULL DEFAULT FALSE,
    generated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),

    CONSTRAINT meeting_analyses_version_check
        CHECK (version > 0),
    CONSTRAINT meeting_analyses_summary_not_blank
        CHECK (btrim(summary_overview) <> '')
);

CREATE UNIQUE INDEX meeting_analyses_meeting_version_uq
    ON meeting_analyses (meeting_id, version);

CREATE UNIQUE INDEX meeting_analyses_current_uq
    ON meeting_analyses (meeting_id)
    WHERE is_current = TRUE;

CREATE INDEX meeting_analyses_transcript_version_idx
    ON meeting_analyses (transcript_version_id);

CREATE INDEX meeting_analyses_ai_run_idx
    ON meeting_analyses (ai_run_id)
    WHERE ai_run_id IS NOT NULL;

CREATE INDEX meeting_analyses_source_segments_gin_idx
    ON meeting_analyses USING GIN (source_segment_ids);

COMMENT ON TABLE meeting_analyses IS 'Versioned AI-generated meeting title and summary, grounded to one transcript version.';

COMMIT;
