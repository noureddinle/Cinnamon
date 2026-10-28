BEGIN;

CREATE TABLE meeting_vector_chunks (
    workspace_id UUID NOT NULL REFERENCES workspaces(id) ON DELETE CASCADE,
    meeting_id UUID NOT NULL REFERENCES meetings(id) ON DELETE CASCADE,
    transcript_version_id UUID REFERENCES transcript_versions(id) ON DELETE CASCADE,
    chunk_id VARCHAR(128) NOT NULL,
    sequence INTEGER NOT NULL,
    text TEXT NOT NULL,
    start_seconds DOUBLE PRECISION NOT NULL,
    end_seconds DOUBLE PRECISION NOT NULL,
    token_count INTEGER NOT NULL,
    speakers TEXT[] NOT NULL DEFAULT '{}',
    segment_ids INTEGER[] NOT NULL DEFAULT '{}',
    overlap_segment_ids INTEGER[] NOT NULL DEFAULT '{}',
    embedding_model VARCHAR(255) NOT NULL,
    embedding VECTOR(1024) NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),

    PRIMARY KEY (workspace_id, meeting_id, chunk_id),

    CONSTRAINT meeting_vector_chunks_sequence_check
        CHECK (sequence >= 0),
    CONSTRAINT meeting_vector_chunks_time_check
        CHECK (start_seconds >= 0 AND end_seconds > start_seconds),
    CONSTRAINT meeting_vector_chunks_token_count_check
        CHECK (token_count > 0),
    CONSTRAINT meeting_vector_chunks_text_not_blank
        CHECK (btrim(text) <> '')
);

CREATE UNIQUE INDEX meeting_vector_chunks_sequence_uq
    ON meeting_vector_chunks (workspace_id, meeting_id, embedding_model, sequence);

CREATE INDEX meeting_vector_chunks_meeting_idx
    ON meeting_vector_chunks (workspace_id, meeting_id, sequence);

CREATE INDEX meeting_vector_chunks_model_idx
    ON meeting_vector_chunks (workspace_id, embedding_model);

CREATE INDEX meeting_vector_chunks_transcript_version_idx
    ON meeting_vector_chunks (transcript_version_id)
    WHERE transcript_version_id IS NOT NULL;

CREATE INDEX meeting_vector_chunks_segment_ids_gin_idx
    ON meeting_vector_chunks USING GIN (segment_ids);

CREATE INDEX meeting_vector_chunks_embedding_hnsw_idx
    ON meeting_vector_chunks
    USING hnsw (embedding vector_cosine_ops);

CREATE TRIGGER meeting_vector_chunks_set_updated_at
BEFORE UPDATE ON meeting_vector_chunks
FOR EACH ROW
EXECUTE FUNCTION set_updated_at();

COMMENT ON TABLE meeting_vector_chunks IS 'Retrieval chunks and 1024-dimensional dense vectors used by meeting RAG.';

COMMIT;
