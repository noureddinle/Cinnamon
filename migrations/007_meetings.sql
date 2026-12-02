BEGIN;

CREATE TABLE meetings (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    workspace_id UUID NOT NULL REFERENCES workspaces(id) ON DELETE CASCADE,
    created_by_user_id UUID REFERENCES users(id) ON DELETE SET NULL,
    integration_id UUID REFERENCES integrations(id) ON DELETE SET NULL,
    external_id VARCHAR(255),
    source VARCHAR(50) NOT NULL DEFAULT 'manual',
    title VARCHAR(500),
    description TEXT,
    status VARCHAR(30) NOT NULL DEFAULT 'scheduled',
    processing_status VARCHAR(30) NOT NULL DEFAULT 'pending',
    language VARCHAR(16),
    timezone VARCHAR(64) NOT NULL DEFAULT 'UTC',
    started_at TIMESTAMPTZ,
    ended_at TIMESTAMPTZ,
    raw_audio_uri TEXT,
    recording_uri TEXT,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    deleted_at TIMESTAMPTZ,

    CONSTRAINT meetings_status_check
        CHECK (status IN ('scheduled', 'live', 'completed', 'cancelled')),
    CONSTRAINT meetings_processing_status_check
        CHECK (processing_status IN ('pending', 'queued', 'processing', 'completed', 'failed')),
    CONSTRAINT meetings_time_check
        CHECK (ended_at IS NULL OR started_at IS NULL OR ended_at >= started_at)
);

CREATE UNIQUE INDEX meetings_external_uq
    ON meetings (workspace_id, source, external_id)
    WHERE external_id IS NOT NULL AND deleted_at IS NULL;

CREATE INDEX meetings_workspace_started_idx
    ON meetings (workspace_id, started_at DESC)
    WHERE deleted_at IS NULL;

CREATE INDEX meetings_workspace_status_idx
    ON meetings (workspace_id, status, processing_status)
    WHERE deleted_at IS NULL;

CREATE INDEX meetings_creator_idx
    ON meetings (created_by_user_id, created_at DESC)
    WHERE deleted_at IS NULL;

CREATE INDEX meetings_integration_idx
    ON meetings (integration_id)
    WHERE integration_id IS NOT NULL AND deleted_at IS NULL;

CREATE TRIGGER meetings_set_updated_at
BEFORE UPDATE ON meetings
FOR EACH ROW
EXECUTE FUNCTION set_updated_at();

COMMENT ON TABLE meetings IS 'Meeting metadata and durable audio/recording references.';

COMMIT;
