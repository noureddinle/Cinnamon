BEGIN;

CREATE TABLE meeting_participants (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    meeting_id UUID NOT NULL REFERENCES meetings(id) ON DELETE CASCADE,
    user_id UUID REFERENCES users(id) ON DELETE SET NULL,
    speaker_id UUID REFERENCES speakers(id) ON DELETE SET NULL,
    email CITEXT,
    display_name VARCHAR(255),
    external_participant_id VARCHAR(255),
    attendance_status VARCHAR(20) NOT NULL DEFAULT 'unknown',
    joined_at TIMESTAMPTZ,
    left_at TIMESTAMPTZ,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),

    CONSTRAINT meeting_participants_identity_check
        CHECK (
            user_id IS NOT NULL
            OR email IS NOT NULL
            OR display_name IS NOT NULL
            OR external_participant_id IS NOT NULL
        ),
    CONSTRAINT meeting_participants_attendance_check
        CHECK (attendance_status IN ('unknown', 'invited', 'attended', 'declined', 'tentative')),
    CONSTRAINT meeting_participants_time_check
        CHECK (left_at IS NULL OR joined_at IS NULL OR left_at >= joined_at)
);

CREATE UNIQUE INDEX meeting_participants_external_uq
    ON meeting_participants (meeting_id, external_participant_id)
    WHERE external_participant_id IS NOT NULL;

CREATE INDEX meeting_participants_meeting_idx
    ON meeting_participants (meeting_id);

CREATE INDEX meeting_participants_user_idx
    ON meeting_participants (user_id, meeting_id)
    WHERE user_id IS NOT NULL;

CREATE INDEX meeting_participants_speaker_idx
    ON meeting_participants (speaker_id)
    WHERE speaker_id IS NOT NULL;

CREATE TRIGGER meeting_participants_set_updated_at
BEFORE UPDATE ON meeting_participants
FOR EACH ROW
EXECUTE FUNCTION set_updated_at();

COMMENT ON TABLE meeting_participants IS 'Human participants associated with a meeting and optional speaker label.';

COMMIT;
