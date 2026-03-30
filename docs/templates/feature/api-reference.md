# {Entity} API Reference

**Version:** 1.0
**Last Updated:** {date}
**Base URL:** `/api/v1`

---

## Table of Contents

1. [Endpoints Overview](#1-endpoints-overview)
2. [{Entity} CRUD](#2-{entity}-crud)
3. [{Entity} Status](#3-{entity}-status)  ← Remove if no status transitions
4. [Query Parameters](#4-query-parameters)
5. [Response Formats](#5-response-formats)

---

## 1. Endpoints Overview

| Method | Endpoint | Description |
|--------|----------|-------------|
| `GET` | `/{entities}` | List {entities} (paginated, filterable) |
| `POST` | `/{entities}` | Create a new {entity} |
| `GET` | `/{entities}/<id>` | Get {entity} by UUID |
| `PUT` | `/{entities}/<id>` | Update {entity} |
| `DELETE` | `/{entities}/<id>` | Soft-delete {entity} |
| `POST` | `/{entities}/<id>/activate` | Activate {entity} |  ← Include only if applicable
| `POST` | `/{entities}/<id>/suspend` | Suspend {entity} |   ← Include only if applicable

---

## 2. {Entity} CRUD

### POST /{entities}

Create a new {entity}.

**Request Body:**

| Field | Type | Required | Constraints |
|-------|------|----------|-------------|
| `name` | string | yes | {min}-{max} characters |
| `slug` | string | yes | {min}-{max} chars, pattern: `^[a-z0-9]+(?:-[a-z0-9]+)*$` |
| `{field}` | {type} | {yes/no/conditional} | {Constraints} |
| `metadata` | object | no | Arbitrary JSON |

**Success Response:** `201 Created`

```json
{
  "success": true,
  "data": { /* {Entity}Response */ },
  "meta": { "timestamp": "2026-01-01T00:00:00.000Z" }
}
```

**Possible Errors:** `VALIDATION_ERROR`, `SLUG_ALREADY_EXISTS`, `{OTHER_ERROR_CODES}`

---

### GET /{entities}/\<id\>

Get {entity} by UUID.

**Path Parameters:**

| Param | Type | Description |
|-------|------|-------------|
| `id` | UUID | {Entity} UUID |

**Success Response:** `200 OK`

**Possible Errors:** `INVALID_UUID`, `{ENTITY}_NOT_FOUND`

---

### GET /{entities}

List {entities} with pagination and filtering.

**Query Parameters:** See [Section 4](#4-query-parameters).

**Success Response:** `200 OK` with pagination envelope (see [Section 5](#5-response-formats)).

**Possible Errors:** `VALIDATION_ERROR`, `INVALID_{ENTITY}_TYPE`, `INVALID_STATUS`, `INVALID_SEARCH_TERM`

---

### PUT /{entities}/\<id\>

Update a {entity}.

**Request Body:**

| Field | Type | Required | Constraints |
|-------|------|----------|-------------|
| `name` | string | no | {min}-{max} characters |
| `slug` | string | no | Same constraints as create |
| `{field}` | {type} | no | {Constraints} |
| `metadata` | object | no | Arbitrary JSON |

**Success Response:** `200 OK`

**Possible Errors:** `INVALID_UUID`, `VALIDATION_ERROR`, `{ENTITY}_NOT_FOUND`, `SLUG_ALREADY_EXISTS`

---

### DELETE /{entities}/\<id\>

Soft-delete a {entity} (sets `deleted_at` timestamp).

**Success Response:** `200 OK`

```json
{
  "success": true,
  "data": {
    "message": "{Entity} deleted successfully",
    "{entity}_id": "...",
    "deleted_at": "2026-01-01T00:00:00.000Z"
  },
  "meta": { "timestamp": "..." }
}
```

**Possible Errors:** `INVALID_UUID`, `{ENTITY}_NOT_FOUND`, `HAS_ACTIVE_{CHILDREN}`

---

## 3. {Entity} Status

> Remove this section if the entity has no status lifecycle.

### POST /{entities}/\<id\>/activate

Set {entity} status to `active`.

**Success Response:** `200 OK` with updated {entity}.

**Possible Errors:** `INVALID_UUID`, `{ENTITY}_NOT_FOUND`

---

### POST /{entities}/\<id\>/suspend

Set {entity} status to `suspended`.

**Success Response:** `200 OK` with updated {entity}.

**Possible Errors:** `INVALID_UUID`, `{ENTITY}_NOT_FOUND`

---

### POST /{entities}/\<id\>/cancel

Set {entity} status to `cancelled`.

**Success Response:** `200 OK` with updated {entity}.

**Possible Errors:** `INVALID_UUID`, `{ENTITY}_NOT_FOUND`

---

## 4. Query Parameters

Used by `GET /{entities}` and similar list endpoints.

| Parameter | Type | Default | Constraints |
|-----------|------|---------|-------------|
| `page` | int | `1` | min: 1 |
| `page_size` | int | `20` | min: 1, max: 100 |
| `status` | string | — | `active`, `suspended`, `cancelled` |
| `search` | string | — | Min 2 characters |
| `sort_by` | string | — | `name`, `slug`, `status`, `created_at`, `updated_at` |
| `sort_order` | string | `asc` | `asc`, `desc` |
| `{entity_specific_filter}` | {type} | — | {Constraints} |

---

## 5. Response Formats

### Single Resource

```json
{
  "success": true,
  "data": {
    "id": "uuid",
    "name": "{Entity} Name",
    "slug": "{entity}-slug",
    "status": "active",
    "{field}": "{value}",
    "created_at": "2026-01-01T00:00:00.000Z",
    "updated_at": "2026-01-01T00:00:00.000Z"
  },
  "meta": { "timestamp": "2026-01-01T00:00:00.000Z" }
}
```

### Paginated List

```json
{
  "success": true,
  "data": [ /* {Entity}Response[] */ ],
  "pagination": {
    "total": 150,
    "page": 1,
    "page_size": 20,
    "total_pages": 8,
    "has_next": true,
    "has_prev": false
  },
  "meta": { "timestamp": "..." }
}
```

### Error Response

```json
{
  "success": false,
  "error": {
    "code": "{ERROR_CODE}",
    "message": "Human-readable error description"
  },
  "meta": {
    "timestamp": "2026-01-01T00:00:00.000Z",
    "request_id": "uuid"
  }
}
```
