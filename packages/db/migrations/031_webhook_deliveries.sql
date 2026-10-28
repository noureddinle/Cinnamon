BEGIN;

CREATE TABLE webhook_deliveries (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    endpoint_id UUID NOT NULL REFERENCES webhook_endpoints(id) ON DELETE CASCADE,
    event_id UUID NOT NULL DEFAULT gen_random_uuid(),
    event_type VARCHAR(150) NOT NULL,
    payload JSONB NOT NULL,
    status VARCHAR(20) NOT NULL DEFAULT 'pending',
    attempt_count INTEGER NOT NULL DEFAULT 0,
    response_status INTEGER,
    response_body TEXT,
    next_attempt_at TIMESTAMPTZ,
    delivered_at TIMESTAMPTZ,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),

    CONSTRAINT webhook_deliveries_status_check
        CHECK (status IN ('pending', 'delivering', 'delivered', 'failed', 'dead')),
    CONSTRAINT webhook_deliveries_attempt_count_check
        CHECK (attempt_count >= 0),
    CONSTRAINT webhook_deliveries_payload_object
        CHECK (jsonb_typeof(payload) = 'object'),
    CONSTRAINT webhook_deliveries_response_status_check
        CHECK (response_status IS NULL OR (response_status >= 100 AND response_status <= 599))
);

CREATE UNIQUE INDEX webhook_deliveries_endpoint_event_uq
    ON webhook_deliveries (endpoint_id, event_id);

CREATE INDEX webhook_deliveries_retry_idx
    ON webhook_deliveries (status, next_attempt_at)
    WHERE status IN ('pending', 'failed');

CREATE INDEX webhook_deliveries_endpoint_created_idx
    ON webhook_deliveries (endpoint_id, created_at DESC);

CREATE TRIGGER webhook_deliveries_set_updated_at
BEFORE UPDATE ON webhook_deliveries
FOR EACH ROW
EXECUTE FUNCTION set_updated_at();

COMMENT ON TABLE webhook_deliveries IS 'Outbound webhook delivery attempts and retry state.';

COMMIT;
