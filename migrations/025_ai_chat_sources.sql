BEGIN;

CREATE TABLE ai_chat_sources (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    message_id UUID NOT NULL REFERENCES ai_chat_messages(id) ON DELETE CASCADE,
    workspace_id UUID NOT NULL,
    meeting_id UUID NOT NULL,
    chunk_id VARCHAR(128) NOT NULL,
    source_label VARCHAR(50),
    score DOUBLE PRECISION,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),

    CONSTRAINT ai_chat_sources_score_check
        CHECK (score IS NULL OR (score >= -1 AND score <= 1)),

    CONSTRAINT ai_chat_sources_vector_chunk_fk
        FOREIGN KEY (workspace_id, meeting_id, chunk_id)
        REFERENCES meeting_vector_chunks (workspace_id, meeting_id, chunk_id)
        ON DELETE CASCADE
);

CREATE UNIQUE INDEX ai_chat_sources_message_chunk_uq
    ON ai_chat_sources (message_id, workspace_id, meeting_id, chunk_id);

CREATE INDEX ai_chat_sources_meeting_idx
    ON ai_chat_sources (workspace_id, meeting_id, created_at DESC);

COMMENT ON TABLE ai_chat_sources IS 'Grounding sources cited by an assistant chat message.';

COMMIT;
