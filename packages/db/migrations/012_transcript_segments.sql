BEGIN;

CREATE TABLE transcript_segments (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    transcript_version_id UUID NOT NULL REFERENCES transcript_versions(id) ON DELETE CASCADE,
    segment_id INTEGER NOT NULL,
    speaker_id UUID REFERENCES speakers(id) ON DELETE SET NULL,
    start_seconds DOUBLE PRECISION NOT NULL,
    end_seconds DOUBLE PRECISION NOT NULL,
    text TEXT NOT NULL,
    confidence DOUBLE PRECISION,
    words JSONB NOT NULL DEFAULT '[]'::jsonb,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),

    CONSTRAINT transcript_segments_segment_id_check
        CHECK (segment_id >= 0),
    CONSTRAINT transcript_segments_time_check
        CHECK (start_seconds >= 0 AND end_seconds > start_seconds),
    CONSTRAINT transcript_segments_text_not_blank
        CHECK (btrim(text) <> ''),
    CONSTRAINT transcript_segments_confidence_check
        CHECK (confidence IS NULL OR (confidence >= 0 AND confidence <= 1)),
    CONSTRAINT transcript_segments_words_array
        CHECK (jsonb_typeof(words) = 'array')
);

CREATE UNIQUE INDEX transcript_segments_version_segment_uq
    ON transcript_segments (transcript_version_id, segment_id);

CREATE INDEX transcript_segments_version_time_idx
    ON transcript_segments (transcript_version_id, start_seconds, end_seconds);

CREATE INDEX transcript_segments_speaker_idx
    ON transcript_segments (speaker_id, start_seconds)
    WHERE speaker_id IS NOT NULL;

CREATE INDEX transcript_segments_words_gin_idx
    ON transcript_segments USING GIN (words);

COMMENT ON TABLE transcript_segments IS 'Timestamped STT transcript segments for a specific transcript version.';

COMMIT;
