BEGIN;

CREATE TABLE ai_runs (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    workspace_id UUID NOT NULL REFERENCES workspaces(id) ON DELETE CASCADE,
    meeting_id UUID REFERENCES meetings(id) ON DELETE CASCADE,
    requested_by_user_id UUID REFERENCES users(id) ON DELETE SET NULL,
    task_type VARCHAR(100) NOT NULL,
    model_name VARCHAR(255) NOT NULL,
    status VARCHAR(20) NOT NULL DEFAULT 'running',
    input_tokens INTEGER NOT NULL DEFAULT 0,
    output_tokens INTEGER NOT NULL DEFAULT 0,
    cached_input_tokens INTEGER NOT NULL DEFAULT 0,
    latency_ms INTEGER,
    request_id VARCHAR(255),
    error_code VARCHAR(255),
    error_message TEXT,
    metadata JSONB NOT NULL DEFAULT '{}'::jsonb,
    started_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    completed_at TIMESTAMPTZ,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),

    CONSTRAINT ai_runs_status_check
        CHECK (status IN ('running', 'completed', 'failed', 'cancelled')),
    CONSTRAINT ai_runs_token_counts_check
        CHECK (input_tokens >= 0 AND output_tokens >= 0 AND cached_input_tokens >= 0),
    CONSTRAINT ai_runs_latency_check
        CHECK (latency_ms IS NULL OR latency_ms >= 0),
    CONSTRAINT ai_runs_metadata_object
        CHECK (jsonb_typeof(metadata) = 'object')
);

CREATE INDEX ai_runs_workspace_created_idx
    ON ai_runs (workspace_id, created_at DESC);

CREATE INDEX ai_runs_meeting_task_idx
    ON ai_runs (meeting_id, task_type, created_at DESC)
    WHERE meeting_id IS NOT NULL;

CREATE INDEX ai_runs_status_idx
    ON ai_runs (status, started_at)
    WHERE status = 'running';

CREATE INDEX ai_runs_request_id_idx
    ON ai_runs (request_id)
    WHERE request_id IS NOT NULL;

COMMENT ON TABLE ai_runs IS 'Auditable metadata for individual model inference operations. Hidden chain-of-thought is never persisted.';

COMMIT;
