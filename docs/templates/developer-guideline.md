# Developer Guidelines - {Project Name}

**Quick Reference for Implementation**

---

## 1. Development Environment Setup

### Virtual Environment & Dependencies

```bash
# Create virtual environment
py -3.12 -m venv .venv           # Windows
python3.12 -m venv .venv         # Linux/Mac

# Activate
.venv\Scripts\activate           # Windows
source .venv/bin/activate        # Linux/Mac

# Install dependencies
pip install -r requirements.txt
pip install -r requirements-dev.txt
```

### Environment Configuration

Create `.env` file in project root:
```bash
ENVIRONMENT=development
DATABASE_URL=postgresql+asyncpg://user:pass@localhost:5432/{db_name}
REDIS_URL=redis://localhost:6379/0
SECRET_KEY=your-secret-key-here
```

### Running the Application

```bash
# Database migrations
alembic upgrade head

# Run API server
python run.py

# Run tests
pytest tests/unit/
pytest tests/integration/
```

---

## 2. Architecture Quick Reference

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

**Data Flow (UoW Transaction Pattern):**

All mutations use the UoW pattern. The UoW owns a SAVEPOINT and is the sole commit authority:

```
1. Route receives JSON → passes to Controller
2. Controller validates with Pydantic Schema → gets dict
3. Controller creates DTO.from_dict(validated_dict) → gets type-safe DTO
4. Controller opens UoW transaction: async with self.uow: (creates SAVEPOINT)
5. Controller calls await Service.method(dto) → validates and mutates
6. Service calls await Repository.method(model) → Repository.flush()
7. Service returns (never commits)
8. UoW auto-commits SAVEPOINT on context exit
9. Controller serializes Model with Pydantic ResponseSchema (outside async with block)
10. Route returns dict as JSON response
```

### Layer Responsibilities Summary

| Layer | Purpose | Location | Contains |
|-------|---------|----------|----------|
| **Route** | HTTP boundary | `api/routes/` | Request parsing, response serialization |
| **Schema** | Request/response validation | `api/schemas/` | Pydantic schemas, format validation |
| **DTO** | Type-safe data transfer | `domain/dtos/` | Dataclasses for layer communication |
| **Controller** | Workflow orchestration | `api/controllers/` | Multi-service coordination, business logging |
| **Service** | Business logic | `services/` | Atomic operations, permissions, cache |
| **Repository** | Data access | `repositories/` | Database queries, ORM operations |
| **Domain** | Core concepts | `domain/` | DTOs, value objects, enums, factories |
| **Model** | Database entities | `models/` | ORM models, table definitions |

---

## 3. Naming Conventions

### Files & Directories

```
snake_case for files:       entity_service.py, alert_repository.py
PascalCase for classes:     EntityService, AlertRepository
lowercase for packages:     app/services/, app/api/routes/
```

### Python Code

```python
# Classes: PascalCase
class EntityService:
class AlertRepository:

# Functions/methods: snake_case
def create_entity():
def get_entity_by_id():

# Constants: UPPER_SNAKE_CASE
MAX_ENTITIES = 50
DEFAULT_PAGE_SIZE = 20

# Private methods: _leading_underscore
def _validate_internal():

# Variables: snake_case
entity_id = "entity-001"
```

### Database Conventions

```sql
-- Tables: plural snake_case
users, organizations, audit_logs

-- Columns: snake_case
entity_id, organization_id, created_at

-- Indexes: {table}_{column(s)}_{type}_idx
users_email_unique_idx

-- Foreign keys: {table}_{referenced_table}_fkey
users_organization_id_organizations_fkey
```

### API Conventions

```
Routes:                     /api/v1/users, /api/v1/organizations/{id}
Query params:               ?page=1&filter[status]=active&sort=-created_at
Headers:                    X-Organization-ID, Authorization
Response keys:              snake_case: { "entity_id": "...", "created_at": "..." }
```

---

## 4. Documentation Standards - Google-Style Docstrings

### Where to Add Docstrings

| Layer | Required? | What to Document |
|-------|-----------|------------------|
| **Services** | ✅ YES | All public methods |
| **Repositories** | ✅ YES | All public methods, especially custom queries |
| **Controllers** | ✅ YES | All public methods |
| **Factories** | ✅ YES | All factory methods |
| **Domain Objects** | ✅ YES | Classes and complex methods |
| **Routes** | ✅ YES | Brief description only (1-2 lines) |
| **Utilities** | ✅ YES | All public functions |
| **Private methods** | ⚠️ OPTIONAL | Only if complex or non-obvious |
| **Models** | ✅ YES | Class docstring describing entity |

### Google-Style Docstring Format

```python
def method_name(param1: type, param2: type) -> return_type:
    """
    Brief one-line summary (imperative mood: "Create", "Update", "Get").

    Extended description if needed. Explain the "why" and business context,
    not just the "what". Include business rules, side effects, and important
    behaviors.

    Args:
        param1: Description of param1 (no type, it's in signature)
        param2: Description of param2 (no type, it's in signature)

    Returns:
        Description of return value (no type, it's in signature)

    Raises:
        ExceptionType: When this exception is raised
        AnotherException: When this exception is raised
    """
```

### Key Docstring Rules

✅ **DO:**
- Write brief one-line summary in imperative mood ("Get entity", not "Gets entity")
- Focus on "why" and business context, not just "what"
- Document all parameters in `Args` section (without types)
- Document return value in `Returns` section (without type)
- Document exceptions in `Raises` section
- Use American English spelling
- Keep descriptions concise but clear

❌ **DON'T:**
- Repeat type information (use type hints instead)
- Repeat default values (shown in signature)
- Document obvious behavior
- Use passive voice ("Entity is retrieved" → "Get entity")
- Write novels (keep it practical)

---

## 5. Adding a New Feature - Step-by-Step

#### Step 1: Define Domain Objects (if needed)

```python
# app/domain/value_objects/{concept}.py
@dataclass(frozen=True)
class ConceptValue:
    field: str
    other_field: datetime
```

#### Step 2: Update Database Model

```python
# app/models/{entity}.py
class EntityModel(BaseModel):
    new_column = Column(String(100), nullable=True)
```

#### Step 3: Create Migration

```bash
alembic revision --autogenerate -m "add field to {entity}"
alembic upgrade head
```

#### Step 4: Create DTOs (for operations with 3+ fields)

```python
# app/domain/dtos/{entity}_dto.py
@dataclass
class CreateEntityDTO:
    """DTO for creating an entity."""
    name: str
    slug: str
    entity_type: str
    parent_id: UUID | None = None

    @classmethod
    def from_dict(cls, data: dict) -> "CreateEntityDTO":
        """Create DTO from validated schema data."""
        return cls(
            name=data["name"],
            slug=data["slug"],
            entity_type=data["entity_type"],
            parent_id=data.get("parent_id"),
        )

@dataclass
class UpdateEntityDTO:
    """DTO for updating an entity (all fields optional)."""
    name: str | None = None
    status: str | None = None

    @classmethod
    def from_dict(cls, data: dict) -> "UpdateEntityDTO":
        """Create DTO from validated schema data."""
        return cls(
            name=data.get("name"),
            status=data.get("status"),
        )
```

**Don't create DTOs for:**
- Simple operations (1-2 parameters)
- Internal service-to-service calls
- Repository filter dicts (already flexible)

#### Step 5: Create Repository Method

```python
# app/repositories/implementations/postgresql/{entity}_repository.py
class EntityRepositoryPostgreSQL(IEntityRepository):
    async def find_by_slug(self, slug: str) -> Optional[Entity]:
        result = await self._session.execute(
            select(EntityModel).where(EntityModel.slug == slug)
        )
        return result.scalars().first()
```

#### Step 6: Create Service Method (Atomic)

```python
# app/services/{entity}_service.py
class EntityService:
    async def create_entity(self, dto: CreateEntityDTO) -> Entity:
        """
        Create a new entity.

        Args:
            dto: DTO containing entity creation data

        Returns:
            Created entity with generated ID and timestamps

        Raises:
            ResourceAlreadyExistsError: Slug already exists
            BusinessRuleViolationError: Business rule violated
        """
        existing = await self.uow.entities.find_by_slug(dto.slug)
        if existing:
            raise ResourceAlreadyExistsError(
                f"Entity with slug '{dto.slug}' already exists",
                code="SLUG_ALREADY_EXISTS",
                resource_type="Entity",
                identifier=dto.slug,
            )
        entity = Entity(**dto.__dict__)
        return await self.uow.entities.create(entity)
```

#### Step 7: Create Controller (Orchestration)

```python
# app/api/controllers/{entity}_controller.py
class EntityController:
    async def create_entity(self, data: dict[str, Any]) -> dict:
        """Orchestrate entity creation workflow."""
        entity_dto = CreateEntityDTO.from_dict(data)

        logger.info("entity_creation_started", slug=entity_dto.slug, action="entity.create")

        async with self.uow:
            entity = await self.entity_service.create_entity(entity_dto)

        logger.info("entity_created", entity_id=str(entity.id), action="entity.create")

        return {
            'success': True,
            'data': EntityResponse.model_validate(entity).model_dump(mode="json")
        }
        # Note: Domain exceptions propagate automatically — no try/except needed.
```

#### Step 8: Create Route

```python
# app/api/routes/{entities}.py
@router.post('', status_code=201)
async def create_entity(
    data: CreateEntityRequest,
    controller: EntityController = Depends(get_entity_controller),
) -> dict:
    """
    Create a new entity.

    Returns the created entity with generated ID and timestamps.
    """
    return await controller.create_entity(data.model_dump())
```

#### Step 9: Create Schema (Request/Response)

```python
# app/api/schemas/{entity}_schema.py
class CreateEntityRequest(BaseModel):
    name: str = Field(min_length=3, max_length=200)
    slug: str = Field(min_length=3, max_length=100, pattern=r'^[a-z0-9]+(?:-[a-z0-9]+)*$')
    entity_type: Literal['type_a', 'type_b']

class EntityResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    name: str
    slug: str
    entity_type: str
    created_at: datetime
    updated_at: datetime
```

#### Step 10: Write Tests

```python
# tests/unit/services/test_{entity}_service.py
async def test_create_entity_success(mock_uow):
    """Test successful entity creation."""
    # Arrange
    mock_uow.entities.find_by_slug.return_value = None
    mock_uow.entities.create.return_value = EntityFactory.build()
    service = EntityService(uow=mock_uow)

    # Act
    result = await service.create_entity(CreateEntityDTO(name="Test", slug="test", entity_type="type_a"))

    # Assert
    assert result.slug == "test"
    mock_uow.entities.create.assert_called_once()
```

---

## 6. Testing Requirements

### Test Coverage Checklist

✅ **Unit Tests** (`tests/unit/`):
- All service methods (business logic)
- Repository custom queries
- Domain factories and value objects
- Value object validations

✅ **Integration Tests** (`tests/integration/`):
- API endpoints (full request/response cycle)
- Database operations with real DB

✅ **Test Structure**:
```python
async def test_{method_name}_{scenario}():
    """Test description in plain English."""
    # Arrange: Setup test data
    entity = EntityFactory.create(status="active")

    # Act: Execute the operation
    result = await service.create_entity(dto)

    # Assert: Verify outcome
    assert result.status == "active"
    assert result.slug == dto.slug
```

### Running Tests

```bash
# All unit tests
pytest tests/unit/

# Specific test file
pytest tests/unit/services/test_{entity}_service.py

# With coverage
pytest --cov=app tests/

# Verbose output
pytest -v
```

---

## 7. Common Patterns

### Error Handling Pattern

Services raise **domain exceptions** from `app/domain/exceptions.py`. The global error handler
(`app/api/error_handlers.py`) automatically maps domain exceptions to HTTP responses — controllers
do **not** catch or transform exceptions manually.

**Domain exception → HTTP status mapping:**

| Domain Exception | HTTP Status | API Error |
|-----------------|-------------|-----------|
| `ResourceNotFoundError` | 404 | `NotFoundError` |
| `ResourceAlreadyExistsError` | 409 | `ConflictError` |
| `BusinessRuleViolationError` | 422 | `UnprocessableEntityError` |
| `InvalidStateTransitionError` | 422 | `UnprocessableEntityError` |
| `InsufficientPermissionsError` | 403 | `ForbiddenError` |

**Key rules:**
- Services import from `app.domain.exceptions`, **never** from `app.api.errors`
- Controllers do **not** catch domain exceptions — the global error handler does
- Each domain exception includes a `code=` string that the frontend matches on
- `ResourceNotFoundError` requires `resource_type` and `resource_id`
- `BusinessRuleViolationError` requires `rule_name`
- `ResourceAlreadyExistsError` requires `resource_type` and `identifier`

### Unit of Work Transaction Pattern

| Layer | Responsibility |
|-------|---------------|
| **Repository** | `flush()` only — validates constraints, populates IDs |
| **Service** | Never commits — performs business logic, returns results |
| **Controller** | Wraps mutations in `async with self.uow:`, serializes outside the block |
| **UoW** | Owns SAVEPOINT, auto-commits on exit, auto-rollbacks on exceptions |

### Pagination Pattern

```python
# Repository (async SQLAlchemy 2.0 style)
async def find_all(self, page: int = 1, page_size: int = 20, filters: dict = None):
    query = select(EntityModel)
    if filters and 'status' in filters:
        query = query.where(EntityModel.status.in_(filters['status']))
    offset = (page - 1) * page_size
    result = await self._session.execute(query.offset(offset).limit(page_size))
    results = result.scalars().all()
    total = await self._session.scalar(select(func.count(EntityModel.id)))
    return results, total
```

Response format:
```json
{
    "success": true,
    "data": [...],
    "pagination": {
        "page": 1,
        "page_size": 20,
        "total": 150,
        "total_pages": 8,
        "has_next": true,
        "has_prev": false
    }
}
```

---

## 8. Logging Guidelines

### Log Levels

| Level | When to Use |
|-------|-------------|
| `DEBUG` | SQL queries, cache operations (dev only) |
| `INFO` | Normal operations (request completed, entity created) |
| `WARNING` | Recoverable issues (cache miss, retry attempt) |
| `ERROR` | Application errors (API failure, validation error) |
| `CRITICAL` | System failures (database down, service unavailable) |

### Logging Pattern

```python
from app.utils.logger import get_logger
logger = get_logger(__name__)

logger.info("entity_creation_started", slug=dto.slug, action="entity.create")
# ... operation ...
logger.info("entity_created", entity_id=str(entity.id), action="entity.create", status="success")
```

---

## 9. Security Guidelines

### Security Checklist (Before Every Commit)

✅ All user inputs validated with Pydantic schemas
✅ No raw SQL queries with user input
✅ Permission checks on all protected endpoints
✅ Sensitive data NOT logged (passwords, tokens, PII)
✅ Secrets stored in environment or secrets manager

### SQL Injection Prevention

```python
# ✅ GOOD: Use async ORM (SQLAlchemy 2.0 style)
result = await self._session.execute(
    select(EntityModel).where(EntityModel.name == name)
)

# ❌ BAD: String concatenation (SQL injection vulnerability)
query = f"SELECT * FROM entities WHERE name = '{name}'"  # DANGEROUS!
```

---

## 10. Type Safety

Type safety is non-negotiable. All code must be fully typed and pass `mypy --strict` before merging.

### Rules

| Rule | ✅ Required | ❌ Forbidden |
|------|-----------|------------|
| **Function signatures** | All params + return type annotated | Unannotated params or bare `def f():` |
| **`Any`** | Only with explicit `# type: ignore` + comment | Silent implicit `Any` |
| **`Optional`** | Use `T \| None` (Python 3.10+) | Bare `Optional` without import |
| **`dict` / `list`** | Use `dict[str, Any]`, `list[str]` | Bare `dict` or `list` |
| **Return type** | Always explicit, including `-> None` | Missing return annotation |
| **Type aliases** | Use `type Alias = ...` for repeated complex types | Inline repetition of long types |

### Required Pattern — Every Function

```python
# ✅ CORRECT: fully annotated
async def find_by_id(self, entity_id: UUID) -> Entity | None:
    ...

async def create_entity(self, dto: CreateEntityDTO) -> Entity:
    ...

async def list_entities(
    self,
    filters: dict[str, Any],
    page: int = 1,
    page_size: int = 20,
) -> tuple[list[Entity], int]:
    ...

def _build_query(self, status: str | None = None) -> Select[tuple[Entity]]:
    ...
```

```python
# ❌ WRONG: missing annotations
async def find_by_id(self, entity_id):        # no type on param, no return type
    ...

async def create_entity(self, dto):           # bare param
    ...

async def list_entities(self, filters=None):  # no type, no return
    ...
```

### Common Type Patterns

```python
from __future__ import annotations

from typing import Any
from uuid import UUID
from datetime import datetime

# Nullable return
def get_entity(self, entity_id: UUID) -> Entity | None: ...

# List + total (pagination)
def list_entities(self) -> tuple[list[Entity], int]: ...

# Controller methods always return dict
async def create_entity(self, data: dict[str, Any]) -> dict[str, Any]: ...

# Type alias for repeated types
type EntityFilters = dict[str, str | int | bool | None]
```

### mypy Configuration (`mypy.ini` or `pyproject.toml`)

```ini
[mypy]
python_version = 3.12
strict = true
warn_return_any = true
warn_unused_ignores = true
disallow_untyped_defs = true
disallow_any_generics = true
```

Run before every commit:
```bash
mypy app/
```

---

## 11. Critical Rules

❌ **NEVER:**
- Skip permission checks (route AND service level)
- Hardcode secrets or organization IDs
- Use string concatenation in SQL queries
- Create services that orchestrate other services
- Put business logic in routes or controllers
- Log passwords, tokens, or sensitive PII
- Commit from repositories or services (only UoW commits)
- Leave a function without type annotations
- Use bare `dict`, `list`, or `tuple` without type parameters

✅ **ALWAYS:**
- Use dependency injection
- Write tests for new features
- Update type hints and docstrings
- Annotate all function parameters and return types
- Run `mypy app/` and fix all errors before merging
- Log business operations (with masked sensitive data)
- Invalidate cache after updates
- Use controller layer for ALL API requests
- Validate all user inputs with Pydantic schemas
- Serialize OUTSIDE the `async with self.uow:` block
