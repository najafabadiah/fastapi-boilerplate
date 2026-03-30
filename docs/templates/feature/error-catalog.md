# {Entity} Error Catalog

**Version:** 1.0
**Last Updated:** {date}

This document is the **source of truth** for frontend developers. Every error the {entity} API can return is listed here with its HTTP status, when it occurs, and the recommended frontend behavior.

---

## Table of Contents

1. [Error Response Format](#1-error-response-format)
2. [Validation Errors (400)](#2-validation-errors-400)
3. [Not Found Errors (404)](#3-not-found-errors-404)
4. [Conflict Errors (409)](#4-conflict-errors-409)
5. [Business Rule Errors (422)](#5-business-rule-errors-422)
6. [Server Errors (500)](#6-server-errors-500)
7. [Planned Errors (Not Yet Active)](#7-planned-errors-not-yet-active)
8. [Error Handling Matrix by Endpoint](#8-error-handling-matrix-by-endpoint)

---

## 1. Error Response Format

All errors follow this structure:

```json
{
  "success": false,
  "error": {
    "code": "ERROR_CODE",
    "message": "Human-readable description"
  },
  "meta": {
    "timestamp": "2026-01-01T00:00:00.000Z",
    "request_id": "uuid"
  }
}
```

In development mode, responses may include additional `details` and `debug` fields. **Never rely on these in production.**

---

## 2. Validation Errors (400)

### VALIDATION_ERROR

| Property | Value |
|----------|-------|
| **HTTP Status** | 400 |
| **Code** | `VALIDATION_ERROR` |
| **When** | Request body or query parameters fail Pydantic schema validation |
| **Triggers** | Missing required fields, wrong types, values outside allowed ranges, invalid formats |
| **Frontend Action** | Parse field-level errors from response. Highlight invalid fields in the form. Display per-field error messages. |
| **Prevention** | Mirror validation rules client-side (see field constraints below) |

**Field validation rules to mirror:**

| Field | Rule | Error Message Pattern |
|-------|------|-----------------------|
| `name` | Required, {min}-{max} chars | "Shorter than minimum length {min}" / "Longer than maximum length {max}" |
| `slug` | Required, {min}-{max} chars, regex `^[a-z0-9]+(?:-[a-z0-9]+)*$` | "Slug must be lowercase alphanumeric with hyphens only" |
| `{field}` | {Constraint} | "{Error message}" |
| `page` | Integer >= 1 | "Must be greater than or equal to 1" |
| `page_size` | Integer 1-100 | "Must be between 1 and 100" |
| `status` | One of: `active`, `suspended`, `cancelled` | "Must be one of: active, suspended, cancelled" |
| `sort_by` | One of: `name`, `slug`, `status`, `created_at`, `updated_at` | "Must be one of: ..." |
| `sort_order` | `asc` or `desc` | "Must be one of: asc, desc" |

---

### INVALID_UUID

| Property | Value |
|----------|-------|
| **HTTP Status** | 400 |
| **Code** | `INVALID_UUID` |
| **When** | Path parameter (`{entity}_id`) is not a valid UUID |
| **Message** | "Invalid {entity} ID format" |
| **Frontend Action** | This should never happen in normal usage. Log as a bug. Check that UUIDs from API responses are being passed correctly. |
| **Prevention** | Always use UUIDs returned from the API. Never construct UUIDs manually. |

---

### INVALID_SEARCH_TERM

| Property | Value |
|----------|-------|
| **HTTP Status** | 422 |
| **Code** | `INVALID_SEARCH_TERM` |
| **When** | Search term is less than 2 characters |
| **Message** | "Search term must be at least 2 characters" |
| **Frontend Action** | Show inline validation: "Enter at least 2 characters to search". Disable search button until minimum length is met. |
| **Prevention** | Enforce min-length on the search input before sending request. |

---

## 3. Not Found Errors (404)

### {ENTITY}_NOT_FOUND

| Property | Value |
|----------|-------|
| **HTTP Status** | 404 |
| **Code** | `{ENTITY}_NOT_FOUND` |
| **When** | {Entity} with given ID or slug does not exist (or was soft-deleted) |
| **Message** | "{Entity} with ID {id} not found" or "{Entity} with slug '{slug}' not found" |
| **Frontend Action** | Show a "not found" page or toast. If navigating from a list, the record may have been deleted — refresh the list. |
| **UX Suggestion** | If the user landed here via a deep link, show "This {entity} may have been deleted or you don't have access." |

---

> Add more 404 errors here if the entity has related resource lookups (e.g., PARENT_{ENTITY}_NOT_FOUND).

---

## 4. Conflict Errors (409)

### SLUG_ALREADY_EXISTS

| Property | Value |
|----------|-------|
| **HTTP Status** | 409 |
| **Code** | `SLUG_ALREADY_EXISTS` |
| **When** | Creating or updating a {entity} with a slug that already belongs to another {entity} |
| **Message** | "{Entity} slug '{slug}' already exists" |
| **Frontend Action** | Highlight the slug field with an error. Show "This slug is already taken. Try a different one." |
| **UX Suggestion** | Consider debounced slug availability checking as the user types. |

---

> Add more 409 errors here if the entity has other uniqueness constraints (e.g., DUPLICATE_SERIAL_NUMBER).

---

## 5. Business Rule Errors (422)

These indicate the request is valid but violates a business rule. The frontend should design flows that prevent these.

### {BUSINESS_RULE_VIOLATION}

| Property | Value |
|----------|-------|
| **HTTP Status** | 422 |
| **Code** | `{BUSINESS_RULE_VIOLATION}` |
| **When** | {Describe the condition that triggers this error} |
| **Message** | "{Exact message from code}" |
| **Frontend Action** | {What the UI should do — show error, refresh data, disable a button} |
| **Prevention** | {How to avoid this client-side} |

---

### HAS_ACTIVE_{RELATED_RESOURCES}

| Property | Value |
|----------|-------|
| **HTTP Status** | 422 |
| **Code** | `HAS_ACTIVE_{RELATED_RESOURCES}` |
| **When** | Attempting to delete a {entity} that has active {related resources} |
| **Message** | "Cannot delete {entity} with active {related resources}" |
| **Frontend Action** | Show a blocking dialog explaining that {related resources} must be removed first. |
| **UX Suggestion** | Pre-check for {related resources} before showing the delete confirmation dialog. |

---

## 6. Server Errors (500)

These are infrastructure failures. The frontend cannot prevent them.

### DATA_INTEGRITY_ERROR

| Property | Value |
|----------|-------|
| **HTTP Status** | 500 |
| **Code** | `DATA_INTEGRITY_ERROR` |
| **When** | Database constraint violation (unique index, foreign key, check constraint) |
| **Frontend Action** | Show generic error toast: "Something went wrong. Please try again." If it persists, suggest contacting support. |
| **Note** | Can occur as a race condition on slug uniqueness even if client-side check passed. Treat as retriable. |

---

### DATABASE_OPERATIONAL_ERROR

| Property | Value |
|----------|-------|
| **HTTP Status** | 500 |
| **Code** | `DATABASE_OPERATIONAL_ERROR` |
| **When** | Database connection failure, timeout, or operational issue |
| **Frontend Action** | Show error toast: "Service temporarily unavailable. Please try again in a moment." Implement retry with backoff. |

---

### INTERNAL_SERVER_ERROR

| Property | Value |
|----------|-------|
| **HTTP Status** | 500 |
| **Code** | `INTERNAL_SERVER_ERROR` |
| **When** | Any unhandled exception |
| **Frontend Action** | Show error toast: "An unexpected error occurred. Please try again." Log the `request_id` from the response for support tickets. |
| **UX Suggestion** | Include the `request_id` in any "Contact Support" flow so backend engineers can trace the issue. |

---

## 7. Planned Errors (Not Yet Active)

These error codes are defined but not yet thrown. They will become active as auth, permissions, and business rules are implemented.

| Code | HTTP | When It Will Be Active |
|------|------|------------------------|
| `UNAUTHORIZED` | 401 | When authentication middleware is added. Missing or invalid JWT. |
| `INSUFFICIENT_PERMISSIONS` | 403 | When permission checks are added. User lacks required permission. |
| `TENANT_ISOLATION_VIOLATION` | 403 | When RLS is activated. Cross-tenant access attempt. |
| `INVALID_STATE_TRANSITION` | 422 | When state machine is implemented. Invalid status change. |
| `RATE_LIMIT_EXCEEDED` | 429 | When rate limiting is added. Includes `retry_after` field. |
| `{FUTURE_ERROR_CODE}` | {status} | {When it will be active} |

### Frontend Preparation

Even though these aren't active yet, frontends should handle them now:

```typescript
switch (error.code) {
  case 'UNAUTHORIZED':
    redirectToLogin();
    break;

  case 'INSUFFICIENT_PERMISSIONS':
  case 'TENANT_ISOLATION_VIOLATION':
    showAccessDenied(error.message);
    break;

  case 'INVALID_STATE_TRANSITION':
    await refresh{Entity}(id);
    showToast(error.message, 'warning');
    break;

  case 'RATE_LIMIT_EXCEEDED':
    showRetryCountdown(error.retry_after);
    break;
}
```

---

## 8. Error Handling Matrix by Endpoint

Quick reference: which errors can each endpoint return?

<!--
Instructions: Fill in "x" for errors that apply to each endpoint.
Add/remove columns to match your actual endpoints.
-->

| Error Code | POST (create) | GET (by id) | GET (list) | PUT (update) | DELETE |
|------------|:---:|:---:|:---:|:---:|:---:|
| `VALIDATION_ERROR` | x | | x | x | |
| `INVALID_UUID` | | x | | x | x |
| `INVALID_SEARCH_TERM` | | | x | | |
| `{ENTITY}_NOT_FOUND` | | x | | x | x |
| `SLUG_ALREADY_EXISTS` | x | | | x | |
| `{BUSINESS_RULE_VIOLATION}` | x | | | | |
| `HAS_ACTIVE_{RELATED}` | | | | | x |
| `DATA_INTEGRITY_ERROR` | x | | | x | x |
| `INTERNAL_SERVER_ERROR` | x | x | x | x | x |
