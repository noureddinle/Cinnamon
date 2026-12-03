BEGIN;

-- ai_job_executions becomes the job queue itself (replaces Pub/Sub).
--   queued    -> waiting; claimable once run_after <= NOW()
--   running   -> owned by one attempt until lease_expires_at
--   completed -> done; result_uri is set
--   failed    -> permanent failure or max_attempts reached (dead letter)

-- Jobs in flight under Pub/Sub have no payload and cannot be resumed.
UPDATE ai_job_executions
SET status = 'failed',
    last_error_code = 'queue_migrated',
    lease_expires_at = NULL,
    completed_at = NOW()
WHERE status IN ('running', 'retryable');

DROP INDEX ai_job_executions_pubsub_message_idx;

DROP INDEX ai_job_executions_status_lease_idx;

ALTER TABLE ai_job_executions
    DROP COLUMN pubsub_message_id,
    ADD COLUMN payload JSONB,
    ADD COLUMN run_after TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    ADD COLUMN max_attempts INTEGER NOT NULL DEFAULT 5,
    DROP CONSTRAINT ai_job_executions_status_check,
    ADD CONSTRAINT ai_job_executions_status_check
        CHECK (status IN ('queued', 'running', 'completed', 'failed')),
    ADD CONSTRAINT ai_job_executions_max_attempts_check
        CHECK (max_attempts BETWEEN 1 AND 50),
    ADD CONSTRAINT ai_job_executions_payload_check
        CHECK (status IN ('completed', 'failed') OR payload IS NOT NULL);

CREATE INDEX ai_job_executions_queued_idx
    ON ai_job_executions (run_after, created_at)
    WHERE status = 'queued';

CREATE INDEX ai_job_executions_running_idx
    ON ai_job_executions (lease_expires_at)
    WHERE status = 'running';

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