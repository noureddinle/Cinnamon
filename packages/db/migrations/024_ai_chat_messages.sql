BEGIN;

CREATE TABLE ai_chat_messages (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    thread_id UUID NOT NULL REFERENCES ai_chat_threads(id) ON DELETE CASCADE,
    ai_run_id UUID REFERENCES ai_runs(id) ON DELETE SET NULL,
    role VARCHAR(20) NOT NULL,
    content TEXT NOT NULL,
    model_name VARCHAR(255),
    input_tokens INTEGER NOT NULL DEFAULT 0,
    output_tokens INTEGER NOT NULL DEFAULT 0,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),

    CONSTRAINT ai_chat_messages_role_check
        CHECK (role IN ('system', 'user', 'assistant', 'tool')),
    CONSTRAINT ai_chat_messages_token_counts_check
        CHECK (input_tokens >= 0 AND output_tokens >= 0)
);

CREATE INDEX ai_chat_messages_thread_created_idx
    ON ai_chat_messages (thread_id, created_at, id);

CREATE INDEX ai_chat_messages_ai_run_idx
    ON ai_chat_messages (ai_run_id)
    WHERE ai_run_id IS NOT NULL;

COMMENT ON TABLE ai_chat_messages IS 'Persisted chat messages. Hidden reasoning traces are never stored.';

COMMIT;
