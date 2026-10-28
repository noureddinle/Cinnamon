BEGIN;

CREATE TABLE speakers (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    meeting_id UUID NOT NULL REFERENCES meetings(id) ON DELETE CASCADE,
    user_id UUID REFERENCES users(id) ON DELETE SET NULL,
    label VARCHAR(100) NOT NULL,
    display_name VARCHAR(255),
    confidence DOUBLE PRECISION,
    identification_source VARCHAR(30) NOT NULL DEFAULT 'anonymous',
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),

    CONSTRAINT speakers_label_not_blank
        CHECK (btrim(label) <> ''),
    CONSTRAINT speakers_confidence_check
        CHECK (confidence IS NULL OR (confidence >= 0 AND confidence <= 1)),
    CONSTRAINT speakers_identification_source_check
        CHECK (identification_source IN ('anonymous', 'participant_map', 'user_map', 'voice_match'))
);

CREATE UNIQUE INDEX speakers_meeting_label_uq
    ON speakers (meeting_id, label);

CREATE INDEX speakers_meeting_user_idx
    ON speakers (meeting_id, user_id)
    WHERE user_id IS NOT NULL;

CREATE TRIGGER speakers_set_updated_at
BEFORE UPDATE ON speakers
FOR EACH ROW
EXECUTE FUNCTION set_updated_at();

COMMENT ON TABLE speakers IS 'Meeting-local speaker identities. Diarization labels are anonymous unless explicitly mapped.';

COMMIT;
