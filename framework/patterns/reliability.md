# Reliability Patterns

> Aligned with the [Microsoft Azure Well-Architected Framework — Reliability pillar](https://learn.microsoft.com/en-us/azure/well-architected/reliability/design-patterns).
>
> Reference patterns for Aldo (Architect Buddy) when designing fault-tolerant, self-healing
> systems. Use these patterns to ensure services degrade gracefully, recover autonomously,
> handle retries safely, and communicate health status accurately.

---

## Circuit Breaker

### Context & forces

When a downstream dependency fails, continuing to send requests wastes resources, increases latency (waiting for timeouts), and can cascade failure upstream. The system needs a mechanism to detect sustained failure and "trip" to avoid pointless calls, while periodically testing recovery.

### Decision

Implement a circuit breaker with three states: Closed (normal flow), Open (fast-fail all requests), and Half-Open (allow limited probe requests to test recovery).

### Trade-offs

| Pro | Con |
|-----|-----|
| Prevents cascading failure to upstream callers | Adds state management complexity |
| Fast-fails preserve resources during outages | Threshold tuning is non-trivial (too sensitive = flapping) |
| Self-healing — automatically tests recovery | Open state means temporary feature degradation |
| Provides clear signal for monitoring/alerting | Per-dependency circuit adds memory overhead |
| Protects slow dependencies from being overwhelmed | Half-open probe can delay recovery detection |

### When to use

- Calling external services or APIs with variable reliability
- Database connections that may become unresponsive
- Any dependency where failure is transient and recoverable
- High-throughput services where timeout accumulation causes thread exhaustion

### When NOT to use

- In-process function calls (use error handling instead)
- Dependencies that fail permanently (circuit never closes — use feature flags)
- Fire-and-forget async messaging (message broker handles retry)
- When the fallback IS the dependency (circular protection)

### Worked example

```python
import time
from enum import Enum
from dataclasses import dataclass, field

class CircuitState(Enum):
    CLOSED = "closed"
    OPEN = "open"
    HALF_OPEN = "half_open"

@dataclass
class CircuitBreaker:
    failure_threshold: int = 5
    recovery_timeout: float = 30.0  # seconds before trying half-open
    success_threshold: int = 3       # successes needed to close from half-open
    
    _state: CircuitState = field(default=CircuitState.CLOSED, init=False)
    _failure_count: int = field(default=0, init=False)
    _success_count: int = field(default=0, init=False)
    _last_failure_time: float = field(default=0, init=False)

    async def call(self, func, *args, **kwargs):
        if self._state == CircuitState.OPEN:
            if time.time() - self._last_failure_time >= self.recovery_timeout:
                self._state = CircuitState.HALF_OPEN
                self._success_count = 0
            else:
                raise CircuitOpenError(f"Circuit open, retry after {self.recovery_timeout}s")

        try:
            result = await func(*args, **kwargs)
            self._on_success()
            return result
        except Exception as e:
            self._on_failure()
            raise

    def _on_success(self):
        if self._state == CircuitState.HALF_OPEN:
            self._success_count += 1
            if self._success_count >= self.success_threshold:
                self._state = CircuitState.CLOSED
                self._failure_count = 0
        else:
            self._failure_count = 0

    def _on_failure(self):
        self._failure_count += 1
        self._last_failure_time = time.time()
        if self._failure_count >= self.failure_threshold:
            self._state = CircuitState.OPEN
```

### Related ADR template

```markdown
# ADR-XXX: Circuit Breaker for [Dependency Name]

## Status: [Proposed | Accepted]
## Context: [Describe failure pattern — timeouts, error spikes, cascading impact]
## Decision: Circuit breaker with [N] failure threshold, [X]s recovery timeout
## Consequences:
- Open circuit returns fallback/error within <1ms
- Half-open allows [M] probe requests before closing
- Dashboard shows circuit state per dependency
- Alert fires on circuit open event
```

---

## Retry with Exponential Backoff

### Context & forces

Transient failures (network blips, temporary overload, connection resets) resolve themselves within seconds. Immediate retry may hit the same failure; aggressive retry amplifies load on an already-struggling dependency (thundering herd). A systematic backoff strategy gives the downstream time to recover.

### Decision

Retry failed requests with exponential backoff and full jitter. Cap the maximum number of retries. Only retry idempotent operations or operations protected by idempotency keys.

### Trade-offs

| Pro | Con |
|-----|-----|
| Recovers from transient failures transparently | Increases end-to-end latency for failed requests |
| Jitter prevents thundering herd on recovery | Total retry time can exceed user patience (set timeout budget) |
| Exponential backoff reduces pressure on downstream | Retrying non-idempotent operations risks duplication |
| Configurable per-dependency based on SLA | Hides persistent failures behind retry delay |

### When to use

- Network calls to external APIs with known transient failure modes
- Database connections that may be temporarily unavailable
- Queue message processing where redelivery is acceptable
- Any call protected by an idempotency key

### When NOT to use

- Non-idempotent operations without idempotency keys (risk of duplication)
- Validation errors / 4xx responses (retrying won't fix bad input)
- When total retry budget exceeds the user's patience threshold
- Circuit is already open (retry would be pointless)

### Worked example

```python
import asyncio
import random
from typing import TypeVar, Callable

T = TypeVar("T")

async def retry_with_backoff(
    func: Callable[[], T],
    max_retries: int = 3,
    base_delay: float = 1.0,
    max_delay: float = 30.0,
    retryable_exceptions: tuple = (IOError, TimeoutError),
) -> T:
    for attempt in range(max_retries + 1):
        try:
            return await func()
        except retryable_exceptions as e:
            if attempt == max_retries:
                raise
            # Exponential backoff with full jitter
            delay = min(base_delay * (2 ** attempt), max_delay)
            jittered_delay = random.uniform(0, delay)
            await asyncio.sleep(jittered_delay)

# Usage
result = await retry_with_backoff(
    func=lambda: http_client.post(url, json=payload),
    max_retries=3,
    base_delay=0.5,
    retryable_exceptions=(httpx.TimeoutException, httpx.NetworkError),
)
```

### Related ADR template

```markdown
# ADR-XXX: Retry Strategy for [Service/Dependency]

## Status: [Proposed | Accepted]
## Context: [Describe transient failure rate and recovery time]
## Decision: Exponential backoff with jitter, max [N] retries, base delay [X]s
## Consequences:
- Max total retry time: ~[CALCULATED]s
- Only retryable error codes: [429, 500, 502, 503, 504]
- Non-idempotent calls require Idempotency-Key header
- Retry metrics: attempts histogram, exhaustion counter
```

---

## Bulkhead

### Context & forces

A single slow dependency can exhaust all available threads/connections, starving other healthy operations. Without isolation, failure in one area spreads to unrelated functionality sharing the same resource pool.

### Decision

Isolate critical dependencies into separate resource pools (thread pools, connection pools, semaphores). Each pool has a bounded capacity — when exhausted, new requests to that dependency fail fast without affecting others.

### Trade-offs

| Pro | Con |
|-----|-----|
| Failure isolation — one slow dependency doesn't starve others | Resource fragmentation (less efficient than shared pools) |
| Predictable resource allocation per dependency | More pools to configure and monitor |
| Fast-fail when pool exhausted (no queuing) | Over-partitioning reduces burst capacity |
| Clearer capacity planning per dependency | Requires understanding of per-dependency load profiles |

### When to use

- Services calling multiple downstream dependencies with different reliability profiles
- When one dependency has historically caused global outages
- High-value operations that must remain available regardless of other failures
- Multi-tenant systems where one tenant's traffic shouldn't impact others

### When NOT to use

- Services with a single downstream dependency (circuit breaker suffices)
- Very low traffic services where resource exhaustion is unlikely
- Stateless compute with horizontal auto-scaling (scale out instead)
- When the overhead of multiple pools exceeds the isolation benefit

### Worked example

```python
import asyncio
from contextlib import asynccontextmanager

class Bulkhead:
    def __init__(self, name: str, max_concurrent: int, max_wait: float = 5.0):
        self.name = name
        self._semaphore = asyncio.Semaphore(max_concurrent)
        self._max_wait = max_wait

    @asynccontextmanager
    async def acquire(self):
        try:
            await asyncio.wait_for(self._semaphore.acquire(), timeout=self._max_wait)
        except asyncio.TimeoutError:
            raise BulkheadFullError(
                f"Bulkhead '{self.name}' at capacity — request rejected"
            )
        try:
            yield
        finally:
            self._semaphore.release()

# Per-dependency bulkheads
payment_bulkhead = Bulkhead("payment-service", max_concurrent=10)
inventory_bulkhead = Bulkhead("inventory-service", max_concurrent=20)
email_bulkhead = Bulkhead("email-service", max_concurrent=5)

async def process_order(order):
    async with payment_bulkhead.acquire():
        payment = await payment_client.charge(order.total)
    
    async with inventory_bulkhead.acquire():
        await inventory_client.reserve(order.items)
```

### Related ADR template

```markdown
# ADR-XXX: Bulkhead Isolation for [Service Name]

## Status: [Proposed | Accepted]
## Context: [Describe incident where one dependency failure caused global impact]
## Decision: Semaphore-based bulkheads per downstream dependency
## Consequences:
- [Payment]: max 10 concurrent, 5s wait timeout
- [Inventory]: max 20 concurrent, 3s wait timeout
- [Email]: max 5 concurrent, 2s wait timeout (non-critical)
- BulkheadFull triggers fallback or 503
- Dashboard tracks per-bulkhead utilization and rejection rate
```

---

## Timeout

### Context & forces

Without explicit timeouts, a stalled downstream call blocks a thread/connection indefinitely, eventually exhausting the caller's resources. Different phases of a request (DNS, connection, TLS, read) can stall independently. Cascading services need a timeout budget that shrinks at each hop.

### Decision

Set explicit connection and read timeouts on every external call. Implement a timeout budget pattern where the total request deadline propagates through the call chain, shrinking at each service hop.

### Trade-offs

| Pro | Con |
|-----|-----|
| Prevents indefinite blocking on stalled calls | Too aggressive = false failures on slow-but-valid responses |
| Timeout budget prevents cascading over-waiting | Propagating deadlines adds header/context plumbing |
| Clear SLA boundary per dependency | Timeout ≠ cancellation — downstream may still process |
| Enables fast-fail for upstream callers | Different operations need different timeouts (not one-size-fits-all) |

### When to use

- Every HTTP, gRPC, or database call
- Multi-hop service chains where total latency matters
- User-facing requests with an SLA (e.g., <2s response time)
- Background jobs where you need bounded execution time

### When NOT to use

- Fire-and-forget async operations (timeout is meaningless)
- Streaming/long-poll connections (use heartbeats instead)
- Operations explicitly designed to be long-running (file uploads, ML inference)

### Worked example

```python
import httpx
import time
from contextvars import ContextVar

# Propagated timeout budget
request_deadline = ContextVar("request_deadline", default=None)

def remaining_budget() -> float | None:
    deadline = request_deadline.get()
    if deadline is None:
        return None
    remaining = deadline - time.monotonic()
    if remaining <= 0:
        raise TimeoutError("Request budget exhausted")
    return remaining

# Middleware sets the budget from incoming header or default
async def timeout_budget_middleware(request, call_next):
    budget = float(request.headers.get("X-Request-Timeout", "5.0"))
    request_deadline.set(time.monotonic() + budget)
    response = await call_next(request)
    return response

# Downstream call respects remaining budget
async def call_inventory(item_ids: list[str]):
    budget = remaining_budget()
    timeout = httpx.Timeout(
        connect=1.0,
        read=min(budget or 3.0, 3.0),  # Never exceed remaining budget
    )
    async with httpx.AsyncClient(timeout=timeout) as client:
        resp = await client.post("http://inventory/check", json=item_ids)
        return resp.json()
```

### Related ADR template

```markdown
# ADR-XXX: Timeout Strategy for [Service]

## Status: [Proposed | Accepted]
## Context: [Describe thread exhaustion incident or SLA requirement]
## Decision: Explicit timeouts + propagated deadline budget
## Consequences:
- Connection timeout: [X]ms for all external calls
- Read timeout: [Y]ms (dependency-specific)
- Total request budget: [Z]s propagated via X-Request-Timeout header
- Downstream calls calculate: min(own_timeout, remaining_budget)
- Timeout exceeded → log + metric + circuit breaker increment
```

---

## Fallback & Graceful Degradation

### Context & forces

When a dependency is unavailable, returning a 500 error to the user is the worst option. Many features can degrade gracefully — showing cached data, default values, or reduced functionality — rather than failing entirely. The key is deciding WHAT to degrade and HOW before the incident occurs.

### Decision

Define fallback strategies per dependency at design time. Use a hierarchy: cached value → static default → feature disabled. Feature flags control which degradation level is active.

### Trade-offs

| Pro | Con |
|-----|-----|
| Users see degraded experience instead of error pages | Stale/default data may mislead users if not clearly signaled |
| System remains partially available during outages | Fallback logic increases code complexity |
| Feature flags enable manual degradation before peak load | Testing all fallback paths requires chaos engineering |
| Preserves core user journeys during partial failures | Risk of "silent failure" — users don't know data is stale |

### When to use

- User-facing services where partial data is better than no data
- Non-critical features (recommendations, personalization) alongside critical ones
- Planned maintenance where you can pre-activate degraded mode
- Services with SLA requirements above 99.9%

### When NOT to use

- Financial transactions requiring strong consistency (better to fail than serve wrong data)
- Authentication/authorization flows (cannot "degrade" security)
- When stale data would cause downstream corruption
- Simple services with a single critical dependency (fail fast is clearer)

### Worked example

```python
from enum import Enum

class DegradationLevel(Enum):
    FULL = "full"           # All features available
    CACHED = "cached"       # Serve from cache, may be stale
    STATIC = "static"       # Serve hardcoded defaults
    DISABLED = "disabled"   # Feature hidden from UI

class ProductRecommendations:
    def __init__(self, rec_client, cache, feature_flags):
        self._client = rec_client
        self._cache = cache
        self._flags = feature_flags

    async def get_recommendations(self, user_id: str) -> RecommendationResponse:
        level = self._flags.get("recommendations_degradation", DegradationLevel.FULL)
        
        if level == DegradationLevel.DISABLED:
            return RecommendationResponse(items=[], degraded=True)
        
        if level == DegradationLevel.STATIC:
            return RecommendationResponse(items=POPULAR_ITEMS_FALLBACK, degraded=True)
        
        # Try live service
        try:
            result = await self._client.get_for_user(user_id)
            await self._cache.set(f"recs:{user_id}", result, ttl=3600)
            return RecommendationResponse(items=result, degraded=False)
        except (TimeoutError, ServiceUnavailableError):
            # Fallback to cache
            cached = await self._cache.get(f"recs:{user_id}")
            if cached:
                return RecommendationResponse(items=cached, degraded=True)
            # Final fallback — popular items
            return RecommendationResponse(items=POPULAR_ITEMS_FALLBACK, degraded=True)
```

### Related ADR template

```markdown
# ADR-XXX: Graceful Degradation for [Feature]

## Status: [Proposed | Accepted]
## Context: [Describe user impact when dependency X is unavailable]
## Decision: Tiered fallback — live → cached → static → disabled
## Consequences:
- Feature flag: [FLAG_NAME] controls degradation level
- Cache TTL for fallback data: [X] hours
- UI displays "data may be outdated" badge when degraded=true
- Runbook: manually set flag during planned maintenance
- Chaos test: monthly dependency kill → verify fallback activates
```

---

## Health Check Pattern

### Context & forces

Container orchestrators (Kubernetes), load balancers, and service meshes need to know if a service instance is alive (liveness) and ready to serve traffic (readiness). Conflating these causes either premature restarts or traffic routed to unhealthy instances.

### Decision

Expose separate `/health/live` and `/health/ready` endpoints. Liveness checks only the process itself. Readiness checks critical dependencies. An aggregated `/health` endpoint provides detailed status for dashboards.

### Trade-offs

| Pro | Con |
|-----|-----|
| Orchestrator can restart truly dead instances (liveness) | Dependency health checks add latency to readiness probe |
| Traffic routed only to ready instances (readiness) | Overly strict readiness = cascading removal during partial outages |
| Separate concerns prevent unnecessary restarts | Must carefully choose which dependencies block readiness |
| Aggregated status aids incident triage | Health endpoint itself becomes a monitoring target |

### When to use

- Any service deployed to Kubernetes or behind a load balancer
- Microservices with multiple downstream dependencies
- Services that need warm-up time after startup (cache priming, connection pool fill)
- Canary deployments where unhealthy canaries must be detected fast

### When NOT to use

- CLI tools or batch jobs (no long-running process to probe)
- Serverless functions (platform manages lifecycle)
- Services with no external dependencies (liveness alone suffices)

### Worked example

```python
from fastapi import APIRouter
from enum import Enum
from dataclasses import dataclass

class HealthStatus(str, Enum):
    HEALTHY = "healthy"
    DEGRADED = "degraded"
    UNHEALTHY = "unhealthy"

@dataclass
class DependencyHealth:
    name: str
    status: HealthStatus
    latency_ms: float | None = None
    message: str | None = None

health_router = APIRouter(prefix="/health")

@health_router.get("/live")
async def liveness():
    """Process is alive — only fails if runtime is corrupted."""
    return {"status": "ok"}

@health_router.get("/ready")
async def readiness(db=Depends(get_db), redis=Depends(get_redis)):
    """Ready to serve traffic — critical dependencies available."""
    checks = await asyncio.gather(
        check_db(db),
        check_redis(redis),
        return_exceptions=True,
    )
    all_healthy = all(c.status == HealthStatus.HEALTHY for c in checks if isinstance(c, DependencyHealth))
    status_code = 200 if all_healthy else 503
    return JSONResponse(
        status_code=status_code,
        content={"status": "ready" if all_healthy else "not_ready", "checks": [...]},
    )

@health_router.get("")
async def detailed_health():
    """Full health dashboard — not used by orchestrator probes."""
    return {
        "service": "order-service",
        "version": settings.APP_VERSION,
        "uptime_seconds": get_uptime(),
        "dependencies": await check_all_dependencies(),
    }

# Kubernetes deployment.yaml probe config:
# livenessProbe:
#   httpGet: { path: /health/live, port: 8080 }
#   initialDelaySeconds: 5
#   periodSeconds: 10
#   failureThreshold: 3
# readinessProbe:
#   httpGet: { path: /health/ready, port: 8080 }
#   initialDelaySeconds: 10
#   periodSeconds: 5
#   failureThreshold: 2
```

### Related ADR template

```markdown
# ADR-XXX: Health Check Design for [Service]

## Status: [Proposed | Accepted]
## Context: [Describe orchestration platform and health monitoring needs]
## Decision: Separate liveness/readiness probes + aggregated dashboard endpoint
## Consequences:
- /health/live: checks process heartbeat only (fast, no dependencies)
- /health/ready: checks [DB, Redis, critical-API] — blocks traffic on failure
- /health: full status with version, uptime, all dependency details
- Readiness failure threshold: [N] consecutive failures before removal
- Non-critical dependencies (email, analytics) excluded from readiness
```

---

## Idempotency Keys

### Context & forces

Network failures mean clients cannot distinguish "request lost" from "request processed but response lost." Retrying a non-idempotent operation (charge a card, create an order) risks duplication. GET/DELETE are naturally idempotent; POST/PUT with side effects are not.

### Decision

Require clients to supply an `Idempotency-Key` header (UUID v4) on mutating requests. The server stores the key → response mapping for a configurable window and replays the stored response on duplicate keys.

### Trade-offs

| Pro | Con |
|-----|-----|
| Safe retries without duplication | Requires server-side key storage (Redis/DB) |
| Client controls deduplication scope | Storage TTL must be tuned (too short = unsafe, too long = bloat) |
| Works across load-balanced instances | Race condition on concurrent identical keys needs locking |
| Industry-standard (Stripe, PayPal) | Adds latency for key lookup on every request |

### When to use

- Payment processing, order creation, resource provisioning
- Any POST endpoint where retry safety is required
- Webhook delivery from your system to consumers

### When NOT to use

- Read-only endpoints (GET is already safe)
- Endpoints that are naturally idempotent (PUT with full resource replacement)
- Internal batch pipelines with their own deduplication layer

### Worked example

```python
import hashlib
from fastapi import Header, HTTPException
from redis.asyncio import Redis

IDEMPOTENCY_TTL = 86400  # 24 hours

async def check_idempotency(
    redis: Redis,
    idempotency_key: str = Header(..., alias="Idempotency-Key"),
):
    cache_key = f"idempotency:{idempotency_key}"
    existing = await redis.get(cache_key)
    if existing:
        return json.loads(existing)  # Replay stored response
    return None

async def store_idempotency(redis: Redis, key: str, response: dict):
    cache_key = f"idempotency:{key}"
    await redis.set(cache_key, json.dumps(response), ex=IDEMPOTENCY_TTL)
```

### Related ADR template

```markdown
# ADR-XXX: Idempotency Keys for Mutating Endpoints

## Status: [Proposed | Accepted]
## Context: [Describe retry scenarios — payment double-charge, duplicate orders]
## Decision: Client-supplied Idempotency-Key header with server-side response caching
## Consequences:
- Redis cluster required for key storage
- TTL set to [DURATION] — documented in API reference
- Concurrent duplicate keys return 409 Conflict
```
