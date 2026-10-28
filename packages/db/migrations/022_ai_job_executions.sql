BEGIN;

CREATE TABLE ai_job_executions (
    job_id UUID PRIMARY KEY,
    job_type VARCHAR(100) NOT NULL,
    workspace_id UUID NOT NULL REFERENCES workspaces(id) ON DELETE CASCADE,
    meeting_id UUID REFERENCES meetings(id) ON DELETE CASCADE,
    status VARCHAR(20) NOT NULL,
    attempt_count INTEGER NOT NULL DEFAULT 0,
    pubsub_message_id TEXT,
    result_uri TEXT,
    lease_expires_at TIMESTAMPTZ,
    last_error_code VARCHAR(255),
    last_error_message TEXT,
    started_at TIMESTAMPTZ,
    completed_at TIMESTAMPTZ,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),

    CONSTRAINT ai_job_executions_status_check
        CHECK (status IN ('running', 'retryable', 'completed', 'failed')),
    CONSTRAINT ai_job_executions_attempt_count_check
        CHECK (attempt_count >= 0)
);

CREATE INDEX ai_job_executions_workspace_created_idx
    ON ai_job_executions (workspace_id, created_at DESC);

CREATE INDEX ai_job_executions_meeting_idx
    ON ai_job_executions (workspace_id, meeting_id, created_at DESC)
    WHERE meeting_id IS NOT NULL;

CREATE INDEX ai_job_executions_status_lease_idx
    ON ai_job_executions (status, lease_expires_at)
    WHERE status IN ('running', 'retryable');

CREATE INDEX ai_job_executions_pubsub_message_idx
    ON ai_job_executions (pubsub_message_id)
    WHERE pubsub_message_id IS NOT NULL;

CREATE TRIGGER ai_job_executions_set_updated_at
BEFORE UPDATE ON ai_job_executions
FOR EACH ROW
EXECUTE FUNCTION set_updated_at();

COMMENT ON TABLE ai_job_executions IS 'Idempotency and lease state for asynchronous AI processing jobs. GCP Pub/Sub resources are provisioned separately through Terraform.';

COMMIT;
