# Operational Excellence Patterns

> Aligned with the [Microsoft Azure Well-Architected Framework — Operational Excellence pillar](https://learn.microsoft.com/en-us/azure/well-architected/operational-excellence/design-patterns).
>
> Reference patterns for Aldo (Architect Buddy) when designing maintainable, observable,
> and evolvable systems. Use these patterns to standardise error handling, manage API
> lifecycle, automate schema changes, centralise cross-cutting concerns, and decouple
> services for independent evolution.

---

## Shared Error Model

### Context & forces

Every API endpoint can fail. Without a shared error contract, clients implement ad-hoc parsing per endpoint, error messages leak implementation details, and observability tooling cannot aggregate failures uniformly.

### Decision

Adopt a single `ErrorResponse` envelope based on RFC 9457 Problem Details (which obsoletes RFC 7807; same members, plus a registry of problem types), extended with a stable machine-readable error code and a correlation ID.

### Trade-offs

| Pro | Con |
|-----|-----|
| Clients parse one schema for all errors | Requires discipline — every service must conform |
| Stable codes enable programmatic retry logic | Initial overhead defining the error code taxonomy |
| Correlation ID links frontend → backend traces | Extra payload bytes on every error response |
| Extensible `details` field for validation errors | Risk of stuffing too much into `details` |

### When to use

- Any public-facing or internal REST/HTTP API
- When multiple teams consume the same API surface
- When you need machine-readable error classification for automated retries

### When NOT to use

- Internal gRPC services where status codes + metadata suffice
- Fire-and-forget event publishing (no synchronous response)
- Prototyping/hackathon code where iteration speed trumps contract stability

### Worked example

```python
# schemas/error.py
from pydantic import BaseModel
from typing import Optional

class ErrorDetail(BaseModel):
    field: str
    message: str
    code: str

class ErrorResponse(BaseModel):
    type: str = "about:blank"          # RFC 9457 type URI
    title: str                          # Human-readable summary
    status: int                         # HTTP status code
    error_code: str                     # Stable machine code e.g. "PAYMENT_DECLINED"
    detail: Optional[str] = None        # Extended explanation
    instance: Optional[str] = None      # Request path
    correlation_id: str                 # Trace correlation
    errors: list[ErrorDetail] = []      # Validation sub-errors

# Usage in FastAPI
from fastapi import Request
from fastapi.responses import JSONResponse

async def global_exception_handler(request: Request, exc: Exception):
    return JSONResponse(
        status_code=500,
        content=ErrorResponse(
            title="Internal Server Error",
            status=500,
            error_code="INTERNAL_ERROR",
            correlation_id=request.state.correlation_id,
        ).model_dump(),
    )
```

### Related ADR template

```markdown
# ADR-XXX: Adopt Shared Error Model

## Status: [Proposed | Accepted | Deprecated]
## Context: [Describe current error inconsistency across services]
## Decision: Adopt RFC 9457 + stable error codes as defined in framework/patterns/operational-excellence.md
## Consequences:
- All services MUST return ErrorResponse on 4xx/5xx
- Error code taxonomy maintained in [LINK]
- Migration plan for existing endpoints: [PLAN]
```

---

## API Versioning

### Context & forces

APIs evolve. Breaking changes (field removal, type changes, behavioral shifts) must not silently break existing consumers. The versioning strategy must balance discoverability, routing simplicity, and deprecation signaling.

### Decision

Use URI-path versioning (`/v1/`, `/v2/`) for major breaking changes. Use additive evolution (new optional fields) for non-breaking changes within a version.

### Trade-offs

| Pro | Con |
|-----|-----|
| Immediately visible in URL — easy to route and cache | Proliferates URI namespaces |
| Load balancers and gateways can split by path | Temptation to "just bump the version" for minor changes |
| No custom header negotiation needed | Clients must update base URL on migration |
| Clear deprecation lifecycle per version | Multiple version codepaths increase maintenance |

### When to use

- Public APIs with third-party consumers you cannot coordinate
- Platform APIs consumed by multiple internal teams on different release cadences
- When you expect fewer than 3-4 major versions over 5 years

### When NOT to use

- Internal microservice-to-microservice calls where schema registries handle evolution
- GraphQL APIs (use schema evolution and `@deprecated` directive instead)
- Rapidly iterating pre-GA APIs (use feature flags over versioning)

### Worked example

```yaml
# Deprecation lifecycle communicated via response headers
Sunset: Sat, 01 Mar 2026 00:00:00 GMT
Deprecation: true
Link: </v2/orders>; rel="successor-version"
```

```python
# FastAPI router versioning
from fastapi import APIRouter

v1_router = APIRouter(prefix="/v1")
v2_router = APIRouter(prefix="/v2")

@v1_router.get("/orders")
async def list_orders_v1():
    """Deprecated — returns flat structure."""
    ...

@v2_router.get("/orders")
async def list_orders_v2():
    """Returns nested structure with pagination metadata."""
    ...
```

### Related ADR template

```markdown
# ADR-XXX: API Versioning Strategy

## Status: [Proposed | Accepted]
## Context: [Describe upcoming breaking change and consumer landscape]
## Decision: URI-path versioning with Sunset/Deprecation headers
## Consequences:
- Major versions get 12-month deprecation window
- Minor/non-breaking changes are additive within a version
- Gateway routes traffic by path prefix
```

---

## Database Migration Strategy

### Context & forces

Schema changes are inevitable. Applying them manually is error-prone, unauditable, and unrepeatable. Migrations must be version-controlled, applied in order, and safe to run against production databases without downtime.

### Decision

Use versioned, sequential migration files managed by a migration tool (Alembic, Flyway, golang-migrate). Each migration is forward-only in production; rollbacks are new forward migrations that reverse the change.

### Trade-offs

| Pro | Con |
|-----|-----|
| Schema changes are auditable and repeatable | Migration ordering conflicts in parallel development |
| Automated apply in CI/CD pipelines | Large data migrations can be slow and lock tables |
| Rollback-by-new-migration avoids risky down scripts | Requires careful review for backward compatibility |
| Supports zero-downtime with expand-contract pattern | Team discipline needed to avoid breaking migrations |

### When to use

- Any production database with schema changes over time
- CI/CD pipelines that must apply schema changes automatically
- Multi-environment deployments (dev → staging → prod)
- Teams larger than one person (coordination needed)

### When NOT to use

- Schema-less databases where schema is in application code
- Ephemeral databases recreated from scratch on each deploy
- Personal development databases (direct SQL is faster for iteration)

### Worked example

```python
# Alembic migration — zero-downtime column addition (expand phase)
"""Add email_verified column to users table

Revision ID: a1b2c3d4
"""
from alembic import op
import sqlalchemy as sa

def upgrade():
    # Phase 1: Add nullable column (non-blocking)
    op.add_column("users", sa.Column("email_verified", sa.Boolean(), nullable=True))
    
    # Phase 2 (separate migration after backfill): Set default and make non-null
    # op.alter_column("users", "email_verified", nullable=False, server_default=sa.false())

def downgrade():
    op.drop_column("users", "email_verified")

# Zero-downtime pattern (expand-contract):
# 1. EXPAND:  Add column as nullable (this migration)
# 2. MIGRATE: Backfill data in batches (separate script, not in migration)
# 3. CODE:    Deploy app reading new column
# 4. CONTRACT: Make column NOT NULL (future migration)
```

### Related ADR template

```markdown
# ADR-XXX: Database Migration Strategy

## Status: [Proposed | Accepted]
## Context: [Describe schema change frequency, downtime tolerance]
## Decision: Versioned migrations with [TOOL], expand-contract for breaking changes
## Consequences:
- All schema changes via migration files — no manual DDL in production
- Breaking changes follow expand-contract over minimum 2 deployments
- Migration CI gate: must pass against copy of production schema
- Rollback strategy: new forward migration (no down scripts in prod)
```

---

## API Gateway

### Context & forces

Clients shouldn't need to know the topology of backend microservices, manage multiple authentication flows, or handle cross-cutting concerns like rate limiting and request transformation. Without a gateway, every service duplicates auth validation, logging, and protocol handling.

### Decision

Place an API gateway at the edge that handles routing, authentication, rate limiting, and request/response transformation. Backend services trust the gateway's validated identity tokens.

### Trade-offs

| Pro | Con |
|-----|-----|
| Single entry point simplifies client integration | Single point of failure (must be highly available) |
| Auth offloaded — backends trust gateway-validated tokens | Added network hop increases latency |
| Cross-cutting concerns (logging, rate limiting) in one place | Risk of becoming a "kitchen sink" with business logic |
| Protocol translation (REST → gRPC, aggregation) | Configuration complexity grows with number of routes |
| Unified observability and access logging | Team ownership ambiguity (platform vs feature team) |

### When to use

- Public-facing APIs with multiple backend services
- When clients need a stable URL structure decoupled from backend topology
- Multi-protocol environments (REST external, gRPC internal)
- When authentication must be enforced consistently across all services

### When NOT to use

- Single backend service (reverse proxy suffices)
- Service-to-service communication (use service mesh instead)
- When gateway would duplicate logic that belongs in the service
- Extremely latency-sensitive paths where every millisecond matters

### Worked example

```yaml
# Kong/APISIX-style declarative gateway configuration
services:
  - name: order-service
    url: http://order-service.internal:8080
    routes:
      - name: orders-api
        paths: ["/v1/orders", "/v2/orders"]
        methods: ["GET", "POST", "PUT"]
    plugins:
      - name: jwt-auth
        config:
          key_claim_name: kid
          claims_to_verify: [exp]
      - name: rate-limiting
        config:
          policy: redis
          limit_by: consumer
          second: 100
      - name: request-transformer
        config:
          add:
            headers:
              - "X-Internal-Caller:gateway"
              - "X-Request-ID:$(uuid)"
      - name: correlation-id
        config:
          header_name: X-Correlation-ID
          generator: uuid

  - name: user-service
    url: http://user-service.internal:8080
    routes:
      - name: users-api
        paths: ["/v1/users"]
    plugins:
      - name: jwt-auth
      - name: ip-restriction
        config:
          allow: ["10.0.0.0/8"]
```

### Related ADR template

```markdown
# ADR-XXX: API Gateway for [Platform/Product]

## Status: [Proposed | Accepted]
## Context: [Describe client complexity, auth duplication, or routing needs]
## Decision: [Kong / AWS API Gateway / Azure APIM / Envoy] as edge gateway
## Consequences:
- All public traffic enters through gateway — no direct backend access
- Auth: JWT validation at gateway, claims forwarded in headers
- Rate limiting: [N] req/s per consumer tier
- Gateway HA: [N] replicas across [M] availability zones
- Team ownership: platform team owns gateway config; service teams own route definitions
```

---

## Event-Driven Architecture

### Context & forces

Synchronous point-to-point communication creates tight coupling — the caller must know the callee, wait for its response, and handle its failures. As the number of interested parties grows, the producer accumulates knowledge of all consumers. Changes ripple across service boundaries.

### Decision

Publish domain events to a shared event bus/broker. Interested services subscribe independently. Events are immutable facts about something that happened, not commands to do something.

### Trade-offs

| Pro | Con |
|-----|-----|
| Loose coupling — publisher doesn't know subscribers | Eventual consistency (no immediate confirmation of side effects) |
| New consumers added without changing producer | Debugging distributed flows requires distributed tracing |
| Natural audit trail of what happened and when | Event schema evolution requires careful versioning |
| Horizontal scaling of consumers independently | Message ordering guarantees vary by broker technology |
| Temporal decoupling — consumer processes at own pace | Increased infrastructure complexity (broker, DLQ, monitoring) |

### When to use

- Multiple services need to react to the same business event
- You need temporal decoupling (producer doesn't wait for consumer)
- Event history itself has business value (analytics, replays)
- Systems cross organizational/team boundaries

### When NOT to use

- When you need synchronous confirmation (use request/response)
- Simple two-service interaction with no fan-out
- When strong ordering across all events is required (use a single-writer pattern)
- Prototyping where the overhead of a broker isn't justified

### Worked example

```python
# Event schema (versioned)
from pydantic import BaseModel
from datetime import datetime

class OrderCompletedV1(BaseModel):
    event_type: str = "order.completed"
    event_version: int = 1
    event_id: str          # Unique for deduplication
    timestamp: datetime
    order_id: str
    customer_id: str
    total_amount: float
    currency: str
    items: list[dict]

# Publisher (order service)
class OrderService:
    async def complete_order(self, order_id: str):
        order = await self.repo.get(order_id)
        order.complete()
        await self.repo.save(order)
        
        event = OrderCompletedV1(
            event_id=str(uuid4()),
            timestamp=datetime.utcnow(),
            order_id=order.id,
            customer_id=order.customer_id,
            total_amount=order.total,
            currency=order.currency,
            items=[item.to_dict() for item in order.items],
        )
        await self.event_bus.publish("orders", event)

# Subscriber (inventory service) — completely decoupled
class InventoryEventHandler:
    async def on_order_completed(self, event: OrderCompletedV1):
        for item in event.items:
            await self.stock_repo.decrement(item["sku"], item["quantity"])

# Schema evolution: add field with default (backward compatible)
class OrderCompletedV2(OrderCompletedV1):
    event_version: int = 2
    shipping_method: str = "standard"  # New field with default
```

### Related ADR template

```markdown
# ADR-XXX: Event-Driven Communication for [Domain Events]

## Status: [Proposed | Accepted]
## Context: [Describe coupling between producer and N consumers]
## Decision: Publish [EVENT] to [BROKER], consumers subscribe independently
## Consequences:
- Broker: [Kafka / RabbitMQ / Azure Service Bus]
- Schema registry: [Confluent / custom JSON schema validation]
- Ordering guarantee: per-partition by [PARTITION_KEY]
- Event retention: [N] days
- Consumer groups: [LIST consumers and their group IDs]
```

---

## Webhook Pattern

### Context & forces

Consumers need real-time notification when events occur in your system, but polling is wasteful and introduces latency. Webhooks push events to consumer-registered URLs, but the consumer's endpoint may be down, slow, or return errors. You need delivery guarantees without becoming tightly coupled to consumer availability.

### Decision

Implement webhooks with at-least-once delivery, exponential retry for failed deliveries, and HMAC signature verification for payload authenticity.

### Trade-offs

| Pro | Con |
|-----|-----|
| Real-time push eliminates polling waste | Consumer endpoint unavailability requires retry infrastructure |
| Consumer controls their receiving URL | Retry storms if consumer is down for extended periods |
| HMAC signatures prevent spoofing | Secret rotation requires coordination with consumers |
| Industry-standard integration pattern | Payload size limits and timeout constraints on delivery |
| Consumers don't need SDK — just an HTTP endpoint | Ordering not guaranteed across retries |

### When to use

- Notifying external/third-party systems of events in your platform
- Replacing polling-based integrations
- Event notification where consumer controls processing (not a queue)
- Platform/SaaS integrations (Stripe, GitHub, Shopify model)

### When NOT to use

- Internal service-to-service communication (use message broker)
- When you need guaranteed ordering (use ordered queue)
- High-frequency events (>100/sec) — webhooks don't scale well per-consumer
- When consumer cannot expose a public HTTPS endpoint

### Worked example

```python
import hmac
import hashlib
import httpx
from datetime import datetime

class WebhookDelivery:
    def __init__(self, http_client: httpx.AsyncClient):
        self._client = http_client

    async def deliver(self, subscription: WebhookSubscription, event: dict) -> bool:
        payload = json.dumps(event, default=str).encode()
        timestamp = str(int(datetime.utcnow().timestamp()))
        
        # HMAC signature
        signature_input = f"{timestamp}.{payload.decode()}"
        signature = hmac.new(
            subscription.secret.encode(),
            signature_input.encode(),
            hashlib.sha256,
        ).hexdigest()
        
        headers = {
            "Content-Type": "application/json",
            "X-Webhook-Signature": f"t={timestamp},v1={signature}",
            "X-Webhook-ID": event["event_id"],
        }
        
        try:
            resp = await self._client.post(
                subscription.url, content=payload, headers=headers, timeout=10.0
            )
            return 200 <= resp.status_code < 300
        except httpx.RequestError:
            return False

# Retry schedule: 30s, 5m, 30m, 2h, 12h (then DLQ)
RETRY_DELAYS = [30, 300, 1800, 7200, 43200]
```

### Related ADR template

```markdown
# ADR-XXX: Webhook Delivery System

## Status: [Proposed | Accepted]
## Context: [Describe consumer integration needs and polling elimination]
## Decision: At-least-once webhook delivery with HMAC-SHA256 signatures
## Consequences:
- Delivery timeout: [X]s per attempt
- Retry schedule: [30s, 5m, 30m, 2h, 12h] — then disable subscription
- Signature: HMAC-SHA256 with per-subscription secret
- Consumer must respond 2xx within timeout to acknowledge
- Event types: [LIST webhook event types]
- Admin UI: delivery logs, manual retry, subscription management
```
