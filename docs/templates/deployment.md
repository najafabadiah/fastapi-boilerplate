# Deployment Guide - {Project Name}

---

## Table of Contents

1. [Environment Overview](#1-environment-overview)
2. [Environment Variables & Secrets](#2-environment-variables--secrets)
3. [Docker & Container Setup](#3-docker--container-setup)
4. [CI/CD Pipeline](#4-cicd-pipeline)
5. [Database Migration Strategy](#5-database-migration-strategy)
6. [Health Checks & Readiness](#6-health-checks--readiness)
7. [Deployment Procedure](#7-deployment-procedure)
8. [Rollback Procedure](#8-rollback-procedure)
9. [Critical Rules](#9-critical-rules)

---

## 1. Environment Overview

### Environment Tiers

| Environment | Branch | Purpose | URL |
|-------------|--------|---------|-----|
| **Development** | `develop` | Active development & integration testing | `https://api.dev.{domain}` |
| **Staging** | `staging` | Pre-production verification, QA | `https://api.staging.{domain}` |
| **Production** | `main` | Live system | `https://api.{domain}` |

### Promotion Flow

```
develop  →  staging  →  main
   ↓            ↓          ↓
  dev env    staging env  prod env
  (auto)     (auto)       (manual approval)
```

- **develop → dev**: Auto-deployed on every merge to `develop`
- **staging → staging**: Auto-deployed on every merge to `staging`
- **main → production**: Requires manual approval in CI/CD pipeline

### Environment Differences

| Setting | Development | Staging | Production |
|---------|------------|---------|-----------|
| `DEBUG` | `true` | `false` | `false` |
| `LOG_FORMAT` | `console` | `json` | `json` |
| `LOG_LEVEL` | `DEBUG` | `INFO` | `INFO` |
| `WORKERS` | 1 | 2 | 4+ (auto-scale) |
| `DB_POOL_SIZE` | 5 | 10 | 20 |
| Error details in response | Full | Partial | None |
| Rate limiting | Relaxed | Enforced | Enforced |

---

## 2. Environment Variables & Secrets

### Variable Categories

| Category | Storage | Example |
|----------|---------|---------|
| **Non-sensitive config** | `.env` file / CI env vars | `LOG_LEVEL`, `WORKERS` |
| **Secrets** | Secret Manager (GCP/AWS) | `DATABASE_URL`, `SECRET_KEY` |
| **Build-time config** | CI/CD pipeline vars | `DOCKER_REGISTRY`, `IMAGE_TAG` |

### Required Variables

```bash
# Application
ENVIRONMENT=production              # development | staging | production
SECRET_KEY=                         # JWT signing key (min 32 chars)
ALLOWED_ORIGINS=https://{domain}    # CORS allowed origins

# Database
DATABASE_URL=postgresql+asyncpg://user:pass@host:5432/{db}
DB_POOL_SIZE=20
DB_MAX_OVERFLOW=10
DB_POOL_TIMEOUT=30

# Auth Provider
FIREBASE_PROJECT_ID=                # or AUTH0_DOMAIN, etc.
FIREBASE_CREDENTIALS_PATH=          # path to service account JSON

# Logging
LOG_FORMAT=json                     # json | console
LOG_LEVEL=INFO                      # DEBUG | INFO | WARNING | ERROR
LOG_BACKENDS=console,gcp_cloud_logging

# Feature Flags (optional)
RATE_LIMIT_ENABLED=true
RATE_LIMIT_REQUESTS=100
RATE_LIMIT_WINDOW=60
```

### Secrets Management

```bash
# GCP Secret Manager (recommended for GCP deployments)
gcloud secrets create DATABASE_URL --data-file=- <<< "postgresql+asyncpg://..."
gcloud secrets create SECRET_KEY --data-file=- <<< "your-secret-key"

# Access in application
from google.cloud import secretmanager
client = secretmanager.SecretManagerServiceClient()
secret = client.access_secret_version(name="projects/{project}/secrets/DATABASE_URL/versions/latest")
```

**Rules:**
- Secrets are **never** stored in `.env` files committed to git
- `.env.example` contains keys only — no real values
- Rotate secrets on: engineer offboarding, suspected compromise, quarterly schedule
- All secret access is logged and auditable

---

## 3. Docker & Container Setup

### Dockerfile

```dockerfile
# ---- Build stage ----
FROM python:3.12-slim AS builder

WORKDIR /app

# Install build dependencies
RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential libpq-dev \
    && rm -rf /var/lib/apt/lists/*

COPY requirements.txt .
RUN pip install --no-cache-dir --prefix=/install -r requirements.txt

# ---- Runtime stage ----
FROM python:3.12-slim AS runtime

WORKDIR /app

# Runtime dependencies only
RUN apt-get update && apt-get install -y --no-install-recommends \
    libpq5 \
    && rm -rf /var/lib/apt/lists/*

# Copy installed packages from build stage
COPY --from=builder /install /usr/local

# Copy application
COPY app/ ./app/
COPY alembic/ ./alembic/
COPY alembic.ini run.py ./

# Non-root user
RUN useradd --no-create-home --shell /bin/false appuser
USER appuser

EXPOSE 8000

# Health check
HEALTHCHECK --interval=30s --timeout=5s --start-period=10s --retries=3 \
    CMD python -c "import urllib.request; urllib.request.urlopen('http://localhost:8000/health')"

CMD ["uvicorn", "app:create_app", "--factory", "--host", "0.0.0.0", "--port", "8000", "--workers", "4"]
```

### docker-compose.yml (local development)

```yaml
version: "3.9"

services:
  api:
    build:
      context: .
      target: runtime
    ports:
      - "8000:8000"
    environment:
      ENVIRONMENT: development
      DATABASE_URL: postgresql+asyncpg://dev:dev@db:5432/{db_name}
    depends_on:
      db:
        condition: service_healthy
    volumes:
      - ./app:/app/app   # hot-reload in dev

  db:
    image: postgres:16-alpine
    environment:
      POSTGRES_USER: dev
      POSTGRES_PASSWORD: dev
      POSTGRES_DB: {db_name}
    ports:
      - "5432:5432"
    healthcheck:
      test: ["CMD-SHELL", "pg_isready -U dev"]
      interval: 5s
      timeout: 5s
      retries: 5
    volumes:
      - postgres_data:/var/lib/postgresql/data

volumes:
  postgres_data:
```

### Image Tagging Strategy

```
{registry}/{project}/{service}:{tag}

Tags:
  latest          → latest main build (do NOT use in production manifests)
  v1.2.0          → release version (use this in production)
  sha-{git-sha}   → immutable build reference (use this in staging)
```

```bash
# Build & tag
docker build -t {registry}/{project}/api:sha-$(git rev-parse --short HEAD) .
docker tag {registry}/{project}/api:sha-abc1234 {registry}/{project}/api:v1.2.0

# Push
docker push {registry}/{project}/api:sha-abc1234
docker push {registry}/{project}/api:v1.2.0
```

---

## 4. CI/CD Pipeline

### Pipeline Stages

```
PR opened          merge to develop       merge to staging       merge to main
     │                    │                      │                     │
  [validate]           [build]               [build]              [build]
  lint                 unit tests            integration tests    smoke tests
  mypy                 docker build          staging deploy       manual approval
  unit tests           dev deploy            e2e tests            ──────────────
                       smoke tests                                production deploy
                                                                  tag release
```

### GitHub Actions Structure

```yaml
# .github/workflows/ci.yml  ← runs on every PR
# .github/workflows/deploy-dev.yml     ← runs on push to develop
# .github/workflows/deploy-staging.yml ← runs on push to staging
# .github/workflows/deploy-prod.yml    ← runs on push to main (with approval gate)
```

### CI Checks (required to pass before merge)

```yaml
# .github/workflows/ci.yml
name: CI

on:
  pull_request:
    branches: [develop, staging, main]

jobs:
  validate:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4

      - name: Set up Python
        uses: actions/setup-python@v5
        with:
          python-version: "3.12"
          cache: pip

      - name: Install dependencies
        run: pip install -r requirements.txt -r requirements-dev.txt

      - name: Lint (flake8)
        run: flake8 app/ tests/

      - name: Type check (mypy)
        run: mypy app/ --strict

      - name: Unit tests
        run: pytest tests/unit/ --cov=app --cov-report=xml

      - name: Coverage gate (min 80%)
        run: |
          coverage=$(python -c "import xml.etree.ElementTree as ET; \
            tree = ET.parse('coverage.xml'); \
            print(float(tree.getroot().get('line-rate')) * 100)")
          echo "Coverage: $coverage%"
          python -c "assert float('$coverage') >= 80, 'Coverage below 80%'"
```

### Deployment Job Pattern

```yaml
# .github/workflows/deploy-prod.yml
name: Deploy Production

on:
  push:
    branches: [main]

jobs:
  deploy:
    runs-on: ubuntu-latest
    environment: production   # requires manual approval in GitHub Environments

    steps:
      - uses: actions/checkout@v4

      - name: Build & push image
        run: |
          IMAGE_TAG=sha-$(git rev-parse --short HEAD)
          docker build -t {registry}/{project}/api:$IMAGE_TAG .
          docker push {registry}/{project}/api:$IMAGE_TAG
          echo "IMAGE_TAG=$IMAGE_TAG" >> $GITHUB_ENV

      - name: Run migrations
        run: |
          docker run --rm \
            -e DATABASE_URL=${{ secrets.DATABASE_URL }} \
            {registry}/{project}/api:$IMAGE_TAG \
            alembic upgrade head

      - name: Deploy to {platform}
        run: |
          # Platform-specific deploy command
          # GCP Cloud Run:
          gcloud run deploy {service} --image {registry}/{project}/api:$IMAGE_TAG ...

      - name: Smoke test
        run: |
          sleep 10
          curl -f https://api.{domain}/health || exit 1

      - name: Tag release
        if: success()
        run: |
          git tag -a ${{ github.ref_name }} -m "Release ${{ github.ref_name }}"
          git push origin ${{ github.ref_name }}
```

---

## 5. Database Migration Strategy

### Golden Rules

1. **Migrations run before the new app version starts** — never after
2. **Migrations must be backward-compatible** — old app version must still work with new schema
3. **Never edit a migration that has been applied** to staging or production — create a new one
4. **Always test rollback** — every migration must have a working `downgrade()`
5. **One migration per PR** — keep them small and focused

### Migration Workflow

```bash
# 1. Create migration
alembic revision --autogenerate -m "add status column to users"

# 2. Review generated migration — NEVER trust autogenerate blindly
#    Check: correct table? nullable? default values? indexes?

# 3. Test locally
alembic upgrade head
alembic downgrade -1    # verify rollback works
alembic upgrade head    # upgrade again

# 4. Commit with the feature branch
```

### Backward-Compatible Migration Patterns

```python
# ✅ Safe: add nullable column
op.add_column('users', sa.Column('status', sa.String(50), nullable=True))

# ✅ Safe: add column with default
op.add_column('users', sa.Column('status', sa.String(50),
    server_default='active', nullable=False))

# ✅ Safe: add index
op.create_index('users_status_idx', 'users', ['status'])

# ⚠️ Risky: rename column → do in 3 steps across 3 PRs:
#   PR1: add new column
#   PR2: migrate data + update app to use new column
#   PR3: drop old column

# ❌ NEVER in a single migration:
#   rename column while old code is still reading it
#   drop column without first removing all references
#   change column type of a heavily-used column without a backfill strategy
```

### Production Migration Execution

Migrations run as a pre-deployment step in CI/CD, not inside the container entrypoint:

```bash
# CI/CD runs this before deploying the new image:
alembic upgrade head

# Container entrypoint only starts the server:
CMD ["uvicorn", "app:create_app", "--factory", ...]
```

---

## 6. Health Checks & Readiness

### Endpoints

| Endpoint | Purpose | Checks |
|----------|---------|--------|
| `GET /health` | Liveness — is the process alive? | Process running |
| `GET /health/ready` | Readiness — can it serve traffic? | DB connection, dependencies |

### Implementation

```python
# app/api/system.py

@router.get("/health")
async def health() -> dict[str, str]:
    """Liveness probe — confirms the process is running."""
    return {"status": "healthy", "version": settings.APP_VERSION}


@router.get("/health/ready")
async def ready(db: AsyncSession = Depends(get_db)) -> dict[str, Any]:
    """Readiness probe — confirms all dependencies are reachable."""
    checks: dict[str, str] = {}

    # Database
    try:
        await db.execute(text("SELECT 1"))
        checks["database"] = "ok"
    except Exception:
        checks["database"] = "error"

    all_ok = all(v == "ok" for v in checks.values())
    status_code = 200 if all_ok else 503

    return JSONResponse(
        status_code=status_code,
        content={"status": "ready" if all_ok else "degraded", "checks": checks},
    )
```

### Load Balancer / Orchestrator Configuration

```yaml
# Kubernetes example
livenessProbe:
  httpGet:
    path: /health
    port: 8000
  initialDelaySeconds: 10
  periodSeconds: 30
  failureThreshold: 3

readinessProbe:
  httpGet:
    path: /health/ready
    port: 8000
  initialDelaySeconds: 5
  periodSeconds: 10
  failureThreshold: 3
```

---

## 7. Deployment Procedure

### Standard Release

```
1. PR merged to develop → auto-deploy to dev → verify smoke tests pass
2. PR merged to staging → auto-deploy to staging → QA verification
3. Create PR: staging → main
4. Get 2 approvals
5. Merge → CI runs migrations → manual approval gate
6. Approve → deploy to production
7. Smoke test production
8. Tag release: git tag -a vX.Y.Z
```

### Pre-deployment Checklist

- [ ] All CI checks passing on `main`
- [ ] Migrations tested on staging
- [ ] Staging smoke tests green
- [ ] Breaking changes communicated to API consumers
- [ ] Rollback plan confirmed (previous image tag noted)
- [ ] On-call engineer available during deployment window

### Deployment Window

- **Preferred**: Off-peak hours (weekday early morning or weekend)
- **Avoid**: Friday afternoons, before public holidays
- **Emergency hotfixes**: Any time with on-call approval

---

## 8. Rollback Procedure

### Automatic Rollback (CI/CD)

The pipeline auto-rolls back if the post-deployment smoke test fails:

```bash
# If smoke test fails, redeploy previous image:
PREVIOUS_IMAGE={registry}/{project}/api:{previous_sha}
gcloud run deploy {service} --image $PREVIOUS_IMAGE  # or equivalent
```

### Manual Rollback Steps

```bash
# 1. Identify previous working image
git log --oneline -10   # find previous release commit
PREVIOUS_SHA=abc1234

# 2. Redeploy previous image
docker pull {registry}/{project}/api:sha-$PREVIOUS_SHA
# Deploy to platform...

# 3. Rollback migration (only if schema change is involved)
alembic downgrade -1    # or to specific revision: alembic downgrade <revision>

# 4. Verify health
curl https://api.{domain}/health/ready

# 5. Communicate status to team
```

### When to Rollback vs Fix-Forward

| Situation | Action |
|-----------|--------|
| Critical bug causing data loss or security breach | **Rollback immediately** |
| High error rate (> 5% of requests) | **Rollback immediately** |
| Performance degradation (> 2x baseline latency) | **Rollback immediately** |
| Minor bug with workaround available | **Fix-forward** (hotfix branch) |
| Single non-critical endpoint broken | **Fix-forward** |

---

## 9. Critical Rules

❌ **NEVER:**
- Deploy directly to production without going through staging first
- Skip the migration backward-compatibility review
- Edit a migration that has already been applied to staging or production
- Store secrets in git (`.env` files, hardcoded values)
- Deploy on a Friday afternoon without on-call coverage
- Force-push to `main` or `staging`
- Run `alembic upgrade head` inside the container entrypoint (race condition risk)

✅ **ALWAYS:**
- Run migrations before deploying the new application version
- Test migration rollback (`downgrade -1`) before merging
- Use immutable image tags (`sha-{hash}` or `v{version}`) in production manifests
- Verify `/health/ready` after every deployment
- Keep the previous image tag noted before deploying (rollback target)
- Gate production deployments with manual approval
- Communicate breaking changes to API consumers before releasing
