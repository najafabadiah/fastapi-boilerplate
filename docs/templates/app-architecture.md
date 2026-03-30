# {Project Name} - Application Architecture

**Version:** 1.0
**Last Updated:** {date}
**Architecture Type:** {Architecture Type}

---

## Table of Contents

1. [Architecture Overview](#1-architecture-overview)
2. [Architecture Decision Records](#2-architecture-decision-records)
3. [System Architecture](#3-system-architecture)
4. [Application Layers](#4-application-layers)
5. [Core Design Patterns](#5-core-design-patterns)
6. [Code Structure](#6-code-structure)
7. [Module Descriptions](#7-module-descriptions)
8. [Data Flow](#8-data-flow)
9. [Security Architecture](#9-security-architecture)
10. [Scalability Strategy](#10-scalability-strategy)

---

## 1. Architecture Overview

### 1.1 Chosen Architecture: **{Architecture Type}**

{Short description of the architecture and the core reasoning behind the choice.}

### 1.2 Why This Architecture?

#### ✅ **Benefits**

1. **{Benefit 1}**
   - {Detail}

2. **{Benefit 2}**
   - {Detail}

#### ⚠️ **Trade-offs**

- **{Trade-off 1}**: {Explanation}
- **{Trade-off 2}**: {Explanation}

---

## 2. Architecture Decision Records

### ADR-001: {Architecture Decision Title}

**Status:** Accepted | Deprecated | Superseded

**Context:**
- {Context point 1}
- {Context point 2}

**Decision:**
{What was decided and why.}

**Consequences:**
- ✅ {Positive consequence}
- ⚠️ {Risk or trade-off}

---

### ADR-002: {Next Decision Title}

**Status:** Accepted

**Context:**
- {Context}

**Decision:**
{Decision description.}

**Consequences:**
- ✅ {Positive}
- ⚠️ {Trade-off}

---

## 3. System Architecture

### 3.1 High-Level Diagram

```
{ASCII or text diagram of system components}

Example:
┌─────────────────────────────────────────────────────┐
│                    API Gateway / LB                 │
└─────────────────┬───────────────────────────────────┘
                  │
┌─────────────────▼───────────────────────────────────┐
│              FastAPI Application                    │
│  ┌──────────┐  ┌──────────┐  ┌──────────────────┐  │
│  │  Routes  │→ │  Ctrl    │→ │    Services      │  │
│  └──────────┘  └──────────┘  └────────┬─────────┘  │
│                                       │             │
│                              ┌────────▼─────────┐  │
│                              │   Repositories   │  │
│                              └────────┬─────────┘  │
└───────────────────────────────────────┼────────────┘
                                        │
                  ┌─────────────────────▼──────────┐
                  │         PostgreSQL              │
                  └────────────────────────────────┘
```

### 3.2 External Integrations

| Service | Purpose | Protocol |
|---------|---------|----------|
| {Service} | {Purpose} | {REST/gRPC/SDK} |

---

## 4. Application Layers

### Layer Flow (Top to Bottom)

```
Route → Controller → Service → Repository → Database
  ↓         ↓           ↓           ↓
HTTP    Orchestrate  Atomic    Data Access
        Workflows    Business
                     Logic
```

### Layer Input/Output Reference

| Layer | Input | Output | Notes |
|-------|-------|--------|-------|
| **Route** | HTTP Request (JSON) | HTTP Response (JSON) | Thin layer, delegates to controller |
| **Schema** | dict (from request body) | dict (validated) | Pydantic v2 validation |
| **Controller** | dict (from schema) | dict (for response) | Creates DTOs, manages UoW transactions |
| **DTO** | dict (validated data) | Type-safe object | Used between controller ↔ service |
| **Service** | DTO or primitive types | Model or primitive | Business logic, uses UoW repositories |
| **Repository** | Model or UUID | Model or list[Model] | Database operations, part of UoW |
| **Model** | - | - | ORM entity (SQLAlchemy async) |

---

## 5. Core Design Patterns

### 5.1 Unit of Work (UoW) Pattern

The UoW owns a SAVEPOINT and is the **sole commit authority**. Services and repositories never commit.

```
Controller opens UoW (SAVEPOINT)
  → Service performs business logic
    → Repository flushes (validates constraints, populates IDs)
  → Service returns result (no commit)
→ UoW auto-commits SAVEPOINT on context exit
→ Controller serializes outside async with block
```

### 5.2 Repository Pattern

- Interface defined in `repositories/interfaces/`
- Implementation in `repositories/implementations/{backend}/`
- Enables backend swapping (PostgreSQL → MongoDB → Mock)

### 5.3 Dependency Injection

FastAPI `Depends()` system. Dependencies configured in `app/dependencies.py`.
Same UoW instance shared per-request across controller and service.

### 5.4 Domain Exception Pipeline

```
Service raises domain exception
    → Global error handler catches it
    → Maps to API error (HTTP status + error code)
    → Returns structured JSON response
```

| Domain Exception | HTTP Status |
|-----------------|-------------|
| `ResourceNotFoundError` | 404 |
| `ResourceAlreadyExistsError` | 409 |
| `BusinessRuleViolationError` | 422 |
| `InvalidStateTransitionError` | 422 |
| `InsufficientPermissionsError` | 403 |

---

## 6. Code Structure

```
app/
├── api/
│   ├── controllers/        # Workflow orchestration
│   ├── middleware/         # Request/response middleware
│   ├── routes/             # HTTP endpoints
│   ├── schemas/            # Pydantic request/response models
│   ├── error_handlers.py   # Domain exception → HTTP mapping
│   └── errors.py           # API error classes
├── domain/
│   ├── dtos/               # Data Transfer Objects
│   ├── enums/              # Domain enumerations
│   ├── exceptions.py       # Domain exception hierarchy
│   └── value_objects/      # Immutable domain concepts
├── models/                 # SQLAlchemy ORM models
├── repositories/
│   ├── interfaces/         # Abstract repository contracts
│   └── implementations/    # Concrete implementations
│       └── postgresql/
├── services/               # Business logic
├── uow/                    # Unit of Work pattern
│   ├── interfaces/
│   └── implementations/
└── utils/                  # Shared utilities (logging, etc.)
```

---

## 7. Module Descriptions

| Module | Responsibility | Key Files |
|--------|---------------|-----------|
| `api/routes/` | HTTP boundary — thin, delegates to controller | `{entity}.py` |
| `api/controllers/` | Workflow orchestration, UoW management | `{entity}_controller.py` |
| `api/schemas/` | Pydantic validation for request/response | `{entity}_schema.py` |
| `services/` | Atomic business logic, domain rules | `{entity}_service.py` |
| `repositories/` | Database queries, ORM operations | `{entity}_repository.py` |
| `domain/dtos/` | Type-safe data transfer between layers | `{entity}_dto.py` |
| `domain/exceptions.py` | Domain exception hierarchy | — |
| `models/` | SQLAlchemy table definitions | `{entity}.py` |
| `uow/` | Transaction management, repository registry | `unit_of_work.py` |

---

## 8. Data Flow

### 8.1 Read Operation (GET)

```
1. Client → HTTP GET /api/v1/{entities}/{id}
2. Route validates path/query params (Pydantic)
3. Route calls controller.get_{entity}(id)
4. Controller opens UoW (read-only, no SAVEPOINT needed)
5. Controller calls service.get_{entity}(id)
6. Service calls repository.find_by_id(id)
7. Repository executes SELECT query → returns Model
8. Service returns Model (or raises ResourceNotFoundError)
9. Controller serializes Model with Pydantic ResponseSchema
10. Route returns JSON response
```

### 8.2 Write Operation (POST/PUT/DELETE)

```
1. Client → HTTP POST /api/v1/{entities}
2. Route validates request body (Pydantic Schema)
3. Route calls controller.create_{entity}(data.model_dump())
4. Controller creates DTO.from_dict(validated_data)
5. Controller opens UoW transaction (async with self.uow:)
6. Controller calls service.create_{entity}(dto)
7. Service validates business rules → raises domain exceptions if violated
8. Service calls repository.create(model) → repository.flush()
9. Service returns Model (no commit)
10. UoW auto-commits SAVEPOINT on context exit
11. Controller serializes Model outside async with block
12. Route returns JSON response
```

---

## 9. Security Architecture

### 9.1 Authentication

- {Authentication method: e.g., Firebase JWT, OAuth2, API keys}
- Token validated on every request via middleware

### 9.2 Authorization

- Permission checks at **route level** (decorator) and **service level** (explicit)
- Permission scope: `{resource}:{action}:{scope}` (e.g., `user:read:own`)

### 9.3 Multi-Tenancy

- {Tenant isolation strategy: e.g., Row-Level Security, schema-per-tenant}
- RLS context set before every database operation
- Tenant ID sourced from `{header/JWT claim}`

### 9.4 Input Validation

- All inputs validated by Pydantic schemas at route boundary
- ORM/parameterized queries only — no string concatenation in SQL
- Sensitive data masked in logs

---

## 10. Scalability Strategy

### Phase 1: Single Server (0–{N} users)

- Single application process
- Single database instance
- {Optional caching}

### Phase 2: Horizontal Scaling ({N}–{M} users)

- Multiple workers behind load balancer
- Database read replicas
- Redis for session/cache state

### Phase 3: High Scale ({M}+ users)

- Auto-scaling worker fleet
- Connection pooler (PgBouncer)
- Background job queue (Celery/ARQ)
- Consider database sharding

### Performance Targets

| Endpoint Type | P50 | P95 | P99 |
|---------------|-----|-----|-----|
| Simple GET (cached) | < 20ms | < 50ms | < 100ms |
| Simple GET (DB) | < 50ms | < 150ms | < 300ms |
| List with pagination | < 100ms | < 300ms | < 500ms |
| Write operation | < 100ms | < 300ms | < 500ms |
| Complex workflow | < 200ms | < 500ms | < 1000ms |
