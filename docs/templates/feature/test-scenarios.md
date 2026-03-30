# {Entity} Test Scenarios & Cases

**Version:** 1.0
**Last Updated:** {date}
**Source Documents:** [api-reference.md](api-reference.md), [business-rules.md](business-rules.md), [error-catalog.md](error-catalog.md)

---

## Table of Contents

1. [Create {Entity} (POST /{entities})](#1-create-{entity})
2. [Get {Entity} by ID (GET /{entities}/\<id\>)](#2-get-{entity}-by-id)
3. [List {Entities} (GET /{entities})](#3-list-{entities})
4. [Update {Entity} (PUT /{entities}/\<id\>)](#4-update-{entity})
5. [Delete {Entity} (DELETE /{entities}/\<id\>)](#5-delete-{entity})
6. [Status Transitions](#6-status-transitions)   ← Remove if not applicable
7. [Error Response Format](#7-error-response-format)

---

## 1. Create {Entity}

### 1.1 Happy Path

| # | Scenario | Input | Expected | Status |
|---|----------|-------|----------|--------|
| C-01 | Create {entity} with required fields only | `{ name, slug, {required_field} }` | 201, {entity} created with defaults applied | |
| C-02 | Create {entity} with all optional fields | `{ name, slug, ..., metadata }` | 201, all fields persisted | |
| C-03 | Create with metadata (JSON) | `{ ..., metadata: { "key": "value" } }` | 201, metadata stored as-is | |
| C-04 | Name at minimum length ({min} chars) | `{ name: "{"x".repeat(min)}", ... }` | 201 (boundary - valid) | |
| C-05 | Name at maximum length ({max} chars) | `{ name: "{"x".repeat(max)}", ... }` | 201 (boundary - valid) | |

### 1.2 Validation Errors (400)

| # | Scenario | Input | Expected Error Code | Status |
|---|----------|-------|---------------------|--------|
| C-10 | Missing `name` | `{ slug, ... }` | `VALIDATION_ERROR` | |
| C-11 | Missing `slug` | `{ name, ... }` | `VALIDATION_ERROR` | |
| C-12 | Missing required `{field}` | `{ name, slug }` | `VALIDATION_ERROR` | |
| C-13 | Empty request body | `{}` | `VALIDATION_ERROR` | |
| C-14 | Name too short (< {min} chars) | `{ name: "{"x".repeat(min-1)}", ... }` | `VALIDATION_ERROR` | |
| C-15 | Name too long (> {max} chars) | `{ name: "{"x".repeat(max+1)}", ... }` | `VALIDATION_ERROR` | |
| C-16 | Slug with uppercase | `{ slug: "My-Entity", ... }` | `VALIDATION_ERROR` | |
| C-17 | Slug with spaces | `{ slug: "my entity", ... }` | `VALIDATION_ERROR` | |
| C-18 | Slug with special chars | `{ slug: "my_entity!", ... }` | `VALIDATION_ERROR` | |
| C-19 | Slug with leading hyphen | `{ slug: "-my-entity", ... }` | `VALIDATION_ERROR` | |
| C-20 | Slug with trailing hyphen | `{ slug: "my-entity-", ... }` | `VALIDATION_ERROR` | |
| C-21 | Slug with consecutive hyphens | `{ slug: "my--entity", ... }` | `VALIDATION_ERROR` | |
| C-22 | Valid slug (lowercase + hyphens) | `{ slug: "my-entity-123", ... }` | 201 (valid) | |
| C-23 | `{field}` invalid format | `{ {field}: "invalid", ... }` | `VALIDATION_ERROR` | |

### 1.3 Business Rule Violations (422)

| # | Scenario | Input | Expected Error Code | Status |
|---|----------|-------|---------------------|--------|
| C-30 | {Business rule violation 1} | `{ {field}: {invalid_value}, ... }` | `{BUSINESS_RULE_ERROR}` | |
| C-31 | {Business rule violation 2} | `{ ... }` | `{BUSINESS_RULE_ERROR}` | |

### 1.4 Conflict Errors (409)

| # | Scenario | Input | Expected Error Code | Status |
|---|----------|-------|---------------------|--------|
| C-40 | Duplicate slug | Create {entity} with slug that already exists | `SLUG_ALREADY_EXISTS` | |
| C-41 | {Other uniqueness violation} | {Condition} | `{CONFLICT_ERROR}` | |

### 1.5 Not Found Errors (404)

| # | Scenario | Input | Expected Error Code | Status |
|---|----------|-------|---------------------|--------|
| C-50 | Related resource does not exist | `{ related_id: <non-existent-uuid> }` | `{RELATED}_NOT_FOUND` | |
| C-51 | Related resource was soft-deleted | `{ related_id: <deleted-uuid> }` | `{RELATED}_NOT_FOUND` | |

---

## 2. Get {Entity} by ID

### 2.1 Happy Path

| # | Scenario | Input | Expected | Status |
|---|----------|-------|----------|--------|
| G-01 | Get existing {entity} | Valid UUID | 200, full {entity} object with all fields | |
| G-02 | Response includes related data | Get {entity} with {relation} | 200, {relation} nested object populated | |

### 2.2 Error Cases

| # | Scenario | Input | Expected Error Code | Status |
|---|----------|-------|---------------------|--------|
| G-10 | Invalid UUID format | `GET /{entities}/not-a-uuid` | `INVALID_UUID` | |
| G-11 | Non-existent UUID | `GET /{entities}/<valid-but-non-existent-uuid>` | `{ENTITY}_NOT_FOUND` | |
| G-12 | Soft-deleted {entity} | `GET /{entities}/<deleted-id>` | `{ENTITY}_NOT_FOUND` | |

---

## 3. List {Entities}

### 3.1 Happy Path

| # | Scenario | Query Params | Expected | Status |
|---|----------|--------------|----------|--------|
| L-01 | List with defaults | None | 200, page 1, page_size 20, pagination metadata | |
| L-02 | Custom pagination | `?page=2&page_size=10` | 200, correct offset and limit | |
| L-03 | Filter by status | `?status=active` | 200, only active {entities} returned | |
| L-04 | Filter by {field} | `?{field}={value}` | 200, filtered results | |
| L-05 | Search by name | `?search=keyword` | 200, {entities} matching "keyword" in name or slug | |
| L-06 | Sort by name ascending | `?sort_by=name&sort_order=asc` | 200, results sorted alphabetically | |
| L-07 | Sort by created_at descending | `?sort_by=created_at&sort_order=desc` | 200, newest first | |
| L-08 | Combined filters | `?status=active&sort_by=name` | 200, filtered and sorted correctly | |
| L-09 | Empty result set | Filters matching nothing | 200, `data: []`, `pagination.total: 0` | |

### 3.2 Pagination Edge Cases

| # | Scenario | Query Params | Expected | Status |
|---|----------|--------------|----------|--------|
| L-20 | First page | `?page=1` | `has_prev: false` | |
| L-21 | Last page | `?page=<last>` | `has_next: false` | |
| L-22 | Page beyond total | `?page=9999` | 200, `data: []` | |
| L-23 | page_size = 1 | `?page_size=1` | 200, one item per page, correct total_pages | |
| L-24 | page_size = 100 (max) | `?page_size=100` | 200, valid | |
| L-25 | Soft-deleted excluded | List after deleting {entity} | Deleted {entity} not in results | |

### 3.3 Validation Errors

| # | Scenario | Query Params | Expected Error Code | Status |
|---|----------|--------------|---------------------|--------|
| L-30 | page < 1 | `?page=0` | `VALIDATION_ERROR` | |
| L-31 | page_size < 1 | `?page_size=0` | `VALIDATION_ERROR` | |
| L-32 | page_size > 100 | `?page_size=101` | `VALIDATION_ERROR` | |
| L-33 | Invalid {field} filter | `?{field}=invalid` | `INVALID_{FIELD}` or `VALIDATION_ERROR` | |
| L-34 | Invalid status filter | `?status=deleted` | `INVALID_STATUS` | |
| L-35 | Search term too short | `?search=a` | `INVALID_SEARCH_TERM` | |
| L-36 | Invalid sort_by field | `?sort_by=invalid_field` | `VALIDATION_ERROR` | |
| L-37 | Invalid sort_order | `?sort_order=random` | `VALIDATION_ERROR` | |
| L-38 | Negative page number | `?page=-1` | `VALIDATION_ERROR` | |

---

## 4. Update {Entity}

### 4.1 Happy Path

| # | Scenario | Input | Expected | Status |
|---|----------|-------|----------|--------|
| U-01 | Update name | `{ name: "New Name" }` | 200, name updated | |
| U-02 | Update slug | `{ slug: "new-slug" }` | 200, slug updated | |
| U-03 | Update {field} | `{ {field}: {new_value} }` | 200, {field} updated | |
| U-04 | Update multiple fields | `{ name: "X", slug: "x" }` | 200, all fields updated | |
| U-05 | Partial update (single field) | `{ name: "Updated" }` | 200, only name changed, others untouched | |
| U-06 | Update slug to own current slug | `{ slug: "<own-current-slug>" }` | 200 (self-exclusion should succeed) | |
| U-07 | Clear optional field | `{ {nullable_field}: null }` | 200, field cleared | |

### 4.2 Immutable Fields

| # | Scenario | Input | Expected | Status |
|---|----------|-------|----------|--------|
| U-20 | Attempt to change `{immutable_field}` | `{ {immutable_field}: "new" }` | Field ignored or `VALIDATION_ERROR` | |

### 4.3 Error Cases

| # | Scenario | Input | Expected Error Code | Status |
|---|----------|-------|---------------------|--------|
| U-30 | Invalid UUID in path | `PUT /{entities}/not-uuid` | `INVALID_UUID` | |
| U-31 | Non-existent {entity} ID | Valid UUID, {entity} doesn't exist | `{ENTITY}_NOT_FOUND` | |
| U-32 | Slug conflict on update | `{ slug: "<existing-other-slug>" }` | `SLUG_ALREADY_EXISTS` | |
| U-33 | Name too short on update | `{ name: "{"x".repeat(min-1)}" }` | `VALIDATION_ERROR` | |
| U-34 | Invalid slug format on update | `{ slug: "UPPER" }` | `VALIDATION_ERROR` | |
| U-35 | Soft-deleted {entity} update | Update a deleted {entity} | `{ENTITY}_NOT_FOUND` | |

---

## 5. Delete {Entity}

### 5.1 Happy Path

| # | Scenario | Input | Expected | Status |
|---|----------|-------|----------|--------|
| D-01 | Delete {entity} with no {dependencies} | `DELETE /{entities}/<id>` | 200, `deleted_at` set, message returned | |
| D-02 | Deleted {entity} excluded from lists | List after delete | Deleted {entity} not in results | |
| D-03 | Deleted {entity} not found by ID | `GET /{entities}/<deleted-id>` | `{ENTITY}_NOT_FOUND` | |

### 5.2 Error Cases

| # | Scenario | Input | Expected Error Code | Status |
|---|----------|-------|---------------------|--------|
| D-10 | Invalid UUID | `DELETE /{entities}/not-uuid` | `INVALID_UUID` | |
| D-11 | Non-existent {entity} | `DELETE /{entities}/<non-existent>` | `{ENTITY}_NOT_FOUND` | |
| D-12 | {Entity} has active {related resources} | Delete {entity} with active {related} | `HAS_ACTIVE_{RELATED}` | |
| D-13 | Already deleted {entity} | `DELETE /{entities}/<already-deleted>` | `{ENTITY}_NOT_FOUND` | |

### 5.3 Edge Cases

| # | Scenario | Input | Expected | Status |
|---|----------|-------|----------|--------|
| D-20 | Delete {entity} whose {related} are all deleted | All {related} soft-deleted, then delete parent | 200 (should succeed) | |

---

## 6. Status Transitions

> Remove this section if the entity has no status lifecycle.

### 6.1 Activate (POST /{entities}/\<id\>/activate)

| # | Scenario | Current Status | Expected | Status |
|---|----------|---------------|----------|--------|
| ST-01 | Activate suspended {entity} | `suspended` | 200, status becomes `active` | |
| ST-02 | Activate already active {entity} | `active` | 200 (no-op) | |
| ST-03 | Invalid UUID | — | `INVALID_UUID` | |
| ST-04 | Non-existent {entity} | — | `{ENTITY}_NOT_FOUND` | |

### 6.2 Suspend (POST /{entities}/\<id\>/suspend)

| # | Scenario | Current Status | Expected | Status |
|---|----------|---------------|----------|--------|
| ST-10 | Suspend active {entity} | `active` | 200, status becomes `suspended` | |
| ST-11 | Suspend already suspended {entity} | `suspended` | 200 (no-op) | |
| ST-12 | Invalid UUID | — | `INVALID_UUID` | |
| ST-13 | Non-existent {entity} | — | `{ENTITY}_NOT_FOUND` | |

### 6.3 Cancel (POST /{entities}/\<id\>/cancel)

| # | Scenario | Current Status | Expected | Status |
|---|----------|---------------|----------|--------|
| ST-20 | Cancel active {entity} | `active` | 200, status becomes `cancelled` | |
| ST-21 | Cancel suspended {entity} | `suspended` | 200, status becomes `cancelled` | |
| ST-22 | Cancel already cancelled {entity} | `cancelled` | 200 (no-op) | |
| ST-23 | Invalid UUID | — | `INVALID_UUID` | |
| ST-24 | Non-existent {entity} | — | `{ENTITY}_NOT_FOUND` | |

### 6.4 Planned State Machine (Not Yet Implemented)

| # | Scenario | From | To | Expected | Status |
|---|----------|------|----|----------|--------|
| ST-30 | Reactivate cancelled {entity} | `cancelled` | `active` | `INVALID_STATE_TRANSITION` (blocked) | |
| ST-31 | Suspend cancelled {entity} | `cancelled` | `suspended` | `INVALID_STATE_TRANSITION` (blocked) | |

---

## 7. Error Response Format

### 7.1 Response Structure

| # | Scenario | Expected | Status |
|---|----------|----------|--------|
| E-01 | All error responses have `success: false` | `{ success: false, error: { code, message }, meta: { timestamp } }` | |
| E-02 | Error code is a string constant | `error.code` matches documented codes | |
| E-03 | Error message is human-readable | `error.message` is a descriptive string | |
| E-04 | Meta includes timestamp | `meta.timestamp` is ISO 8601 | |
| E-05 | Meta includes request_id on 500 errors | `meta.request_id` is UUID | |
| E-06 | No internal details in production | Stack traces, SQL, etc. not exposed | |
| E-07 | Success responses have `success: true` | `{ success: true, data: ..., meta: { timestamp } }` | |

### 7.2 HTTP Status Code Mapping

| # | Error Code | Expected HTTP Status | Status |
|---|------------|---------------------|--------|
| E-10 | `VALIDATION_ERROR` | 400 | |
| E-11 | `INVALID_UUID` | 400 | |
| E-12 | `{ENTITY}_NOT_FOUND` | 404 | |
| E-13 | `SLUG_ALREADY_EXISTS` | 409 | |
| E-14 | `{BUSINESS_RULE_ERROR}` | 422 | |
| E-15 | `INVALID_STATE_TRANSITION` | 422 | |
| E-16 | `INVALID_STATUS` | 422 | |
| E-17 | `INVALID_SEARCH_TERM` | 422 | |
| E-18 | `DATA_INTEGRITY_ERROR` | 500 | |
| E-19 | `DATABASE_OPERATIONAL_ERROR` | 500 | |
| E-20 | `INTERNAL_SERVER_ERROR` | 500 | |

---

## Appendix: Not Yet Implemented (Track for Future Tests)

These scenarios correspond to business rules documented as **not yet implemented**. Add tests when the features are built.

| Rule | Description | Scenarios to Add |
|------|-------------|------------------|
| S-3 | State transition enforcement | ST-30, ST-31 |
| S-4/S-5 | Cascade status changes | Add cascade scenarios |
| S-6 | Block mutations on cancelled {entities} | Add mutation-blocked scenarios |
| SEC-1 | Authentication required | All endpoints return 401 without valid JWT |
| SEC-2/3 | Permission checks | Endpoints return 403 without required permission |
| SEC-4 | RLS tenant context | Cross-tenant access should be blocked |
| {Rule ID} | {Description} | {Scenarios} |
