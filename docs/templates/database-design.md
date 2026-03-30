# {Project Name} - Database Schema Design

**Version:** 1.0
**Last Updated:** {date}
**Database:** PostgreSQL 16+

---

## Table of Contents

1. [Extensions](#1-extensions)
2. [Design Conventions](#2-design-conventions)
3. [Foundation Schema](#3-foundation-schema)
4. [Audit Logging](#4-audit-logging)
5. [Reusable Patterns](#5-reusable-patterns)
   - [Standard Table Template](#51-standard-table-template)
   - [Versioned Records Pattern](#52-versioned-records-pattern)
   - [Soft Delete Pattern](#53-soft-delete-pattern)
   - [Row-Level Security (RLS)](#54-row-level-security-rls)
   - [Partitioned Tables (High-Volume)](#55-partitioned-tables-high-volume)
6. [Materialized Views](#6-materialized-views)
7. [Design Rules](#7-design-rules)

---

## 1. Extensions

```sql
-- Case-insensitive text (emails, role names)
CREATE EXTENSION IF NOT EXISTS "citext";

-- UUID generation
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";

-- Query monitoring and performance tuning
CREATE EXTENSION IF NOT EXISTS pg_stat_statements;

-- Hierarchical path queries (if needed: folder trees, org trees)
-- CREATE EXTENSION IF NOT EXISTS ltree;

-- Geospatial queries (if needed)
-- CREATE EXTENSION IF NOT EXISTS postgis;

-- Time-series optimization (evaluate when query performance degrades at scale)
-- CREATE EXTENSION IF NOT EXISTS timescaledb;

-- Vector similarity search — AI embeddings, semantic search, recommendations
-- CREATE EXTENSION IF NOT EXISTS vector;
```

---

## 2. Design Conventions

### Column Types

| Use Case | Type | Reason |
|----------|------|--------|
| Primary keys | `UUID DEFAULT gen_random_uuid()` | No sequential guessing, globally unique |
| Foreign keys | `UUID NOT NULL` | Always explicit nullability |
| Emails, role names | `CITEXT` | Case-insensitive without wrapping in `LOWER()` |
| All text fields | `TEXT` | No length overhead; enforce length via `CHECK` if needed |
| Timestamps | `TIMESTAMPTZ` | Always timezone-aware |
| JSON data | `JSONB` | Binary JSON — supports indexing |
| Boolean flags | `BOOLEAN DEFAULT false` | Explicit default, never NULL |

### Naming Conventions

| Object | Convention | Example |
|--------|-----------|---------|
| Tables | `plural_snake_case` | `users`, `audit_logs` |
| Columns | `snake_case` | `created_at`, `user_id` |
| Primary key | always `id` | `id UUID PRIMARY KEY` |
| Foreign keys | `{referenced_table_singular}_id` | `user_id`, `post_id` |
| Indexes | `idx_{table}_{column(s)}` | `idx_users_email` |
| Unique indexes | `idx_{table}_{column(s)}_unique` | `idx_users_email_unique` |
| Constraints | `check_{table}_{column}` | `check_users_status` |
| Triggers | `{action}_{table}_trigger` | `set_updated_at_users_trigger` |
| Functions | `verb_noun()` | `set_updated_at()`, `soft_delete_user()` |

### Standard Audit Columns

Every table must include:

```sql
created_by  UUID REFERENCES users(id) ON DELETE SET NULL,
created_at  TIMESTAMPTZ NOT NULL DEFAULT NOW(),
updated_by  UUID REFERENCES users(id) ON DELETE SET NULL,
updated_at  TIMESTAMPTZ NOT NULL DEFAULT NOW()
```

### Soft Delete Column

On any table that supports logical deletion:

```sql
deleted_at  TIMESTAMPTZ   -- NULL = active; set = soft deleted
```

All queries on soft-deletable tables must filter `WHERE deleted_at IS NULL`.
Prefer creating an `active_{table}` view to enforce this automatically (see §7.3).

### Constraint Placement

Separate constraints from `CREATE TABLE` for readability:

```sql
-- ✅ Preferred
CREATE TABLE users ( ... );
ALTER TABLE users ADD CONSTRAINT check_users_status
    CHECK (status IN ('active', 'suspended', 'deactivated'));

-- ❌ Avoid for complex tables — harder to scan
CREATE TABLE users (
    status TEXT NOT NULL CHECK (status IN ('active', 'suspended'))
);
```

---

## 3. Foundation Schema

```sql
-- Users
CREATE TABLE users (
    id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    external_uid    TEXT UNIQUE NOT NULL,   -- Auth provider UID (Firebase, Auth0, etc.)
    email           CITEXT UNIQUE NOT NULL,
    email_verified  BOOLEAN DEFAULT false,

    -- Profile
    full_name   TEXT,
    avatar_url  TEXT,
    preferences JSONB DEFAULT '{}',

    -- Status
    status  TEXT NOT NULL DEFAULT 'active',

    -- Audit
    created_by  UUID REFERENCES users(id) ON DELETE SET NULL,
    created_at  TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_by  UUID REFERENCES users(id) ON DELETE SET NULL,
    updated_at  TIMESTAMPTZ NOT NULL DEFAULT NOW(),

    -- Soft delete
    deleted_at  TIMESTAMPTZ

);

ALTER TABLE users ADD CONSTRAINT check_users_status
    CHECK (status IN ('active', 'suspended', 'deactivated'));

CREATE INDEX idx_users_external_uid ON users(external_uid);
CREATE INDEX idx_users_email        ON users(email);
CREATE INDEX idx_users_status       ON users(status) WHERE deleted_at IS NULL;

```

---

## 4. Audit Logging

```sql
-- Immutable audit trail — never UPDATE or DELETE rows
CREATE TABLE audit_logs (
    id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id         UUID REFERENCES users(id) ON DELETE SET NULL,

    action          TEXT NOT NULL,   -- e.g. 'CREATE', 'UPDATE', 'DELETE', 'LOGIN'
    resource_type   TEXT NOT NULL,   -- e.g. 'user', '{entity}'
    resource_id     TEXT,            -- UUID as TEXT for flexibility

    -- Request context
    ip_address  INET,
    user_agent  TEXT,
    metadata    JSONB DEFAULT '{}',  -- before/after state, extra context

    -- No updated_at — append-only
    created_at  TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX idx_audit_logs_user         ON audit_logs(user_id, created_at DESC);
CREATE INDEX idx_audit_logs_resource     ON audit_logs(resource_type, resource_id);
CREATE INDEX idx_audit_logs_created_at   ON audit_logs(created_at DESC);

-- Helper called by other functions
CREATE OR REPLACE FUNCTION log_audit(
    p_user_id       UUID,
    p_action        TEXT,
    p_resource_type TEXT,
    p_resource_id   TEXT,
    p_metadata      JSONB DEFAULT '{}'
) RETURNS void AS $$
BEGIN
    INSERT INTO audit_logs(user_id, action, resource_type, resource_id, metadata)
    VALUES (p_user_id, p_action, p_resource_type, p_resource_id, p_metadata);
END;
$$ LANGUAGE plpgsql;
```

---

## 5. Reusable Patterns

### 5.1 Standard Table Template

```sql
CREATE TABLE {entities} (
    id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),

    name    TEXT NOT NULL,
    status  TEXT NOT NULL DEFAULT 'active',

    -- Audit
    created_by  UUID REFERENCES users(id) ON DELETE SET NULL,
    created_at  TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_by  UUID REFERENCES users(id) ON DELETE SET NULL,
    updated_at  TIMESTAMPTZ NOT NULL DEFAULT NOW(),

    -- Soft delete
    deleted_at  TIMESTAMPTZ
);

ALTER TABLE {entities} ADD CONSTRAINT check_{entities}_status
    CHECK (status IN ('active', 'inactive'));

CREATE INDEX idx_{entities}_status       ON {entities}(status) WHERE deleted_at IS NULL;

-- Auto-update updated_at on every write
CREATE OR REPLACE FUNCTION set_updated_at() RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_at = NOW();
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

CREATE TRIGGER set_{entities}_updated_at
    BEFORE UPDATE ON {entities}
    FOR EACH ROW EXECUTE FUNCTION set_updated_at();
```

### 5.2 Versioned Records Pattern

Use when you need a full history of changes (config, documents, templates):

```sql
CREATE TABLE {entity}_versions (
    id          UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    {entity}_id UUID NOT NULL REFERENCES {entities}(id) ON DELETE CASCADE,

    version     INTEGER NOT NULL DEFAULT 1,
    is_active   BOOLEAN DEFAULT false,
    payload     JSONB NOT NULL,           -- the versioned data

    change_summary  TEXT,
    applied_at      TIMESTAMPTZ,

    -- Audit
    created_by  UUID REFERENCES users(id) ON DELETE SET NULL,
    created_at  TIMESTAMPTZ NOT NULL DEFAULT NOW(),

    UNIQUE({entity}_id, version)
);

CREATE INDEX idx_{entity}_versions_parent ON {entity}_versions({entity}_id, version DESC);
CREATE INDEX idx_{entity}_versions_active ON {entity}_versions({entity}_id, is_active) WHERE is_active = true;

-- Enforce one active version per parent
CREATE UNIQUE INDEX idx_{entity}_versions_one_active
    ON {entity}_versions({entity}_id) WHERE is_active = true;

-- Auto-increment version on insert
CREATE OR REPLACE FUNCTION set_{entity}_version() RETURNS TRIGGER AS $$
BEGIN
    IF NEW.version IS NULL OR NEW.version = 1 THEN
        SELECT COALESCE(MAX(version), 0) + 1 INTO NEW.version
        FROM {entity}_versions WHERE {entity}_id = NEW.{entity}_id;
    END IF;
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

CREATE TRIGGER set_{entity}_version_trigger
    BEFORE INSERT ON {entity}_versions
    FOR EACH ROW EXECUTE FUNCTION set_{entity}_version();

-- Activate a specific version
CREATE OR REPLACE FUNCTION activate_{entity}_version(
    p_{entity}_id   UUID,
    p_version       INTEGER,
    p_user_id       UUID
) RETURNS BOOLEAN AS $$
BEGIN
    UPDATE {entity}_versions SET is_active = false
    WHERE {entity}_id = p_{entity}_id AND is_active = true;

    UPDATE {entity}_versions
    SET is_active = true, applied_at = NOW()
    WHERE {entity}_id = p_{entity}_id AND version = p_version;

    PERFORM log_audit(p_user_id, 'ACTIVATE_VERSION', '{entity}',
        p_{entity}_id::TEXT, jsonb_build_object('version', p_version));

    RETURN FOUND;
END;
$$ LANGUAGE plpgsql;
```

### 5.3 Soft Delete Pattern

```sql
-- View to hide deleted rows from application queries
CREATE VIEW active_{entities} AS
SELECT * FROM {entities} WHERE deleted_at IS NULL;

-- Reusable soft delete function
CREATE OR REPLACE FUNCTION soft_delete_{entity}(
    p_{entity}_id   UUID,
    p_user_id       UUID
) RETURNS BOOLEAN AS $$
BEGIN
    UPDATE {entities}
    SET deleted_at  = NOW(),
        updated_at  = NOW(),
        updated_by  = p_user_id,
        status      = 'inactive'
    WHERE id = p_{entity}_id
    AND deleted_at IS NULL;

    PERFORM log_audit(p_user_id, 'SOFT_DELETE', '{entity}', p_{entity}_id::TEXT);
    RETURN FOUND;
END;
$$ LANGUAGE plpgsql;
```

**Unique constraints with soft delete** — use partial indexes so deleted rows don't block re-creation:

```sql
-- ❌ Blocks re-creating the same email after soft delete
UNIQUE(email)

-- ✅ Only enforces uniqueness on active rows
CREATE UNIQUE INDEX idx_users_email_active
    ON users(email)
    WHERE deleted_at IS NULL;
```

| Pro | Con |
|-----|-----|
| Data recovery on accidental delete | Every query must filter `WHERE deleted_at IS NULL` |
| Full lifecycle audit trail | Table grows without bound — archive periodically |
| Historical reporting across deleted records | Unique constraints need partial index workaround |

### 5.4 Row-Level Security (RLS)

Enable RLS to enforce data ownership at the database level:

```sql
ALTER TABLE {entities} ENABLE ROW LEVEL SECURITY;
ALTER TABLE {entities} FORCE ROW LEVEL SECURITY;

-- Application sets the current user at the start of each request
CREATE OR REPLACE FUNCTION set_current_user_id(p_user_id UUID) RETURNS void AS $$
BEGIN
    PERFORM set_config('app.current_user_id', p_user_id::TEXT, true);
END;
$$ LANGUAGE plpgsql;

-- Policy: users only see their own rows
CREATE POLICY user_isolation ON {entities}
    USING (user_id = current_setting('app.current_user_id')::UUID);
```

```python
# Set at the start of every authenticated request (UoW or middleware)
await session.execute(
    text("SELECT set_current_user_id(:user_id)"),
    {"user_id": str(current_user.id)}
)
```

### 5.5 Partitioned Tables (High-Volume)

Use for append-heavy time-series data (logs, events, telemetry) at scale:

```sql
-- Range-partitioned by month
CREATE TABLE {entity}_logs (
    id              UUID NOT NULL DEFAULT gen_random_uuid(),
    {entity}_id     UUID NOT NULL REFERENCES {entities}(id) ON DELETE CASCADE,
    payload         JSONB NOT NULL,
    recorded_at     TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    created_at      TIMESTAMPTZ NOT NULL DEFAULT NOW()
) PARTITION BY RANGE (recorded_at);

-- Propagates automatically to all partitions
CREATE INDEX idx_{entity}_logs_{entity}   ON {entity}_logs({entity}_id, recorded_at DESC);

-- Create monthly partitions (schedule via pg_cron or application cron)
CREATE OR REPLACE FUNCTION create_monthly_partitions(
    p_table_name    TEXT,
    p_months_ahead  INTEGER DEFAULT 3
) RETURNS void AS $$
DECLARE
    partition_date  DATE := DATE_TRUNC('month', NOW())::DATE;
    next_month      DATE;
    partition_name  TEXT;
BEGIN
    FOR i IN 0..p_months_ahead - 1 LOOP
        next_month     := (partition_date + INTERVAL '1 month')::DATE;
        partition_name := p_table_name || '_' || TO_CHAR(partition_date, 'YYYY_MM');

        IF NOT EXISTS (SELECT 1 FROM pg_class WHERE relname = partition_name) THEN
            EXECUTE format(
                'CREATE TABLE IF NOT EXISTS %I PARTITION OF %I FOR VALUES FROM (%L) TO (%L)',
                partition_name, p_table_name, partition_date, next_month
            );
        END IF;

        partition_date := next_month;
    END LOOP;
END;
$$ LANGUAGE plpgsql;

-- Run monthly: SELECT create_monthly_partitions('{entity}_logs', 3);
```

---

## 6. Materialized Views

Use for expensive aggregations read frequently but where slight staleness is acceptable:

```sql
CREATE MATERIALIZED VIEW {entity}_summary AS
SELECT
    user_id,
    COUNT(*)                                          AS total,
    COUNT(*) FILTER (WHERE status = 'active')         AS active_count,
    COUNT(*) FILTER (WHERE status = 'inactive')       AS inactive_count,
    MAX(created_at)                                   AS last_created_at
FROM {entities}
WHERE deleted_at IS NULL
GROUP BY user_id;

CREATE UNIQUE INDEX idx_{entity}_summary_user ON {entity}_summary(user_id);

-- Refresh concurrently (no table lock, requires unique index above)
REFRESH MATERIALIZED VIEW CONCURRENTLY {entity}_summary;
```

| Use materialized views for | Avoid when |
|---------------------------|-----------|
| Dashboard counters over large tables | Data must be real-time |
| Multi-JOIN summaries read on every request | Table is small (< 10k rows) |
| Reporting queries (5–60 min staleness is OK) | Write-heavy tables (refresh cost too high) |

---

## 7. Design Rules

### Index Decision Guide

| Query Pattern | Index Type |
|--------------|-----------|
| `WHERE user_id = ?` | B-tree on `user_id` |
| `WHERE deleted_at IS NULL` (high traffic) | Partial B-tree `WHERE deleted_at IS NULL` |
| `WHERE status = 'active'` | Partial B-tree `WHERE status = 'active'` |
| `WHERE tags @> ARRAY[?]` | GIN on array column |
| `WHERE payload @> ?` | GIN on JSONB column |
| `ORDER BY created_at DESC` | B-tree on `created_at DESC` |
| Unique per owner | Partial unique `WHERE deleted_at IS NULL` |

### Critical Rules

❌ **NEVER:**
- Use `SERIAL` / `INTEGER` primary keys — use `UUID DEFAULT gen_random_uuid()`
- Use `VARCHAR(n)` — use `TEXT` + `CHECK` constraint if length matters
- Use `TIMESTAMP` without timezone — always `TIMESTAMPTZ`
- Hard-delete rows from auditable tables — use soft delete
- Bypass RLS with `SET row_security = off` in application code
- Write raw SQL with user input — always parameterized queries
- Edit a migration already applied to staging or production

✅ **ALWAYS:**
- Include audit columns on every table (`created_by`, `created_at`, `updated_by`, `updated_at`)
- Add `deleted_at` on any soft-deletable table
- Filter `WHERE deleted_at IS NULL` on all queries (or use `active_*` views)
- Use partial indexes for filtered queries (`status`, `deleted_at`)
- Create indexes on all foreign key columns (PostgreSQL does not auto-create them)
- Separate constraints from `CREATE TABLE` using `ALTER TABLE`
- Test `alembic downgrade -1` before merging any migration PR
