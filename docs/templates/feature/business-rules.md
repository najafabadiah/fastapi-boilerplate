# {Entity} Business Rules

**Version:** 1.0
**Last Updated:** {date}

This document is the **backend checklist** for {entity} business rules. Each rule includes its current implementation status and the layer responsible for enforcement.

> **Note:** All {entity} services raise **domain exceptions** (`ResourceNotFoundError`, `ResourceAlreadyExistsError`, `BusinessRuleViolationError`) instead of API errors. The global error handler maps these to the correct HTTP responses.

---

## Table of Contents

1. [Ownership / Hierarchy Rules](#1-ownership--hierarchy-rules)   ← Rename/remove as appropriate
2. [Uniqueness Rules](#2-uniqueness-rules)
3. [Status & Lifecycle Rules](#3-status--lifecycle-rules)
4. [Deletion Rules](#4-deletion-rules)
5. [Validation Rules](#5-validation-rules)
6. [Security Rules](#6-security-rules)

---

## 1. Ownership / Hierarchy Rules

> Rename this section to match your domain (e.g., "Relationship Rules", "Parent Rules", "Membership Rules").
> Remove this section entirely if your entity has no ownership or hierarchy constraints.

| # | Rule | Enforced By | Status |
|---|------|-------------|--------|
| O-1 | {Rule description} | Service | Implemented |
| O-2 | {Rule description} | DB constraint | Implemented |
| O-3 | {Rule description} | — | **Not implemented** |

### Backend Checklist - Ownership

- [x] {Completed rule}
- [ ] {Pending rule} (O-3)

---

## 2. Uniqueness Rules

| # | Rule | Enforced By | Status |
|---|------|-------------|--------|
| U-1 | {Entity} slug must be globally unique | Service + DB unique index | Implemented |
| U-2 | Slug uniqueness check excludes self on update | Service (`exclude_id` param) | Implemented |
| U-3 | {Other unique field} must be unique | — | **Not implemented** |

### Backend Checklist - Uniqueness

- [x] Check slug uniqueness before create
- [x] Check slug uniqueness before update (with self-exclusion)
- [ ] Check {other field} uniqueness (U-3)

---

## 3. Status & Lifecycle Rules

> Remove this section if the entity has no status lifecycle.

{Entity} statuses: `active`, `suspended`, `cancelled`.

| # | Rule | Enforced By | Status |
|---|------|-------------|--------|
| S-1 | New {entities} default to `active` status | Model default | Implemented |
| S-2 | Valid statuses are: `active`, `suspended`, `cancelled` | DB check constraint + schema | Implemented |
| S-3 | Only allowed transitions should be permitted (see state machine) | — | **Not implemented** |
| S-4 | Suspending a parent should cascade to children (or block) | — | **Not implemented** |
| S-5 | Cancelling a {entity} should cascade (or block) | — | **Not implemented** |
| S-6 | Mutations should be blocked on `cancelled` {entities} | — | **Not implemented** |

### Proposed State Machine

```
                  activate()
        +--------------------------+
        |                          |
        v                          |
  +-----------+   suspend()   +-----------+
  |  active   | -----------> | suspended |
  +-----------+              +-----------+
        |                          |
        |  cancel()    cancel()    |
        v                          v
  +-----------+              +-----------+
  | cancelled | <----------- | cancelled |
  +-----------+              +-----------+
```

**Allowed transitions:**

| From | To | Action |
|------|----|--------|
| `active` | `suspended` | `suspend()` |
| `active` | `cancelled` | `cancel()` |
| `suspended` | `active` | `activate()` |
| `suspended` | `cancelled` | `cancel()` |

**Blocked transitions:**

| From | To | Reason |
|------|----|--------|
| `cancelled` | `active` | Requires special reactivation flow |
| `cancelled` | `suspended` | Terminal state |

### Backend Checklist - Status

- [x] Default status set to `active` on creation
- [x] Status values constrained by DB check constraint
- [x] `activate()`, `suspend()`, `cancel()` methods exist on model
- [ ] Enforce state transition rules (S-3)
- [ ] Handle cascade on parent suspend/cancel (S-4, S-5)
- [ ] Block mutations on cancelled {entities} (S-6)

---

## 4. Deletion Rules

| # | Rule | Enforced By | Status |
|---|------|-------------|--------|
| D-1 | Deletion is always soft-delete (`deleted_at` timestamp) | Service + Repository | Implemented |
| D-2 | Cannot delete {entity} with active {children/relationships} | Service | Implemented |
| D-3 | Cannot delete {entity} with active {subscriptions/etc.} | — | **Not implemented** |
| D-4 | Soft-deleted {entities} excluded from all queries | Repository (`deleted_at IS NULL` filter) | Implemented |
| D-5 | Soft-deleted {entities} can be restored | Repository (`restore()` method exists) | Implemented |

### Backend Checklist - Deletion

- [x] Soft-delete via `deleted_at` timestamp
- [x] Check for active {children} before deletion
- [x] Exclude soft-deleted records from queries
- [x] Restore capability exists in repository
- [ ] Check for active {subscriptions} (D-3)

---

## 5. Validation Rules

Input validation enforced at the schema layer (Pydantic v2).

| # | Rule | Field | Constraint |
|---|------|-------|------------|
| V-1 | Name length | `name` | {min}-{max} characters |
| V-2 | Slug format | `slug` | {min}-{max} chars, regex `^[a-z0-9]+(?:-[a-z0-9]+)*$` |
| V-3 | Status values | `status` | `active`, `suspended`, `cancelled` |
| V-4 | {Field} format | `{field}` | {Constraint} |
| V-5 | Pagination bounds | `page` | min: 1 |
| V-6 | Page size bounds | `page_size` | min: 1, max: 100 |
| V-7 | Sort field whitelist | `sort_by` | `name`, `slug`, `status`, `created_at`, `updated_at` |
| V-8 | Sort order values | `sort_order` | `asc`, `desc` |
| V-9 | Search term length | `search` | min: 2 characters |
| V-10 | UUID format | path params | Valid UUID v4 |

### Backend Checklist - Validation

- [x] Rules V-1 through V-10 enforced via Pydantic schemas
- [ ] {Any pending validation rule}

---

## 6. Security Rules

| # | Rule | Enforced By | Status |
|---|------|-------------|--------|
| SEC-1 | All endpoints require authentication | Route middleware | **Not implemented** |
| SEC-2 | Permission checks at route level (`@require_permission`) | Route decorator | **Not implemented** |
| SEC-3 | Permission checks at service level | Service | **Not implemented** |
| SEC-4 | RLS tenant context set before all DB operations | Controller via UoW | **Not implemented** |
| SEC-5 | Users can only operate on authorized resources | RLS + Permission | **Not implemented** |
| SEC-6 | API responses use schema serialization (no raw ORM objects) | Controller | Implemented |
| SEC-7 | SQL injection prevention via ORM/parameterized queries | Repository | Implemented |
| SEC-8 | Internal error details hidden in production | Error handler | Implemented |

### Required Permissions (planned)

| Endpoint | Permission |
|----------|------------|
| `GET /{entities}` | `{entity}:read:own` |
| `POST /{entities}` | `{entity}:create` |
| `GET /{entities}/<id>` | `{entity}:read:own` |
| `PUT /{entities}/<id>` | `{entity}:update:own` |
| `DELETE /{entities}/<id>` | `{entity}:delete:own` |

### Backend Checklist - Security

- [ ] Add authentication middleware to all {entity} routes (SEC-1)
- [ ] Add `@require_permission` decorators (SEC-2)
- [ ] Add service-level permission checks (SEC-3)
- [ ] Enable `uow.set_tenant_context()` in all controller mutations (SEC-4)
- [ ] Implement RLS policies for {entities} table (SEC-5)
- [x] Schema serialization for all responses (SEC-6)
- [x] ORM-based queries, no string concatenation (SEC-7)
- [x] Production error details hidden (SEC-8)
