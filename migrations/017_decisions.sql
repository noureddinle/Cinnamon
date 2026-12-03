BEGIN;

CREATE TABLE decisions (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    meeting_analysis_id UUID NOT NULL REFERENCES meeting_analyses(id) ON DELETE CASCADE,
    decision TEXT NOT NULL,
    rationale TEXT,
    owner_user_id UUID REFERENCES users(id) ON DELETE SET NULL,
    owner_name VARCHAR(255),
    source_segment_ids INTEGER[] NOT NULL DEFAULT '{}',
    status VARCHAR(20) NOT NULL DEFAULT 'active',
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),

    CONSTRAINT decisions_text_not_blank
        CHECK (btrim(decision) <> ''),
    CONSTRAINT decisions_status_check
        CHECK (status IN ('active', 'superseded', 'retracted'))
);

CREATE INDEX decisions_analysis_idx
    ON decisions (meeting_analysis_id, created_at);

CREATE INDEX decisions_owner_idx
    ON decisions (owner_user_id)
    WHERE owner_user_id IS NOT NULL;

CREATE INDEX decisions_source_segments_gin_idx
    ON decisions USING GIN (source_segment_ids);

COMMENT ON TABLE decisions IS 'Structured decisions extracted from a meeting analysis.';

COMMIT;
