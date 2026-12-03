# Cost Optimization Patterns

> Aligned with the [Microsoft Azure Well-Architected Framework — Cost Optimization pillar](https://learn.microsoft.com/en-us/azure/well-architected/cost-optimization/design-patterns).
>
> Reference patterns for Aldo (Architect Buddy) when designing resource-efficient systems.
> Use these patterns to maximise infrastructure utilisation, right-size connection pools,
> reduce unnecessary compute through caching, and protect backend resources with rate limiting.

---

## Caching Strategy

### Context & forces

Repeated reads to slow data sources (databases, external APIs) waste resources and increase latency. Caching introduces stale data risk — the acceptable staleness depends on the use case. Different patterns (cache-aside, read-through, write-through) offer different consistency guarantees.

### Decision

Use cache-aside as the default pattern. The application checks the cache first, fetches from the source on miss, and populates the cache. Use write-through for data that must be immediately consistent in cache.

### Trade-offs

| Pro | Con |
|-----|-----|
| Cache-aside: application controls cache population logic | Cache-aside: cache miss + source read + cache write = 3 operations |
| Read-through: transparent to application code | Read-through: cache provider must understand source schema |
| Write-through: cache always consistent with source | Write-through: write latency increases (write to both) |
| TTL provides bounded staleness guarantee | TTL too low = cache thrashing; too high = stale data served |

### When to use

- Read-heavy workloads with data that changes infrequently
- Expensive computations or aggregations accessed repeatedly
- External API calls with rate limits (cache reduces call volume)
- Session/user data accessed on every request

### When NOT to use

- Write-heavy workloads where cache invalidation dominates
- Data requiring strong real-time consistency (financial balances)
- Large datasets with uniform access patterns (no hot keys)
- When cache infrastructure cost exceeds the DB scaling cost

### Worked example

```python
from redis.asyncio import Redis
from typing import Callable, TypeVar
import json

T = TypeVar("T")

class CacheAside:
    def __init__(self, redis: Redis, default_ttl: int = 300):
        self._redis = redis
        self._default_ttl = default_ttl

    async def get_or_fetch(
        self, key: str, fetch_fn: Callable[[], T], ttl: int | None = None
    ) -> T:
        cached = await self._redis.get(key)
        if cached:
            return json.loads(cached)

        value = await fetch_fn()
        await self._redis.set(key, json.dumps(value), ex=ttl or self._default_ttl)
        return value

    async def invalidate(self, key: str):
        await self._redis.delete(key)

# Usage
cache = CacheAside(redis)
product = await cache.get_or_fetch(
    key=f"product:{product_id}",
    fetch_fn=lambda: product_repo.get_by_id(product_id),
    ttl=600,  # 10 minutes
)
```

### Related ADR template

```markdown
# ADR-XXX: Caching Strategy for [Service/Data]

## Status: [Proposed | Accepted]
## Context: [Describe read volume, latency requirement, acceptable staleness]
## Decision: Cache-aside with Redis, TTL = [N] seconds
## Consequences:
- Cache miss adds ~[X]ms (Redis round-trip + source fetch + cache write)
- Explicit invalidation on writes to [ENTITY]
- Cache size estimated at [X] MB based on [N] hot keys × avg payload
- Monitoring: cache hit ratio alert below [X]%
```

---

## Connection Pool Management

### Context & forces

Database connections are expensive to create (TCP handshake, TLS negotiation, authentication). Creating a connection per request causes latency spikes and risks exhausting database connection limits. Too large a pool wastes resources and can overwhelm the database.

### Decision

Use a bounded connection pool with health checks, minimum idle connections, and leak detection via checkout timeout alerts.

### Trade-offs

| Pro | Con |
|-----|-----|
| Amortized connection creation cost | Pool exhaustion under load causes request queuing |
| Bounded resource usage on database server | Misconfigured pool size degrades performance (too small or too large) |
| Health checks prevent using dead connections | Health check queries add slight overhead |
| Leak detection catches unreturned connections | Checkout timeout can mask real contention issues |

### When to use

- Any application connecting to relational databases
- Connection-oriented protocols (PostgreSQL, MySQL, Redis)
- Services with variable request load (pool absorbs bursts)

### When NOT to use

- Serverless functions with very short lifetimes (use connection proxy like PgBouncer)
- Connection-less protocols (HTTP with keep-alive handled by client library)
- Single-use batch scripts (one connection suffices)

### Worked example

```python
# SQLAlchemy async pool configuration
from sqlalchemy.ext.asyncio import create_async_engine
from sqlalchemy.pool import AsyncAdaptedQueuePool

engine = create_async_engine(
    "postgresql+asyncpg://user:pass@host/db",
    pool_size=20,              # Steady-state connections
    max_overflow=10,           # Burst capacity above pool_size
    pool_timeout=5,            # Seconds to wait for connection before error
    pool_recycle=1800,         # Recreate connections older than 30 min
    pool_pre_ping=True,        # Health check before checkout
)

# Pool sizing formula:
# pool_size = (concurrent_requests × avg_query_time) / target_response_time
# Example: 100 RPS × 50ms avg query = 5 connections needed for steady state
# Add headroom: pool_size = 10, max_overflow = 10
```

### Related ADR template

```markdown
# ADR-XXX: Connection Pool Configuration for [Service]

## Status: [Proposed | Accepted]
## Context: [Describe connection exhaustion incidents or scaling needs]
## Decision: Bounded pool with [N] steady + [M] overflow connections
## Consequences:
- Pool size: [N] (calculated from [FORMULA])
- Health check: pool_pre_ping enabled
- Leak detection: timeout at [X]s with alert
- Recycle: connections refreshed every [X] minutes
- Monitoring: pool utilization, checkout wait time, overflow count
```

---

## Rate Limiting

### Context & forces

APIs must protect backend resources from abuse, ensure fair usage across tenants, and provide predictable performance. Without rate limiting, a single misbehaving client can degrade service for all consumers.

### Decision

Implement token-bucket rate limiting at the API gateway layer, with per-tenant quotas. Communicate limits via standard response headers.

### Trade-offs

| Pro | Con |
|-----|-----|
| Protects backend from cascading overload | Adds latency (counter lookup per request) |
| Fair multi-tenant resource sharing | Complex to tune — too strict loses revenue, too lax risks outages |
| Standard headers enable client-side back-pressure | Distributed rate limiting requires shared state (Redis) |
| Burst tolerance via token bucket | Clock skew in distributed counters can cause inconsistency |

### When to use

- Any API exposed to external consumers
- Multi-tenant SaaS platforms
- Internal APIs where one service can generate unbounded traffic

### When NOT to use

- Internal service mesh with circuit breakers already in place
- Batch/ETL pipelines with pre-negotiated throughput
- Development/staging environments (adds debugging friction)

### Worked example

```python
# Response headers (standard convention)
# X-RateLimit-Limit: 1000        (requests per window)
# X-RateLimit-Remaining: 742     (requests left in window)
# X-RateLimit-Reset: 1625097600  (Unix timestamp when window resets)
# Retry-After: 30                (seconds, on 429 response)

from fastapi import Request, Response
from redis.asyncio import Redis

async def rate_limit_middleware(request: Request, call_next):
    tenant_id = request.headers.get("X-Tenant-ID", "anonymous")
    key = f"ratelimit:{tenant_id}:{window_key()}"
    
    current = await redis.incr(key)
    if current == 1:
        await redis.expire(key, 60)  # 1-minute window
    
    limit = get_tenant_limit(tenant_id)
    if current > limit:
        return Response(
            status_code=429,
            headers={"Retry-After": str(seconds_until_reset())},
        )
    
    response = await call_next(request)
    response.headers["X-RateLimit-Limit"] = str(limit)
    response.headers["X-RateLimit-Remaining"] = str(max(0, limit - current))
    response.headers["X-RateLimit-Reset"] = str(window_reset_timestamp())
    return response
```

### Related ADR template

```markdown
# ADR-XXX: Rate Limiting Strategy

## Status: [Proposed | Accepted]
## Context: [Describe abuse scenario or SLA requirement]
## Decision: Token-bucket at gateway, per-tenant quotas, standard headers
## Consequences:
- Default limit: [N] requests/minute per tenant
- Premium tiers get [M] requests/minute
- 429 responses include Retry-After header
- Monitoring alert when any tenant sustains >80% utilization
```
