# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

FastAPI Boilerplate

**Multi-Tenant Model**: Organization with Row-Level Security (RLS) for data isolation.

**Current Status**: Foundation phase complete (User). Future phases include user membership.

## Commands

### Development

```bash
# Activate virtual environment (Windows)
.venv\Scripts\activate

# Activate virtual environment (Linux/Mac)
source .venv/bin/activate

# Run development server
python run.py

# Run with specific config
ENV=development python run.py
```

### Database

```bash
# Run migrations
alembic upgrade head

# Create new migration (auto-generate from models)
alembic revision --autogenerate -m "description"

# Create empty migration
alembic revision -m "description"

# Downgrade one version
alembic downgrade -1

# Show current version
alembic current

# Show migration history
alembic history
```

### Testing

```bash
# Run all tests
pytest

# Run with coverage report
pytest --cov=app --cov-report=html

# Run specific test file
pytest tests/unit/services/test_user_service.py

# Run specific test
pytest tests/unit/services/test_user_service.py::test_create_user_success

# Run unit tests only
pytest tests/unit/

# Run integration tests only
pytest tests/integration/

# Verbose output
pytest -v
```

### Code Quality

```bash
# Format code (line length: 100)
black app/ tests/

# Lint code
flake8 app/ tests/

# Type checking
mypy app/
```

## Architecture

### Layered Architecture Flow

```
HTTP Request → Route → Controller → Service → Repository → Database
                  ↓         ↓           ↓          ↓
              Thin      Orchestrate  Atomic    Data Access
              Layer     Workflows    Business
                                     Logic
```

### Layer Responsibilities

**Route** (`app/api/v1/routes/`): HTTP boundary - thin layer that delegates to controller, handles request parsing and response serialization.

**Controller** (`app/api/v1/controllers/`): Workflow orchestration - coordinates multiple services, handles business logging, creates DTOs from validated data.

**Service** (`app/services/`): Business logic - atomic operations, permissions checks, caching. Services should NOT call other services.

**Repository** (`app/repositories/`): Data access - database queries, ORM operations. Uses interface pattern for abstraction.

**Domain** (`app/domain/`): Core concepts - DTOs (data transfer objects), value objects, enums, factories.

**Model** (`app/models/`): ORM entities - database table definitions using SQLAlchemy.

**Schema** (`app/api/v1/schemas/`): Request/response validation using Pydantic v2.

### Data Flow Pattern

**Transaction Pattern (UoW Commits):**
```
1. Route receives request → Pydantic validates body/query → passes to Controller
2. Controller receives pre-validated data (dict from Pydantic model)
3. Controller creates DTO if needed → gets type-safe DTO
4. Controller opens UoW transaction (async with self.uow:)
5. Controller sets RLS context (await uow.set_tenant_context())
6. Controller calls await Service.method(dto) → gets Model
7. Service calls await Repository.method(model) → repository flushes but doesn't commit
8. Service returns without committing
9. UoW auto-commits SAVEPOINT on context exit
10. Controller serializes Model with Pydantic Response model (outside async with block)
11. Route returns dict as JSON response (FastAPI auto-serializes)
```

### When to Create DTOs

Create DTOs for:
- Create/update operations with 3+ fields
- Complex query/filter operations
- Data passed between controller and service layers

Don't create DTOs for:
- Simple operations (1-2 parameters)
- Internal service-to-service calls (services shouldn't call each other)
- Repository filter dicts (use plain dicts)

### Dependency Injection

The application uses FastAPI's `Depends()` system for dependency injection. All dependencies are configured in [app/dependencies.py](app/dependencies.py).

FastAPI's `Depends()` caches per-request by default, so the same UoW instance is shared between controller and service within one request.

Controllers and services receive dependencies via constructor injection. Routes use `Depends()` to resolve controllers.

### Unit of Work Pattern

**Transaction Management**: The application uses the Unit of Work (UoW) pattern for **all** mutation operations. The UoW owns a SAVEPOINT and is the sole commit authority.

**UoW Interface** (`app/uow/interfaces/unit_of_work_interface.py`):
- Provides access to all repositories via lazy `cached_property` (registry pattern)
- Owns a SAVEPOINT for true transaction isolation
- Manages commit/rollback across all repositories
- Supports PostgreSQL Row-Level Security (RLS) context

**Usage in Controllers**:
```python
async def create_organization(self, data: dict[str, Any]) -> dict[str, Any]:
    async with self.uow:
        # Set RLS context
        await self.uow.set_tenant_context(organization_id)

        # Operations within SAVEPOINT
        org = await self.organization_service.create_organization(dto)
        # UoW commits SAVEPOINT on context exit

    # Serialize outside the async with block
    return {'success': True, 'data': OrganizationResponse.model_validate(org).model_dump(mode="json")}
```

**Key Rules**:
- **All mutations** must use `async with self.uow:` — no exceptions
- **Serialize outside** the `async with` block (session stays alive until request teardown)
- **Services never commit** — only flush via repositories, UoW handles commits

**Transaction Boundaries**:
- Managed at **controller layer** (not service layer)
- Services remain atomic and stateless
- Controllers orchestrate multi-service workflows with UoW

### Multi-Tenant Context

Every authenticated request must set the tenant context:
1. User authenticated via Firebase JWT
2. Organization verified from `X-Organization-ID` header
3. PostgreSQL RLS context set: `SELECT set_current_tenant('org_id')`
4. All queries automatically filtered by RLS policies

**Critical**: Always ensure RLS context is set before database operations. Never bypass RLS in production code.

## Key Patterns

### Adding a New Feature

1. **Define Domain Objects** (if needed): Value objects, enums (`app/domain/`)
2. **Update Database Model**: Add/modify ORM models (`app/models/`)
3. **Create Migration**: `alembic revision --autogenerate -m "description"`
4. **Create DTOs** (if 3+ fields): Add DTOs to `app/domain/dtos/`
5. **Create Repository Methods**: Add data access methods to repository
6. **Create Service Methods**: Add atomic business logic to service
7. **Create Controller Methods**: Add workflow orchestration to controller
8. **Create Route**: Add HTTP endpoint to route file
9. **Create Schema**: Add Pydantic request/response models for validation
10. **Write Tests**: Unit tests for service, integration tests for API

### Transaction Management Pattern

All mutations use the UoW pattern. The UoW is the sole commit authority in the application.

```python
async def create_organization(self, data: dict[str, Any]):
    # Data already validated by Pydantic at route level
    org_dto = CreateOrganizationDTO(**data)

    # UoW manages SAVEPOINT transaction
    async with self.uow:
        await self.uow.set_tenant_context(organization_id)
        organization = await self.organization_service.create_organization(org_dto)
        # UoW auto-commits SAVEPOINT on exit

    # Serialize outside the async with block
    return {'success': True, 'data': self._serialize(organization)}
```

**Key Principles:**
- **Repositories**: Never commit, only `await flush()` to validate constraints
- **Services**: Never commit; return results for UoW to commit
- **Controllers**: Always wrap mutations in `async with self.uow:`, serialize outside the block
- **UoW**: Owns a SAVEPOINT, auto-commits on context exit, auto-rollbacks on exceptions

### Error Handling

Service layer raises domain exceptions:
```python
raise UserNotFoundError(user_id)
raise BusinessValidationError("message")
```

FastAPI exception handlers transform domain exceptions to structured HTTP responses automatically via `app/api/error_handlers.py`. Controllers let exceptions propagate — no try/except needed.

### Logging Pattern

Use structured logging with context:
```python
from app.utils.logger import get_logger
logger = get_logger(__name__)

logger.info(
    "operation_started",
    entity_id=entity.id,
    action="entity.create"
)

# ... operation ...

logger.info(
    "operation_completed",
    entity_id=entity.id,
    action="entity.create",
    status="success"
)
```

Log sensitive data carefully:
- NEVER log passwords, tokens, or full API keys
- Mask email addresses (log domain only)
- Only log first 8 characters of tokens

### Permission Checking

Route level (decorator):
```python
@require_permission('user:read:all')
def get_user(user_id: str):
    ...
```

Service level (explicit check):
```python
def delete_user(self, user_id: str):
    self.permission_service.require_permission(
        user_id=g.user.id,
        organization_id=g.organization_id,
        permission='user:delete:children'
    )
```

Permission scopes:
- `own`: User's own organization
- `children`: Child organizations
- `all`: All resources

### Pagination Pattern

```python
# Repository method (async, SQLAlchemy 2.0 style)
async def find_all(self, page: int = 1, page_size: int = 20, filters: dict = None):
    query = select(Model)

    # Apply filters
    if filters and 'status' in filters:
        query = query.where(Model.status.in_(filters['status']))

    # Pagination
    offset = (page - 1) * page_size
    result = await self.session.execute(query.offset(offset).limit(page_size))
    results = result.scalars().all()
    total = await self.session.scalar(select(func.count(Model.id)).where(...))

    return results, total
```

Response format includes pagination metadata:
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

## Documentation Standards

Use Google-style docstrings for all public methods in services, repositories, controllers, and factories:

```python
def method_name(param1: type, param2: type) -> return_type:
    """
    Brief one-line summary (imperative mood).

    Extended description explaining business context and important behaviors.

    Args:
        param1: Description of param1 (no type, it's in signature)
        param2: Description of param2

    Returns:
        Description of return value

    Raises:
        ExceptionType: When this exception is raised
    """
```

Key rules:
- Use imperative mood ("Create", not "Creates")
- Focus on "why" and business context, not just "what"
- Don't repeat type information (use type hints)
- Document all exceptions that can be raised
- Keep descriptions concise but clear

Routes need only brief descriptions (1-2 lines).

## Naming Conventions

**Files**: snake_case (`user_service.py`)
**Classes**: PascalCase (`UserService`)
**Functions/methods**: snake_case (`create_user`)
**Constants**: UPPER_SNAKE_CASE (`MAX_USERS`, `DEFAULT_PAGE_SIZE`)
**Private methods**: _leading_underscore (`_validate_internal`)

**Database tables**: plural snake_case (`users`)
**Database columns**: snake_case (`user_id`, `created_at`)
**Database indexes**: `{table}_{column(s)}_{type}_idx`
**Database foreign keys**: `{table}_{referenced_table}_fkey`

**API routes**: kebab-case (`/api/users`)
**Query params**: snake_case (`?page=1&filter[status]=active`)
**Response keys**: snake_case (`{ "user_id": "...", "created_at": "..." }`)

## Security Critical Rules

**NEVER**:
- Skip permission checks at route OR service level
- Bypass RLS by disabling `row_security`
- Hardcode secrets or credentials in code
- Use string concatenation in SQL queries
- Log passwords, tokens, or sensitive PII
- Use `eval()`, `exec()`, or `pickle.loads()` with user input
- Return raw ORM objects in API responses (use schemas)
- Expose internal error details in production

**ALWAYS**:
- Validate all user inputs with Pydantic models
- Use ORM or parameterized queries for database operations
- Store secrets in Google Secret Manager
- Check permissions at both route AND service level
- Set RLS context before database queries
- Mask sensitive data in logs
- Use schemas to control API response fields
- Return generic error messages in production

Input validation:
```python
# Define Pydantic model (in app/api/schemas/)
class UserCreateRequest(BaseModel):
    username: str = Field(min_length=5, max_length=50)

# FastAPI validates automatically at route level
@router.post("", status_code=201)
async def create_user(
    data: UserCreateRequest,  # Pydantic validates automatically
    controller: UserController = Depends(get_user_controller),
) -> dict:
    return await controller.create_user(data.model_dump())
```

SQL safety:
```python
# ✅ GOOD: Use async ORM (SQLAlchemy 2.0 style)
result = await self.session.execute(select(User).where(User.username == username))
user = result.scalars().first()

# ✅ GOOD: Parameterized query
result = await self.session.execute(
    text("SELECT * FROM users WHERE username = :username"),
    {"username": username}
)

# ❌ NEVER: String concatenation
query = f"SELECT * FROM users WHERE username = '{serial}'"  # SQL INJECTION!
```

## Type Hints

All functions must have complete type annotations:
```python
def get_user(self, user_id: str) -> Optional[User]:
    """Get user by ID."""
    pass
```

Use `Optional[T]` for nullable returns, `list[T]` for lists, `dict[K, V]` for dicts.

## Testing Requirements

**Unit Tests** (`tests/unit/`):
- All service methods
- Repository custom queries
- Domain factories and value objects

**Integration Tests** (`tests/integration/`):
- API endpoints (full request/response cycle)
- Database operations with real database

**Test Structure** (Arrange-Act-Assert):
```python
def test_method_name_scenario():
    """Test description in plain English."""
    # Arrange: Setup test data
    user = UserFactory.create(status="active")

    # Act: Execute the operation
    result = service.create_membership(user.id)

    # Assert: Verify outcome
    assert result.status == "active"
    assert result.user_id == user.id
```

## Configuration

Environment-specific configs in [app/config.py](app/config.py):
- **Development**: `FLASK_ENV=development` (debug enabled, console logs)
- **Production**: `FLASK_ENV=production` (optimized, JSON logs, GCP logging)
- **Testing**: `FLASK_ENV=testing` (test database, mocked services)

Critical settings:
- `DATABASE_URL`: PostgreSQL connection string
- `REPOSITORY_IMPLEMENTATION`: Repository backend (postgresql/mongodb/mock)
- `FIREBASE_CREDENTIALS_PATH`: Firebase service account JSON
- `LOG_FORMAT`: "json" (production) or "console" (development)
- `LOG_BACKENDS`: "console", "file", "gcp_cloud_logging"

## Critical Don'ts

❌ **Architecture violations**:
- Putting business logic in routes or controllers (use services)
- Services calling other services (use controller orchestration)
- Controllers doing direct database access (use repositories)
- Bypassing the layer hierarchy

❌ **Security violations**:
- Skipping input validation
- Hardcoding secrets
- Logging sensitive data
- Exposing internal errors in production
- Disabling RLS policies

❌ **Code quality violations**:
- Missing type hints on public functions
- Missing docstrings on services/repositories/controllers
- Code without tests
- Functions over 50 lines (refactor into smaller units)

## Reference Files

For deeper architectural understanding:
- **Architecture**: [docs/app-architecture.md](docs/app-architecture.md) - Complete system design
- **Developer Guidelines**: [docs/developer-guideline.md](docs/developer-guideline.md) - Detailed implementation guide
- **README**: [README.md](README.md) - Project overview and setup

## Environment Setup Quick Start

```bash
# 1. Create virtual environment
python -m venv .venv
.venv\Scripts\activate  # Windows
# source .venv/bin/activate  # Linux/Mac

# 2. Install dependencies
pip install -r requirements.txt        # Production dependencies
pip install -r requirements-dev.txt    # Development tools (formatters, linters, testing)

# 3. Configure environment
cp .env.example .env
# Edit .env with your configuration

# 4. Create database
createdb fastapi_boilerplate_dev

# 5. Run migrations
alembic upgrade head

# 6. Run application
python run.py
```

### Development Tools (included in requirements-dev.txt)

**Formatters:**
- `black` - Code formatter (auto-formats on save in VSCode)
- `isort` - Import organizer (auto-runs on save in VSCode)

**Linters:**
- `flake8` - Style checker (PEP 8 enforcement)
- `flake8-docstrings` - Docstring style checker
- `flake8-bugbear` - Additional bug detection
- `mypy` - Static type checker

**Testing:**
- `pytest` - Test framework
- `pytest-cov` - Coverage reporting
- `pytest-mock` - Mocking utilities
- `faker` - Test data generation
- `factory-boy` - Test fixture factories

**Utilities:**
- `ipython` - Enhanced Python shell

## Code Style

- Line length: 100 characters (Black, Flake8)
- Python version: 3.12+
- Docstring convention: Google-style
- Maximum function complexity: 10 (Flake8)
- Ignored Flake8 rules: E203 (whitespace before ':'), W503 (line break before binary operator)

## Task Management

1. **Plan First**: Write plan to `/docs/tasks/todo.md` with checkable items

2. **Verify Plan**: Check in before starting implementation

3. **Track Progress**: Mark items complete as you go

4. **Explain Changes**: High-level summary at each step

5. **Document Results**: Add review section to `/docs/tasks/todo.md`

6. **Capture Lessons**: Update `/docs/tasks/lessons.md` after corrections
