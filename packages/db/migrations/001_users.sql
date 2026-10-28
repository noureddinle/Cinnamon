BEGIN;

CREATE TABLE users (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    email CITEXT NOT NULL,
    display_name VARCHAR(255) NOT NULL,
    avatar_url TEXT,
    locale VARCHAR(16) NOT NULL DEFAULT 'en',
    timezone VARCHAR(64) NOT NULL DEFAULT 'UTC',
    status VARCHAR(20) NOT NULL DEFAULT 'active',
    last_login_at TIMESTAMPTZ,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    deleted_at TIMESTAMPTZ,

    CONSTRAINT users_display_name_not_blank
        CHECK (btrim(display_name) <> ''),
    CONSTRAINT users_status_check
        CHECK (status IN ('active', 'suspended', 'disabled'))
);

CREATE UNIQUE INDEX users_email_uq
    ON users (email)
    WHERE deleted_at IS NULL;

CREATE INDEX users_status_idx
    ON users (status)
    WHERE deleted_at IS NULL;

CREATE INDEX users_created_at_idx
    ON users (created_at DESC);

CREATE TRIGGER users_set_updated_at
BEFORE UPDATE ON users
FOR EACH ROW
EXECUTE FUNCTION set_updated_at();

COMMENT ON TABLE users IS 'Application users. Authentication secrets are not stored here.';

COMMIT;
