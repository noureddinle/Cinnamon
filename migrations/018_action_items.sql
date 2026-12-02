BEGIN;

CREATE TABLE action_items (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    meeting_analysis_id UUID NOT NULL REFERENCES meeting_analyses(id) ON DELETE CASCADE,
    task TEXT NOT NULL,
    description TEXT,
    assignee_user_id UUID REFERENCES users(id) ON DELETE SET NULL,
    assignee_name VARCHAR(255),
    due_date DATE,
    priority VARCHAR(20) NOT NULL DEFAULT 'normal',
    status VARCHAR(20) NOT NULL DEFAULT 'open',
    completed_at TIMESTAMPTZ,
    source_segment_ids INTEGER[] NOT NULL DEFAULT '{}',
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),

    CONSTRAINT action_items_task_not_blank
        CHECK (btrim(task) <> ''),
    CONSTRAINT action_items_priority_check
        CHECK (priority IN ('low', 'normal', 'high', 'urgent')),
    CONSTRAINT action_items_status_check
        CHECK (status IN ('open', 'in_progress', 'completed', 'cancelled'))
);

CREATE INDEX action_items_analysis_status_idx
    ON action_items (meeting_analysis_id, status);

CREATE INDEX action_items_assignee_due_idx
    ON action_items (assignee_user_id, due_date)
    WHERE assignee_user_id IS NOT NULL AND status IN ('open', 'in_progress');

CREATE INDEX action_items_due_idx
    ON action_items (due_date)
    WHERE due_date IS NOT NULL AND status IN ('open', 'in_progress');

CREATE INDEX action_items_source_segments_gin_idx
    ON action_items USING GIN (source_segment_ids);

CREATE TRIGGER action_items_set_updated_at
BEFORE UPDATE ON action_items
FOR EACH ROW
EXECUTE FUNCTION set_updated_at();

COMMENT ON TABLE action_items IS 'Structured follow-up actions extracted from meeting analyses.';

COMMIT;
