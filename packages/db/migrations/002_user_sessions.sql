BEGIN;

CREATE TABLE user_sessions (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    token_hash CHAR(64) NOT NULL,
    ip_address INET,
    user_agent TEXT,
    expires_at TIMESTAMPTZ NOT NULL,
    revoked_at TIMESTAMPTZ,
    last_seen_at TIMESTAMPTZ,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),

    CONSTRAINT user_sessions_expiry_check
        CHECK (expires_at > created_at)
);

CREATE UNIQUE INDEX user_sessions_token_hash_uq
    ON user_sessions (token_hash);

CREATE INDEX user_sessions_user_active_idx
    ON user_sessions (user_id, expires_at DESC)
    WHERE revoked_at IS NULL;

CREATE INDEX user_sessions_expires_at_idx
    ON user_sessions (expires_at)
    WHERE revoked_at IS NULL;

COMMENT ON TABLE user_sessions IS 'Hashed application session/refresh tokens and session metadata.';

COMMIT;
