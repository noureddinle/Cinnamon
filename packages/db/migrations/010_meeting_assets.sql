BEGIN;

CREATE TABLE meeting_assets (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    meeting_id UUID NOT NULL REFERENCES meetings(id) ON DELETE CASCADE,
    uploaded_by_user_id UUID REFERENCES users(id) ON DELETE SET NULL,
    asset_type VARCHAR(30) NOT NULL,
    storage_uri TEXT NOT NULL,
    content_type VARCHAR(255),
    size_bytes BIGINT,
    checksum_sha256 CHAR(64),
    metadata JSONB NOT NULL DEFAULT '{}'::jsonb,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),

    CONSTRAINT meeting_assets_type_check
        CHECK (asset_type IN ('audio', 'video', 'attachment', 'export', 'other')),
    CONSTRAINT meeting_assets_size_check
        CHECK (size_bytes IS NULL OR size_bytes >= 0),
    CONSTRAINT meeting_assets_metadata_object
        CHECK (jsonb_typeof(metadata) = 'object')
);

CREATE INDEX meeting_assets_meeting_type_idx
    ON meeting_assets (meeting_id, asset_type, created_at DESC);

CREATE UNIQUE INDEX meeting_assets_checksum_uq
    ON meeting_assets (meeting_id, checksum_sha256)
    WHERE checksum_sha256 IS NOT NULL;

COMMENT ON TABLE meeting_assets IS 'Durable meeting-related files stored outside PostgreSQL.';

COMMIT;
