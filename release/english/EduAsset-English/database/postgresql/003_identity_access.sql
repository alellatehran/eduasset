-- EduAsset enterprise identity, organization membership and RBAC schema.
-- Apply after 001_core_schema.sql and 002_enterprise_features.sql.
BEGIN;
CREATE TABLE IF NOT EXISTS users (
 id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
 username VARCHAR(120) NOT NULL,
 display_name VARCHAR(200) NOT NULL,
 password_hash TEXT NOT NULL,
 password_scheme VARCHAR(40) NOT NULL DEFAULT 'pbkdf2_sha256',
 is_active BOOLEAN NOT NULL DEFAULT TRUE,
 failed_attempts INTEGER NOT NULL DEFAULT 0 CHECK(failed_attempts>=0),
 locked_until TIMESTAMPTZ,
 last_login_at TIMESTAMPTZ,
 created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
 updated_at TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE UNIQUE INDEX IF NOT EXISTS idx_users_username_lower ON users(lower(username));
CREATE TABLE IF NOT EXISTS organization_roles (
 id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
 organization_id BIGINT NOT NULL REFERENCES organizations(id) ON DELETE CASCADE,
 role_code VARCHAR(60) NOT NULL,
 role_name VARCHAR(160) NOT NULL,
 is_system_role BOOLEAN NOT NULL DEFAULT FALSE,
 is_active BOOLEAN NOT NULL DEFAULT TRUE,
 UNIQUE(organization_id,role_code)
);
CREATE TABLE IF NOT EXISTS permissions (
 id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
 permission_code VARCHAR(120) NOT NULL UNIQUE,
 description VARCHAR(240) NOT NULL
);
CREATE TABLE IF NOT EXISTS role_permissions (
 role_id BIGINT NOT NULL REFERENCES organization_roles(id) ON DELETE CASCADE,
 permission_id BIGINT NOT NULL REFERENCES permissions(id) ON DELETE CASCADE,
 PRIMARY KEY(role_id,permission_id)
);
CREATE TABLE IF NOT EXISTS organization_memberships (
 id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
 organization_id BIGINT NOT NULL REFERENCES organizations(id) ON DELETE CASCADE,
 user_id BIGINT NOT NULL REFERENCES users(id) ON DELETE CASCADE,
 role_id BIGINT NOT NULL REFERENCES organization_roles(id),
 is_active BOOLEAN NOT NULL DEFAULT TRUE,
 joined_at TIMESTAMPTZ NOT NULL DEFAULT now(),
 UNIQUE(organization_id,user_id)
);
CREATE INDEX IF NOT EXISTS idx_memberships_user_active ON organization_memberships(user_id,organization_id) WHERE is_active=TRUE;
CREATE TABLE IF NOT EXISTS user_sessions (
 id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
 user_id BIGINT NOT NULL REFERENCES users(id) ON DELETE CASCADE,
 token_hash CHAR(64) NOT NULL UNIQUE,
 created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
 expires_at TIMESTAMPTZ NOT NULL,
 last_seen_at TIMESTAMPTZ NOT NULL DEFAULT now(),
 revoked_at TIMESTAMPTZ,
 ip_address INET,
 user_agent TEXT,
 CHECK(expires_at>created_at)
);
CREATE INDEX IF NOT EXISTS idx_user_sessions_active ON user_sessions(user_id,expires_at) WHERE revoked_at IS NULL;
CREATE TABLE IF NOT EXISTS authentication_events (
 id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
 user_id BIGINT REFERENCES users(id) ON DELETE SET NULL,
 username VARCHAR(120) NOT NULL,
 event_type VARCHAR(80) NOT NULL,
 occurred_at TIMESTAMPTZ NOT NULL DEFAULT now(),
 ip_address INET,
 details JSONB NOT NULL DEFAULT '{}'::jsonb
);
CREATE INDEX IF NOT EXISTS idx_auth_events_user_time ON authentication_events(user_id,occurred_at DESC);
CREATE INDEX IF NOT EXISTS idx_auth_events_username_time ON authentication_events(lower(username),occurred_at DESC);
COMMIT;
