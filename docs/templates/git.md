# Git Workflow - {Project Name}

---

## Table of Contents

1. [Branching Strategy](#1-branching-strategy)
2. [Branch Naming Conventions](#2-branch-naming-conventions)
3. [Commit Message Format](#3-commit-message-format)
4. [Pull Request Rules](#4-pull-request-rules)
5. [Merge Strategy](#5-merge-strategy)
6. [Branch Protection Rules](#6-branch-protection-rules)
7. [Versioning & Tagging](#7-versioning--tagging)
8. [Critical Rules](#8-critical-rules)

---

## 1. Branching Strategy

This project uses a **trunk-based branching strategy** with short-lived feature branches.

### Branch Hierarchy

```
main                        ← production-ready, protected
  └── staging               ← pre-production integration, protected
        └── develop         ← integration branch for features
              ├── feature/user-authentication
              ├── fix/login-token-expiry
              └── chore/update-dependencies
```

### Branch Purposes

| Branch | Purpose | Who Merges | Deploy Target |
|--------|---------|-----------|--------------|
| `main` | Production-ready code only | Tech Lead / CI | Production |
| `staging` | Pre-production verification | CI pipeline | Staging |
| `develop` | Active integration of features | Developers via PR | Development |
| `feature/*` | New feature development | Developer → develop | — |
| `fix/*` | Bug fixes | Developer → develop | — |
| `hotfix/*` | Critical production fixes | Developer → main + develop | — |
| `chore/*` | Maintenance tasks | Developer → develop | — |
| `release/*` | Release preparation | Tech Lead → main + develop | — |

### Workflow

```
Daily development:
  feature/xxx → develop → staging → main

Hotfix (production emergency):
  hotfix/xxx → main (+ cherry-pick → develop)

Release:
  release/x.x.x → main (tag) + develop
```

### Short-Lived Branch Rule

Feature branches must be **merged within 2–3 days** of creation. Long-running branches cause merge conflicts and integration pain. If a feature is large, break it into smaller incremental branches.

---

## 2. Branch Naming Conventions

### Format

```
{type}/{short-description}
{type}/{ticket-id}-{short-description}
```

### Types

| Type | Use For | Example |
|------|---------|---------|
| `feature` | New functionality | `feature/user-authentication` |
| `feature` | With ticket ID | `feature/PROJ-123-user-authentication` |
| `fix` | Bug fixes | `fix/login-token-expiry` |
| `hotfix` | Critical production fixes | `hotfix/payment-null-pointer` |
| `chore` | Maintenance, deps, config | `chore/update-sqlalchemy` |
| `refactor` | Code restructuring (no behavior change) | `refactor/extract-auth-middleware` |
| `test` | Adding missing tests | `test/user-service-edge-cases` |
| `docs` | Documentation only | `docs/api-reference-update` |
| `release` | Release preparation | `release/1.2.0` |

### Rules

- Use **kebab-case** — no underscores, no uppercase
- Keep it **short and descriptive** (3–5 words max)
- Include ticket ID when using a project tracker (Linear, Jira)
- Never branch directly off `main` for features (branch off `develop`)

```bash
# ✅ CORRECT
git checkout -b feature/user-registration develop
git checkout -b fix/PROJ-42-token-refresh-loop develop
git checkout -b hotfix/null-org-id main

# ❌ WRONG
git checkout -b Feature_UserAuth main     # uppercase, underscore, wrong base
git checkout -b my-changes develop        # not descriptive
git checkout -b feature/implement-the-complete-user-authentication-and-authorization-system develop  # too long
```

---

## 3. Commit Message Format

This project follows **Conventional Commits** specification.

### Format

```
{type}({scope}): {short description}

{optional body}

{optional footer}
```

### Types

| Type | Use For |
|------|---------|
| `feat` | New feature |
| `fix` | Bug fix |
| `chore` | Build process, dependency updates, tooling |
| `refactor` | Code restructuring without behavior change |
| `test` | Adding or updating tests |
| `docs` | Documentation only |
| `perf` | Performance improvement |
| `ci` | CI/CD configuration changes |
| `revert` | Reverts a previous commit |

### Scope (optional)

The scope is the area of the codebase affected:

```
feat(auth): add JWT refresh token rotation
fix(users): handle null email on registration
chore(deps): upgrade SQLAlchemy to 2.1
refactor(uow): simplify savepoint management
test(organizations): add missing edge case coverage
```

### Short Description Rules

- **Imperative mood**: "add feature" not "added feature" or "adds feature"
- **Lowercase** first letter
- **No period** at the end
- **Max 72 characters**

### Body (when needed)

Use the body to explain **why**, not **what** (the diff shows the what):

```
feat(users): add user registration endpoint

User registration was previously handled by a third-party service
that is being deprecated in Q2. This brings registration in-house
and adds serial number validation against the manufacturer API.

Closes PROJ-42
```

### Footer

```
# Reference issues
Closes PROJ-42
Refs PROJ-40

# Breaking changes
BREAKING CHANGE: removed `user_code` field from UserResponse.
Clients must migrate to `username` before upgrading.
```

### Examples

```bash
# ✅ CORRECT
feat(users): add email verification on registration
fix(auth): prevent token reuse after logout
chore(deps): update pydantic to 2.10
test(organizations): add hierarchy validation tests
docs(api): update pagination examples
refactor(repositories): extract base query builder

# ❌ WRONG
Fixed bug                          # not descriptive, past tense
WIP                                # never commit WIP to develop/main
feat: Added the user thing         # past tense, uppercase
update stuff                       # meaningless
```

---

## 4. Pull Request Rules

### PR Title

Follow the same format as commit messages:

```
feat(auth): add OAuth2 Google provider
fix(users): resolve duplicate email on concurrent registration
```

### PR Size

| Size | Lines Changed | Guideline |
|------|-------------|-----------|
| **Small** | < 200 lines | Ideal — fast review, easy to understand |
| **Medium** | 200–500 lines | Acceptable — add good description |
| **Large** | > 500 lines | Split if possible — flag reason if not |

### PR Description Template

```markdown
## What

Brief description of what this PR does.

## Why

Why this change is needed (link to ticket, business context).

## How

Key implementation decisions worth highlighting.

## Test Plan

- [ ] Unit tests added/updated
- [ ] Integration tests added/updated
- [ ] Manually tested on dev environment
- [ ] Migrations tested (up + down)

## Breaking Changes

None / describe if any.

## Related

Closes PROJ-xxx
```

### Review Requirements

- Minimum **1 approval** before merging to `develop`
- Minimum **2 approvals** before merging to `staging` or `main`
- All CI checks must pass (tests, lint, mypy, coverage)
- Author must not self-approve
- Resolve all review comments before merging

### Review Checklist (for reviewers)

- [ ] Does it follow the layered architecture?
- [ ] Are all functions fully type-annotated?
- [ ] Is business logic in the service layer (not controller/route)?
- [ ] Are domain exceptions used (not HTTP exceptions in services)?
- [ ] Is the UoW pattern used for mutations?
- [ ] Are sensitive fields absent from logs?
- [ ] Are new endpoints permission-checked?
- [ ] Are tests meaningful (not just coverage)?

---

## 5. Merge Strategy

### Feature → Develop

**Squash merge** — condenses all WIP commits into a single clean commit.

```bash
# Via GitHub/GitLab: "Squash and merge"
# The squashed commit message becomes the PR title
```

### Develop → Staging

**Merge commit** — preserves the integration history.

```bash
git checkout staging
git merge --no-ff develop -m "chore: merge develop into staging for release v1.2.0"
```

### Staging → Main

**Merge commit** — preserves the full audit trail to production.

```bash
git checkout main
git merge --no-ff staging -m "chore: release v1.2.0"
git tag -a v1.2.0 -m "Release v1.2.0"
```

### Hotfix → Main + Develop

```bash
# Merge into main first
git checkout main
git merge --no-ff hotfix/payment-null-pointer -m "fix: resolve null org_id in payment flow"
git tag -a v1.1.1 -m "Hotfix v1.1.1"

# Then bring the fix back to develop
git checkout develop
git cherry-pick <commit-hash>
```

### Never

- `git push --force` to `main`, `staging`, or `develop`
- Direct commits to `main` or `staging` (PRs only)
- Merge without passing CI

---

## 6. Branch Protection Rules

Configure in GitHub / GitLab repository settings.

### `main`

| Rule | Setting |
|------|---------|
| Require PR | ✅ Yes — no direct push |
| Required approvals | 2 |
| Dismiss stale reviews | ✅ Yes |
| Require status checks | ✅ tests, lint, mypy, coverage |
| Require branches up to date | ✅ Yes |
| Restrict who can push | Tech Leads only |
| Allow force push | ❌ Never |
| Allow deletion | ❌ Never |

### `staging`

| Rule | Setting |
|------|---------|
| Require PR | ✅ Yes |
| Required approvals | 1 |
| Require status checks | ✅ tests, lint, mypy |
| Allow force push | ❌ Never |

### `develop`

| Rule | Setting |
|------|---------|
| Require PR | ✅ Yes |
| Required approvals | 1 |
| Require status checks | ✅ tests, lint |
| Allow force push | ❌ Never |

---

## 7. Versioning & Tagging

### Semantic Versioning

```
v{MAJOR}.{MINOR}.{PATCH}
```

| Part | Increment When |
|------|---------------|
| `MAJOR` | Breaking API changes |
| `MINOR` | New backward-compatible features |
| `PATCH` | Backward-compatible bug fixes / hotfixes |

### Tagging

Tags are created on `main` only, after every production release:

```bash
git tag -a v1.2.0 -m "Release v1.2.0"
git push origin v1.2.0
```

### Changelog

Maintain a `CHANGELOG.md` using the Conventional Commits history:

```markdown
## [1.2.0] - 2026-03-26

### Added
- feat(users): user registration endpoint
- feat(auth): JWT refresh token rotation

### Fixed
- fix(users): duplicate email on concurrent registration

### Changed
- refactor(uow): simplify savepoint management
```

---

## 8. Critical Rules

❌ **NEVER:**
- Force-push to `main`, `staging`, or `develop`
- Commit directly to `main` or `staging`
- Use `WIP` or `temp` as commit messages
- Merge a PR with failing CI checks
- Leave a branch open longer than 3 days without progress
- Rebase shared branches (`develop`, `staging`, `main`)

✅ **ALWAYS:**
- Branch from `develop` for features/fixes
- Use Conventional Commits format
- Squash merge feature branches into `develop`
- Tag every production release on `main`
- Delete branches after merging
- Bring hotfixes back to `develop` immediately
