# {Project Name} - API Design Specification

**Version:** 1.0
**Last Updated:** {date}
**Base URL:** `https://{your-domain}/api/v1`

---

## Table of Contents

1. [API Overview](#1-api-overview)
2. [Authentication & Authorization](#2-authentication--authorization)
3. [Standard Request/Response Format](#3-standard-requestresponse-format)
4. [Error Codes & Messages](#4-error-codes--messages)
5. [Pagination, Filtering & Sorting](#5-pagination-filtering--sorting)

---

## 1. API Overview

### 1.1 API Versioning

- **Version in URL:** `/api/v1/`
- **Current Version:** v1
- **Version Lifecycle:** Minimum 12 months support after deprecation notice

### 1.2 Content Type

- **Request:** `Content-Type: application/json`
- **Response:** `Content-Type: application/json`

### 1.3 Timestamp Format

- **ISO 8601:** `YYYY-MM-DDTHH:mm:ss.sss+00:00` (UTC)
- Example: `2025-10-18T14:30:00.000+00:00`

### 1.4 Character Encoding

- **UTF-8** for all requests and responses

---

## 2. Authentication & Authorization

### 2.1 Authentication Method

**JWT Bearer Token**

```http
Authorization: Bearer <jwt_token>
```

The token is validated on each request by extracting claims and verifying the user exists in the database. The auth provider (Firebase, Auth0, custom JWT, etc.) is configurable.

### 2.2 Organization Context

Multi-tenant requests require organization context:

```http
X-Organization-ID: <organization_uuid>
```

- **Required:** For all tenant-scoped endpoints
- **Optional:** For user profile endpoints
- **Validation:** User must be a member of the specified organization

### 2.3 Token Validation

1. Extract `Authorization` header
2. Verify JWT signature using configured secret or public key
3. Extract `user_id` from token claims
4. Verify user exists in database
5. If `X-Organization-ID` provided, verify user membership


---

## 3. Standard Request/Response Format

### 3.1 Success Response

```json
{
  "success": true,
  "data": {
    // Response payload
  },
  "meta": {
    "timestamp": "2025-10-18T14:30:00.000Z",
    "request_id": "req_abc123xyz"
  }
}
```

### 3.2 List Response (with pagination)

```json
{
  "success": true,
  "data": [
    // Array of resources
  ],
  "pagination": {
    "total": 150,
    "page": 1,
    "page_size": 20,
    "total_pages": 8,
    "has_next": true,
    "has_prev": false
  },
  "meta": {
    "timestamp": "2025-10-18T14:30:00.000Z",
    "request_id": "req_abc123xyz"
  }
}
```

### 3.3 Error Response

```json
{
  "success": false,
  "error": {
    "code": "VALIDATION_ERROR",
    "message": "Invalid request parameters",
    "details": [
      {
        "field": "email",
        "message": "Invalid email format"
      }
    ]
  },
  "meta": {
    "timestamp": "2025-10-18T14:30:00.000Z",
    "request_id": "req_abc123xyz"
  }
}
```

---

## 4. Error Codes & Messages

### 4.1 HTTP Status Codes

| Status Code | Meaning | Usage |
|-------------|---------|-------|
| **200** | OK | Successful GET, PUT, PATCH |
| **201** | Created | Successful POST (resource created) |
| **204** | No Content | Successful DELETE |
| **400** | Bad Request | Invalid request syntax or validation error |
| **401** | Unauthorized | Missing or invalid authentication token |
| **403** | Forbidden | Valid token but insufficient permissions |
| **404** | Not Found | Resource does not exist |
| **409** | Conflict | Resource conflict (duplicate, constraint violation) |
| **422** | Unprocessable Entity | Valid syntax but semantic/business rule error |
| **429** | Too Many Requests | Rate limit exceeded |
| **500** | Internal Server Error | Unexpected server error |
| **503** | Service Unavailable | Server overloaded or maintenance |

### 4.2 Application Error Codes

#### Authentication Errors (401)
```json
{ "code": "INVALID_TOKEN", "message": "Authentication token is invalid or expired" }
{ "code": "TOKEN_EXPIRED", "message": "Authentication token has expired" }
{ "code": "MISSING_TOKEN", "message": "Authentication token is required" }
```

#### Authorization Errors (403)
```json
{ "code": "INSUFFICIENT_PERMISSIONS", "message": "You do not have permission to perform this action" }
{ "code": "NOT_ORGANIZATION_MEMBER", "message": "You are not a member of this organization" }
{ "code": "ORGANIZATION_SUSPENDED", "message": "Organization account is suspended" }
```

#### Validation Errors (400)
```json
{
  "code": "VALIDATION_ERROR",
  "message": "Request validation failed",
  "details": [
    {"field": "email", "message": "Invalid email format"},
    {"field": "name", "message": "Name is required"}
  ]
}
```
```json
{
  "code": "INVALID_PARAMETER",
  "message": "Invalid parameter value",
  "details": [{"parameter": "page", "message": "Page must be a positive integer"}]
}
```

#### Resource Errors (404)
```json
{
  "code": "RESOURCE_NOT_FOUND",
  "message": "The requested resource was not found",
  "details": [{"resource": "organization", "id": "org-123"}]
}
```

#### Conflict Errors (409)
```json
{
  "code": "RESOURCE_ALREADY_EXISTS",
  "message": "A resource with this identifier already exists",
  "details": [{"field": "email", "value": "user@example.com"}]
}
```

#### Business Logic Errors (422)
```json
{
  "code": "INVALID_STATE_TRANSITION",
  "message": "Cannot transition from current state to requested state",
  "details": [{"current_state": "suspended", "requested_state": "active"}]
}
```

#### Rate Limiting (429)
```json
{
  "code": "RATE_LIMIT_EXCEEDED",
  "message": "Rate limit exceeded. Please retry after the specified time.",
  "details": [{"limit": 100, "window": "1 minute", "retry_after": 45}]
}
```

#### Server Errors (500)
```json
{
  "code": "INTERNAL_SERVER_ERROR",
  "message": "An unexpected error occurred. Please try again later."
}
```

### 4.3 Environment-Specific Error Message Configuration

Error responses must be adjusted based on environment to balance security and developer experience.

#### Production Environment

**Security-First Approach:**
- Hide sensitive details that could expose system internals
- Generic error messages for authorization failures
- No stack traces or internal error details
- No database column names or query details
- No file paths or internal system information

```json
{
  "success": false,
  "error": {
    "code": "INSUFFICIENT_PERMISSIONS",
    "message": "You do not have permission to perform this action"
  },
  "meta": { "timestamp": "...", "request_id": "..." }
}
```

#### Development / Staging Environment

**Developer-Friendly Approach:**
- Include detailed error information for debugging
- Show required vs actual permissions
- Include validation field names and constraints

```json
{
  "success": false,
  "error": {
    "code": "INSUFFICIENT_PERMISSIONS",
    "message": "You do not have permission to perform this action",
    "details": [
      {
        "required_permission": "organization:update:own",
        "user_permissions": ["organization:read:own"],
        "user_role": "Viewer",
        "organization_id": "org_abc123"
      }
    ],
    "debug": {
      "endpoint": "/api/v1/organizations/org-001",
      "user_id": "user_xyz789"
    }
  },
  "meta": { "timestamp": "...", "request_id": "..." }
}
```

#### Error Message Configuration Table

| Error Type | Production Message | Development Message | Include Details |
|------------|-------------------|---------------------|-----------------|
| `INSUFFICIENT_PERMISSIONS` | Generic permission error | Required vs actual permissions | Dev only |
| `VALIDATION_ERROR` | Field-level validation errors | Same + constraint details | Both |
| `RESOURCE_NOT_FOUND` | Generic "not found" | Resource type + ID | Both |
| `INTERNAL_SERVER_ERROR` | Generic server error | Error type (no stack trace in response) | Dev only |
| `DATABASE_ERROR` | Generic server error | Query type (no SQL in response) | Dev only |

#### Specific Error Handling Rules

1. **`INSUFFICIENT_PERMISSIONS`** — Production: generic message. Dev: include `required_permission`, `user_permissions`, `user_role`.
2. **`VALIDATION_ERROR`** — Both environments: show field names and basic messages (safe to expose).
3. **Database errors** — Production: generic 500. Dev: log query type and constraint (never raw SQL in response).
4. **`RESOURCE_NOT_FOUND`** — Production: generic. Dev: include resource type and ID.
5. **`INTERNAL_SERVER_ERROR`** — Production: generic. Dev: log exception type (never include in response).

---

## 5. Pagination, Filtering & Sorting

### 5.1 Pagination Parameters

**Query Parameters:**
- `page` (integer, default: 1): Page number, 1-indexed
- `page_size` (integer, default: 20, max: 100): Items per page

```http
GET /api/v1/{entities}?page=2&page_size=50
```

### 5.2 Filtering

**Query Parameters:**
- `filter[{field}]={value}`: Filter by field value
- Multiple filters use AND logic

```http
GET /api/v1/{entities}?filter[status]=active&filter[type]=customer
```

### 5.3 Sorting

**Query Parameters:**
- `sort={field}`: Sort ascending
- `sort=-{field}`: Sort descending (prefix with `-`)
- Multiple fields: `sort=field1,-field2`

```http
GET /api/v1/{entities}?sort=-created_at,name
```

### 5.4 Field Selection (Sparse Fieldsets) *(nice-to-have)*

**Query Parameters:**
- `fields={field1,field2}`: Return only specified fields

```http
GET /api/v1/{entities}?fields=id,name,status
```

### 5.5 Search *(nice-to-have)*

**Query Parameters:**
- `search={query}`: Full-text search across relevant fields (minimum 2 characters)

```http
GET /api/v1/{entities}?search=acme
```
