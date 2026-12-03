BEGIN;

-- ai_job_executions is the PostgreSQL job queue for asynchronous AI processing.
--   queued    -> waiting; claimable once run_after <= NOW()
--   running   -> owned by one attempt until lease_expires_at
--   completed -> done; result_uri is set
--   failed    -> permanent failure or max_attempts reached (dead letter)

CREATE TABLE ai_job_executions (
    job_id UUID PRIMARY KEY,
    job_type VARCHAR(100) NOT NULL,
    workspace_id UUID NOT NULL REFERENCES workspaces(id) ON DELETE CASCADE,
    meeting_id UUID REFERENCES meetings(id) ON DELETE CASCADE,
    status VARCHAR(20) NOT NULL,
    payload JSONB,
    run_after TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    attempt_count INTEGER NOT NULL DEFAULT 0,
    max_attempts INTEGER NOT NULL DEFAULT 5,
    result_uri TEXT,
    lease_expires_at TIMESTAMPTZ,
    last_error_code VARCHAR(255),
    last_error_message TEXT,
    started_at TIMESTAMPTZ,
    completed_at TIMESTAMPTZ,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),

    CONSTRAINT ai_job_executions_status_check
        CHECK (status IN ('queued', 'running', 'completed', 'failed')),
    CONSTRAINT ai_job_executions_attempt_count_check
        CHECK (attempt_count >= 0),
    CONSTRAINT ai_job_executions_max_attempts_check
        CHECK (max_attempts BETWEEN 1 AND 50),
    CONSTRAINT ai_job_executions_payload_check
        CHECK (status IN ('completed', 'failed') OR payload IS NOT NULL)
);

CREATE INDEX ai_job_executions_workspace_created_idx
    ON ai_job_executions (workspace_id, created_at DESC);

CREATE INDEX ai_job_executions_meeting_idx
    ON ai_job_executions (workspace_id, meeting_id, created_at DESC)
    WHERE meeting_id IS NOT NULL;

CREATE INDEX ai_job_executions_queued_idx
    ON ai_job_executions (run_after, created_at)
    WHERE status = 'queued';

CREATE INDEX ai_job_executions_running_idx
    ON ai_job_executions (lease_expires_at)
    WHERE status = 'running';

CREATE TRIGGER ai_job_executions_set_updated_at
BEFORE UPDATE ON ai_job_executions
FOR EACH ROW
EXECUTE FUNCTION set_updated_at();

-- Workers LISTEN on ai_jobs; the product API LISTENs on ai_job_results.
CREATE FUNCTION notify_ai_job_change()
RETURNS TRIGGER
LANGUAGE plpgsql
AS $$
BEGIN
    IF NEW.status = 'queued' THEN
        PERFORM pg_notify('ai_jobs', NEW.job_id::text);
    ELSIF NEW.status IN ('completed', 'failed')
          AND (TG_OP = 'INSERT' OR OLD.status IS DISTINCT FROM NEW.status) THEN
        PERFORM pg_notify(
            'ai_job_results',
            json_build_object(
                'jobId', NEW.job_id,
                'workspaceId', NEW.workspace_id,
                'meetingId', NEW.meeting_id,
                'status', NEW.status
            )::text
        );
    END IF;

    RETURN NEW;
END;
$$;

CREATE TRIGGER ai_job_executions_notify
AFTER INSERT OR UPDATE OF status, run_after ON ai_job_executions
FOR EACH ROW
EXECUTE FUNCTION notify_ai_job_change();

COMMENT ON TABLE ai_job_executions IS 'PostgreSQL job queue for asynchronous AI processing: payload, retries, leases and results.';

COMMIT;
