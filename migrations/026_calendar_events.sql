BEGIN;

CREATE TABLE calendar_events (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    workspace_id UUID NOT NULL REFERENCES workspaces(id) ON DELETE CASCADE,
    integration_id UUID REFERENCES integrations(id) ON DELETE SET NULL,
    meeting_id UUID REFERENCES meetings(id) ON DELETE SET NULL,
    provider VARCHAR(50) NOT NULL,
    external_event_id VARCHAR(255) NOT NULL,
    title VARCHAR(500),
    description TEXT,
    starts_at TIMESTAMPTZ NOT NULL,
    ends_at TIMESTAMPTZ NOT NULL,
    timezone VARCHAR(64) NOT NULL DEFAULT 'UTC',
    attendees JSONB NOT NULL DEFAULT '[]'::jsonb,
    meeting_url TEXT,
    status VARCHAR(20) NOT NULL DEFAULT 'confirmed',
    raw_payload JSONB NOT NULL DEFAULT '{}'::jsonb,
    last_synced_at TIMESTAMPTZ,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),

    CONSTRAINT calendar_events_time_check
        CHECK (ends_at >= starts_at),
    CONSTRAINT calendar_events_status_check
        CHECK (status IN ('confirmed', 'tentative', 'cancelled')),
    CONSTRAINT calendar_events_attendees_array
        CHECK (jsonb_typeof(attendees) = 'array'),
    CONSTRAINT calendar_events_raw_payload_object
        CHECK (jsonb_typeof(raw_payload) = 'object')
);

CREATE UNIQUE INDEX calendar_events_external_uq
    ON calendar_events (workspace_id, provider, external_event_id);

CREATE INDEX calendar_events_workspace_start_idx
    ON calendar_events (workspace_id, starts_at);

CREATE INDEX calendar_events_meeting_idx
    ON calendar_events (meeting_id)
    WHERE meeting_id IS NOT NULL;

CREATE INDEX calendar_events_integration_idx
    ON calendar_events (integration_id, last_synced_at DESC)
    WHERE integration_id IS NOT NULL;

CREATE TRIGGER calendar_events_set_updated_at
BEFORE UPDATE ON calendar_events
FOR EACH ROW
EXECUTE FUNCTION set_updated_at();

COMMENT ON TABLE calendar_events IS 'Normalized calendar events synchronized from external integrations.';

COMMIT;
