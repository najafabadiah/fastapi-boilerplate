# {Project Name} - Scalability & Capacity Planning Guide

## Overview

This document provides guidance on scale projections, performance estimates, and capacity planning.
Replace placeholder values with your own measurements and projections as the application grows.

---

## Sizing Your Application

### Core Entity Estimates

| Entity | Estimated Count | Growth Rate | Notes |
|--------|----------------|-------------|-------|
| Users | ? | ? | Total registered users |
| Active Users (DAU) | ? | ? | Daily active users |
| {Primary Resource} | ? | ? | Domain-specific (e.g., orders, products) |

### Traffic Patterns

```
Peak requests/second = (DAU × avg_requests_per_session) / (seconds_in_peak_hour)
```

Example:
- 10,000 DAU × 50 requests/session = 500,000 requests/day
- Assuming 10% of traffic in peak hour: 50,000 requests/hour = ~14 req/s peak

---

## Database Capacity

### Row Growth Estimates

| Table | Monthly Growth | Retention Policy | Notes |
|-------|---------------|------------------|-------|
| users | +N/month | Indefinite | Soft-delete only |
| {primary_resource} | +N/month | {Policy} | {Notes} |
| audit_logs | +N/month | 90–365 days | Prune old records |

### Storage Estimates

**Per-row storage (approximate PostgreSQL):**
- Small row (5–10 columns): ~100–300 bytes
- Medium row (10–20 columns): ~300–800 bytes
- Large row with JSON fields: 1–10 KB

```
Table storage = row_count × avg_row_size × index_overhead_factor
Index overhead typically 1.5–3x raw row size
```

### Connection Pooling

Configure SQLAlchemy async connection pool based on workload:

```python
# app/config.py
SQLALCHEMY_ENGINE_OPTIONS = {
    "pool_size": 10,        # Concurrent connections per worker
    "max_overflow": 20,     # Additional connections under load
    "pool_timeout": 30,     # Seconds to wait for a connection
    "pool_recycle": 3600,   # Recycle connections after 1 hour
    "pool_pre_ping": True,  # Verify connection health
}
```

**Pool sizing formula:**
```
pool_size = num_workers × avg_concurrent_db_ops_per_worker
```

For a FastAPI app with 4 workers handling mostly I/O-bound work:
- `pool_size = 4 × 5 = 20` base connections
- `max_overflow = 20` for burst capacity

---

## Caching Strategy

### Redis Cache Tiers

| Cache Layer | TTL | Use Case |
|-------------|-----|----------|
| Short-lived | 60s | Frequently-changing data (counts, states) |
| Medium-lived | 300s | User sessions, permissions |
| Long-lived | 3600s | Mostly-static data (roles, configs) |
| Indefinite | None | Static lookup tables (invalidate on write) |

### Cache Key Patterns

```python
# Global
f"user:{user_id}:profile"
f"roles:all"

# Entity-specific (add your patterns here)
f"{entity}:{entity_id}"
f"{entity}:list:page:{page}"
```

---

## API Rate Limiting

| Tier | Limit | Window | Notes |
|------|-------|--------|-------|
| Default | 100 req | 1 minute | Standard authenticated users |
| Elevated | 500 req | 1 minute | Trusted integrations |
| Admin | 1000 req | 1 minute | Internal platform operations |
| Global (per IP) | 200 req | 1 minute | Unauthenticated abuse prevention |

Adjust limits based on observed usage patterns and infrastructure capacity.

---

## Performance Targets

### Response Time SLOs

| Endpoint Type | P50 Target | P95 Target | P99 Target |
|---------------|-----------|-----------|-----------|
| Simple GET (cached) | < 20ms | < 50ms | < 100ms |
| Simple GET (DB) | < 50ms | < 150ms | < 300ms |
| List with pagination | < 100ms | < 300ms | < 500ms |
| Write operation | < 100ms | < 300ms | < 500ms |
| Complex workflow | < 200ms | < 500ms | < 1000ms |

### Database Query Targets

| Query Type | Target | Action if Exceeded |
|------------|--------|-------------------|
| Primary key lookup | < 5ms | Already optimal |
| Indexed lookup | < 10ms | Review indexes |
| Paginated list | < 50ms | Add composite index |
| Aggregation | < 100ms | Add materialized view |
| Full-text search | < 200ms | Add full-text index |

---

## Scaling Milestones

### Phase 1: Single Server (0–{N1} users)

- Single FastAPI app process (1–2 workers)
- Single PostgreSQL instance
- Redis for caching (optional but recommended)
- No special scaling needed

### Phase 2: Horizontal Scaling ({N1}–{N2} users)

- Multiple FastAPI workers behind load balancer
- PostgreSQL with read replicas for query offloading
- Redis for session and rate limiting state
- Consider async task queue (Celery/ARQ) for background jobs

### Phase 3: High Scale ({N2}+ users)

- Auto-scaling worker fleet
- PostgreSQL connection pooler (PgBouncer)
- Read replica routing for read-heavy endpoints
- Caching layer with cache warming strategies
- Consider database sharding for multi-tenant data isolation

---

## Monitoring Checklist

### Application Metrics
- [ ] Request rate (req/s) by endpoint
- [ ] Response time percentiles (P50, P95, P99)
- [ ] Error rate by status code
- [ ] Active connections

### Database Metrics
- [ ] Connection pool utilization
- [ ] Query execution time by query type
- [ ] Table size growth rate
- [ ] Index hit ratio (target > 99%)
- [ ] Lock wait time

### Infrastructure Metrics
- [ ] CPU utilization per worker
- [ ] Memory utilization
- [ ] Network I/O
- [ ] Disk I/O (for database server)

---

## Capacity Planning Process

1. **Measure current baseline**: Instrument the running application before projecting.
2. **Project 6-month growth**: Apply expected growth rate to current measurements.
3. **Identify bottlenecks**: Which resource (CPU, memory, DB connections, disk) hits limits first?
4. **Plan scaling actions**: Add replicas, tune pool sizes, add indexes, or introduce caching.
5. **Run load tests**: Validate projections with `locust` or `k6` before production scaling events.

```bash
# Example: Run locust load test
locust -f tests/load/locustfile.py --headless -u 100 -r 10 --run-time 60s
```
