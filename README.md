# FastAPI Boilerplate

A production-ready, multi-tenant API boilerplate built with FastAPI, PostgreSQL, and Google Cloud.

## Table of Contents

- [Overview](#overview)
- [Architecture](#architecture)
- [Features](#features)
- [Technology Stack](#technology-stack)
- [Project Structure](#project-structure)
- [Setup Instructions](#setup-instructions)
- [Running the Application](#running-the-application)
- [API Documentation](#api-documentation)
- [Testing](#testing)
- [Development Guidelines](#development-guidelines)
- [Database Migrations](#database-migrations)
- [Deployment](#deployment)
- [Contributing](#contributing)

---

## Overview

FastAPI Boilerplate

### Key Characteristics

- **Multi-Tenant Architecture**: Row-Level Security (RLS) for tenant isolation
- **Layered Monolith**: Clean separation between API, Service, Repository, and Domain layers
- **Event-Driven Components**: Google Cloud Pub/Sub for telemetry processing
- **Type-Safe**: Complete type hints throughout the codebase
- **Comprehensive Logging**: Structured logging with JSON format
- **Robust Error Handling**: Environment-specific error responses
- **Soft Delete**: GDPR-compliant soft delete for all entities

---

## Architecture

### Layered Architecture

```
┌─────────────────────────────────────────┐
│         API Layer (Flask)               │
│  Routes → Controllers → Schemas         │
└─────────────────────────────────────────┘
                  ↓
┌─────────────────────────────────────────┐
│       Service Layer (Business Logic)    │
│  UserService, etc.       │
└─────────────────────────────────────────┘
                  ↓
┌─────────────────────────────────────────┐
│    Repository Layer (Data Access)       │
│  Interfaces → PostgreSQL Implementations │
└─────────────────────────────────────────┘
                  ↓
┌─────────────────────────────────────────┐
│     Domain Layer (Models & Entities)    │
│  User, Organization, etc.       │
└─────────────────────────────────────────┘
```

### Key Design Patterns

- **Repository Pattern**: Interface-based data access with PostgreSQL implementation
- **Dependency Injection**: Decoupled components for testability
- **Factory Pattern**: Domain object creation
- **Service Layer**: Encapsulated business logic
- **Soft Delete**: All entities support soft delete for audit compliance

---

## Features

### Current Implementation (Foundation)

✅ **User Management**
- Create, read, update, delete users (CRUD)
- Firebase authentication integration ready
- Email uniqueness validation
- User status management (active, suspended, deactivated)
- Soft delete support
- Search and filtering capabilities

✅ **Robust Foundation**
- Comprehensive error handling with custom exceptions
- Structured logging (JSON format)
- Database migrations with Alembic
- Unit tests for service layer
- Type hints throughout

✅ **Infrastructure**
- PostgreSQL database with SQLAlchemy ORM
- Flask application factory pattern
- Configuration management (development, production, testing)
- CORS support
- Health check endpoints

### Roadmap (Future Releases)

- User membership

---

## Technology Stack

### Backend
- **Framework**: Flask 3.0.0
- **Language**: Python 3.12+
- **Database**: PostgreSQL 17+ with SQLAlchemy 2.0
- **Migrations**: Alembic
- **Authentication**: Firebase Admin SDK (JWT)

### Data Validation & Serialization
- **Marshmallow**: Schema validation and serialization

### Logging & Monitoring
- **structlog**: Structured logging
- **python-json-logger**: JSON log formatting

### Testing
- **pytest**: Unit and integration testing
- **pytest-mock**: Mocking framework
- **pytest-cov**: Code coverage

### Code Quality
- **black**: Code formatting
- **mypy**: Static type checking
- **flake8**: Linting

---

## Project Structure

```
codebase/
├── app/                                # Main application package
│   ├── __init__.py                     # Flask app factory
│   ├── config.py                       # Configuration management
│   ├── extensions.py                   # Flask extensions (db, etc.)
│   │
│   ├── api/                            # API Layer
│   │   ├── errors.py                   # Error definitions
│   │   └── v1/                         # API Version 1
│   │       ├── routes/                 # Route blueprints
│   │       │   └── users.py            # User endpoints
│   │       ├── controllers/            # Request orchestration
│   │       │   └── user_controller.py
│   │       ├── schemas/                # Request/response schemas
│   │       │   └── user_schema.py
│   │       └── middleware/             # Middleware components
│   │
│   ├── services/                       # Service Layer (Business Logic)
│   │   └── user_service.py             # User business logic
│   │
│   ├── repositories/                   # Repository Layer (Data Access)
│   │   ├── interfaces/                 # Repository interfaces
│   │   │   ├── base_repository_interface.py
│   │   │   └── user_repository_interface.py
│   │   └── implementations/            # Database implementations
│   │       └── postgresql/
│   │           └── user_repository.py
│   │
│   ├── models/                         # Domain Models (ORM)
│   │   ├── base.py                     # Base model with common fields
│   │   └── user.py                     # User entity
│   │
│   ├── domain/                         # Domain Logic & Value Objects
│   │   ├── value_objects/
│   │   ├── enums/
│   │   └── factories/
│   │
│   └── utils/                          # Utility Functions
│       └── logger.py                   # Logging configuration
│
├── migrations/                         # Database Migrations
│   ├── env.py                          # Alembic environment
│   └── versions/                       # Migration scripts
│       └── 20250128_001_initial_users_table.py
│
├── tests/                              # Test Suite
│   ├── conftest.py                     # Pytest fixtures
│   ├── unit/                           # Unit tests
│   │   └── services/
│   │       └── test_user_service.py
│   ├── integration/                    # Integration tests
│   └── e2e/                            # End-to-end tests
│
├── .env.example                        # Environment variables template
├── requirements.txt                    # Python dependencies
├── alembic.ini                         # Alembic configuration
├── run.py                              # Application entry point
└── README.md                           # This file
```

---

## Setup Instructions

### Prerequisites

- Python 3.12 or higher
- PostgreSQL 17 or higher
- Virtual environment tool (`venv`)

### 1. Clone the Repository

```bash
cd codebase
```

### 2. Create Virtual Environment

```bash
# Create virtual environment
python -m venv .venv

# Activate (Windows)
.venv\Scripts\activate

# Activate (Linux/Mac)
source .venv/bin/activate
```

### 3. Install Dependencies

```bash
pip install -r requirements.txt
```

### 4. Configure Environment Variables

Copy the example environment file and configure it:

```bash
cp .env.example .env
```

Edit `.env` with your configuration:

```env
# Application Configuration
FLASK_ENV=development
DEBUG=True
SECRET_KEY=your-secret-key-change-in-production

# Database Configuration
DATABASE_URL=postgresql://postgres:password@localhost:5432/fastapi_boilerplate_dev

# Firebase Configuration (if using authentication)
FIREBASE_PROJECT_ID=your-firebase-project-id
FIREBASE_CREDENTIALS_PATH=./credentials/firebase-service-account.json

# Other configurations...
```

### 5. Create Database

```bash
# Create PostgreSQL database
createdb fastapi_boilerplate_dev

# Or using psql
psql -U postgres -c "CREATE DATABASE fastapi_boilerplate_dev;"
```

### 6. Run Database Migrations

```bash
# Run migrations to create tables
alembic upgrade head
```

---

## Running the Application

### Development Server

```bash
# Activate virtual environment first
.venv\Scripts\activate  # Windows
# source .venv/bin/activate  # Linux/Mac

# Run the application
python run.py
```

The application will start on `http://localhost:5000`

### Verify Installation

Test the health check endpoint:

```bash
curl http://localhost:5000/health
```

Expected response:
```json
{
  "success": true,
  "data": {
    "status": "healthy",
    "service": "fastapi-boilerplate",
    "version": "1.0.0"
  }
}
```

---

## API Documentation

### Base URL

```
http://localhost:5000/api/v1
```

### User Endpoints

#### List Users

```http
GET /api/v1/users?page=1&page_size=20&status=active&search=john
```

**Query Parameters:**
- `page` (integer): Page number (default: 1)
- `page_size` (integer): Items per page (default: 20, max: 100)
- `status` (string): Filter by status (`active`, `suspended`, `deactivated`)
- `search` (string): Search term for email, name, or username
- `sort_by` (string): Field to sort by (`created_at`, `email`, `full_name`)
- `sort_order` (string): Sort order (`asc`, `desc`)

**Response:**
```json
{
  "success": true,
  "data": [
    {
      "id": "uuid",
      "auth_uid": "firebase_abc123",
      "email": "john.doe@example.com",
      "email_verified": true,
      "full_name": "John Doe",
      "phone_number": "+1234567890",
      "avatar_url": "https://...",
      "status": "active",
      "last_login_at": "2025-01-28T10:00:00.000Z",
      "created_at": "2025-01-15T10:00:00.000Z",
      "updated_at": "2025-01-28T10:00:00.000Z"
    }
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
    "timestamp": "2025-01-28T10:00:00.000Z"
  }
}
```

#### Get User by ID

```http
GET /api/v1/users/{user_id}
```

#### Create User

```http
POST /api/v1/users
Content-Type: application/json

{
  "auth_uid": "firebase_abc123",
  "email": "john.doe@example.com",
  "full_name": "John Doe",
  "phone_number": "+1234567890",
  "username": "johndoe"
}
```

#### Update User

```http
PATCH /api/v1/users/{user_id}
Content-Type: application/json

{
  "full_name": "John Michael Doe",
  "phone_number": "+1234567890",
  "avatar_url": "https://..."
}
```

#### Update User Status

```http
PATCH /api/v1/users/{user_id}/status
Content-Type: application/json

{
  "status": "suspended"
}
```

#### Delete User

```http
DELETE /api/v1/users/{user_id}?hard_delete=false
```

**Query Parameters:**
- `hard_delete` (boolean): If `true`, permanently delete. If `false`, soft delete (default: `false`)

### Error Response Format

```json
{
  "success": false,
  "error": {
    "code": "USER_NOT_FOUND",
    "message": "User with ID {id} not found",
    "details": []  // Only in development/staging
  },
  "meta": {
    "timestamp": "2025-01-28T10:00:00.000Z",
    "request_id": "req_abc123xyz"
  }
}
```

---

## Testing

### Run All Tests

```bash
# Run all tests with coverage
pytest --cov=app --cov-report=html

# Run specific test file
pytest tests/unit/services/test_user_service.py

# Run with verbose output
pytest -v
```

### Test Coverage

View coverage report:
```bash
# Generate HTML coverage report
pytest --cov=app --cov-report=html

# Open coverage report (Windows)
start htmlcov\index.html

# Open coverage report (Linux/Mac)
open htmlcov/index.html
```

---

## Development Guidelines

### Code Style

- Follow PEP 8 style guide
- Use **type hints** for all functions and methods
- Write **Google-style docstrings** for all public functions
- Maximum line length: 100 characters

### Running Code Quality Tools

```bash
# Format code with Black
black app/ tests/

# Run linting
flake8 app/ tests/

# Run type checking
mypy app/
```

### Git Commit Messages

Follow Conventional Commits format:

```
feat(users): add user search functionality
fix(api): resolve validation error for phone numbers
docs: update API documentation
test(users): add tests for user service
```

### Key Principles

1. **Maintain Stable Public Interfaces**: Avoid breaking changes to exported APIs
2. **Type Hints**: All functions must have complete type annotations
3. **Tests**: Every feature must be covered by unit tests
4. **Documentation**: Update README and docstrings for new features
5. **Security**: No eval(), exec(), or unsafe operations
6. **Logging**: Use structured logging for all operations

---

## Database Migrations

### Create a New Migration

```bash
# Auto-generate migration from model changes
alembic revision --autogenerate -m "Add user table"

# Create empty migration
alembic revision -m "Custom migration"
```

### Apply Migrations

```bash
# Upgrade to latest version
alembic upgrade head

# Upgrade to specific version
alembic upgrade <revision_id>

# Downgrade one version
alembic downgrade -1

# Show current version
alembic current

# Show migration history
alembic history
```

---

## Deployment

### Environment-Specific Configuration

The application supports three environments:

- **Development**: `FLASK_ENV=development` (debug enabled, verbose logging)
- **Production**: `FLASK_ENV=production` (optimized, minimal logging)
- **Testing**: `FLASK_ENV=testing` (test database, mocked services)

### Production Checklist

- [ ] Set `FLASK_ENV=production`
- [ ] Set `DEBUG=False`
- [ ] Configure strong `SECRET_KEY`
- [ ] Set up PostgreSQL with proper credentials
- [ ] Configure Firebase credentials
- [ ] Set up Redis for caching
- [ ] Enable HTTPS
- [ ] Configure CORS origins
- [ ] Set up monitoring and logging
- [ ] Run database migrations
- [ ] Set up backup strategy

### Running with Gunicorn (Production)

```bash
# Install Gunicorn
pip install gunicorn

# Run with Gunicorn
gunicorn -w 4 -b 0.0.0.0:5000 "app:create_app()"
```

---

## Contributing

### Development Workflow

1. Create a feature branch: `git checkout -b feat/user-authentication`
2. Make your changes following the development guidelines
3. Write tests for new functionality
4. Run tests and code quality checks
5. Commit with conventional commit messages
6. Push and create a pull request

### Pull Request Guidelines

- Ensure all tests pass
- Update documentation if needed
- Follow code style guidelines
- Add unit tests for new features
- Keep PRs focused and small

---

## Project Status

### Current Phase: Foundation ✅

The foundation is complete with:
- ✅ User management (CRUD operations)
- ✅ Database layer (models, repositories, migrations)
- ✅ Service layer (business logic)
- ✅ API layer (routes, controllers, schemas)
- ✅ Error handling framework
- ✅ Structured logging
- ✅ Unit tests

### Next Phase: Multi-Tenancy

Upcoming features:
- Organizations management
- Organization membership
- Role-based access control (RBAC)
- Permission system
- Row-Level Security (RLS) policies

---

## Support

For questions or issues, please refer to the project documentation in the `docs/` directory:

- `app-architecture.md`: Detailed architecture documentation
- `database-design.md`: Database schema and design
- `api-design.md`: Complete API specification
