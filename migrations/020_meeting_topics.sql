BEGIN;

CREATE TABLE meeting_topics (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    meeting_analysis_id UUID NOT NULL REFERENCES meeting_analyses(id) ON DELETE CASCADE,
    topic_id UUID NOT NULL REFERENCES topics(id) ON DELETE RESTRICT,
    summary TEXT,
    source_segment_ids INTEGER[] NOT NULL DEFAULT '{}',
    first_seen_seconds DOUBLE PRECISION,
    last_seen_seconds DOUBLE PRECISION,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),

    CONSTRAINT meeting_topics_time_check
        CHECK (
            first_seen_seconds IS NULL
            OR last_seen_seconds IS NULL
            OR (
                first_seen_seconds >= 0
                AND last_seen_seconds >= first_seen_seconds
            )
        )
);

CREATE UNIQUE INDEX meeting_topics_analysis_topic_uq
    ON meeting_topics (meeting_analysis_id, topic_id);

CREATE INDEX meeting_topics_topic_idx
    ON meeting_topics (topic_id, meeting_analysis_id);

CREATE INDEX meeting_topics_source_segments_gin_idx
    ON meeting_topics USING GIN (source_segment_ids);

COMMENT ON TABLE meeting_topics IS 'Topics associated with one versioned meeting analysis.';

COMMIT;
