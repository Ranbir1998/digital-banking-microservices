# Performance Efficiency Patterns

> Aligned with the [Microsoft Azure Well-Architected Framework — Performance Efficiency pillar](https://learn.microsoft.com/en-us/azure/well-architected/performance-efficiency/design-patterns).
>
> Reference patterns for Aldo (Architect Buddy) when designing high-throughput, low-latency
> systems. Use these patterns to paginate large datasets efficiently, batch operations for
> throughput, decouple processing via async messaging, and tailor responses per client type.

---

## Cursor-based Pagination

### Context & forces

Large collections must be paginated. Offset pagination (`?page=2&limit=20`) breaks when rows are inserted/deleted between requests, causing skipped or duplicated items. Performance degrades at high offsets (`OFFSET 100000`).

### Decision

Use cursor-based (keyset) pagination where the cursor is an opaque, URL-safe token encoding the last-seen sort key(s).

### Trade-offs

| Pro | Con |
|-----|-----|
| Stable page boundaries regardless of mutations | Cannot jump to arbitrary page N |
| O(1) database seek instead of O(N) offset skip | Cursor tokens are opaque — harder to debug |
| Works naturally with real-time feeds | Requires a unique, sequential sort key |
| Cacheable page links remain valid longer | Bi-directional pagination adds complexity |

### When to use

- Infinite-scroll UIs or feed-style data
- Large datasets (>10k rows) with frequent inserts
- Event streams or audit logs sorted by timestamp

### When NOT to use

- Admin dashboards needing "go to page 47"
- Small, mostly-static datasets (offset is fine and simpler)
- Reports requiring total count display (cursor hides total cheaply)

### Worked example

```python
import base64, json
from fastapi import Query
from datetime import datetime

def encode_cursor(created_at: datetime, id: str) -> str:
    payload = json.dumps({"ca": created_at.isoformat(), "id": id})
    return base64.urlsafe_b64encode(payload.encode()).decode()

def decode_cursor(cursor: str) -> dict:
    return json.loads(base64.urlsafe_b64decode(cursor.encode()))

@app.get("/orders")
async def list_orders(
    limit: int = Query(default=20, le=100),
    cursor: str | None = Query(default=None),
):
    query = select(Order).order_by(Order.created_at.desc(), Order.id.desc())
    if cursor:
        c = decode_cursor(cursor)
        query = query.where(
            (Order.created_at < c["ca"]) |
            ((Order.created_at == c["ca"]) & (Order.id < c["id"]))
        )
    results = await db.execute(query.limit(limit + 1))
    items = results.scalars().all()
    has_next = len(items) > limit
    items = items[:limit]
    return {
        "data": items,
        "next_cursor": encode_cursor(items[-1].created_at, items[-1].id) if has_next else None,
    }
```

### Related ADR template

```markdown
# ADR-XXX: Cursor-based Pagination for Collection Endpoints

## Status: [Proposed | Accepted]
## Context: [Describe offset pagination pain — performance, data drift]
## Decision: Use keyset cursors with base64-encoded composite keys
## Consequences:
- All new list endpoints use cursor pagination
- Existing offset endpoints deprecated by [DATE]
- Client SDK updated to handle opaque cursors
```

---

## Bulk Operations

### Context & forces

Clients frequently need to create, update, or delete many resources at once. Making N individual API calls introduces N round-trips, N auth checks, and N database transactions — causing latency and throughput bottlenecks. However, bulk endpoints introduce partial-failure semantics that complicate error handling.

### Decision

Provide dedicated bulk endpoints (`POST /v1/orders/bulk`) that accept arrays of operations and return per-item status codes, enabling partial success.

### Trade-offs

| Pro | Con |
|-----|-----|
| Dramatically fewer round-trips for batch operations | Partial success is harder to reason about than all-or-nothing |
| Server can optimize (batch INSERT, single transaction) | Request payloads can become very large — needs size limits |
| Reduces auth/middleware overhead per item | Timeout risk on large batches — needs async fallback |
| Atomicity optional — client chooses consistency level | More complex API documentation and client SDK logic |

### When to use

- Import/export workflows (CSV upload, data migration)
- Multi-select UI actions (bulk archive, bulk status change)
- IoT/telemetry ingestion (many data points per second)

### When NOT to use

- Operations requiring individual approval/audit per item
- When items have complex interdependencies (use a coordination workflow instead)
- If average batch size is <3 items (overhead not justified)

### Worked example

```python
from pydantic import BaseModel
from fastapi import APIRouter

class BulkOrderItem(BaseModel):
    client_ref: str  # Client-supplied reference for correlation
    product_id: str
    quantity: int

class BulkResultItem(BaseModel):
    client_ref: str
    status: int      # Per-item HTTP status code
    id: str | None = None
    error: str | None = None

@router.post("/orders/bulk", response_model=list[BulkResultItem])
async def create_orders_bulk(items: list[BulkOrderItem]):
    if len(items) > 100:
        raise HTTPException(400, "Max 100 items per batch")
    
    results = []
    for item in items:
        try:
            order = await create_order(item)
            results.append(BulkResultItem(
                client_ref=item.client_ref, status=201, id=order.id
            ))
        except ValidationError as e:
            results.append(BulkResultItem(
                client_ref=item.client_ref, status=422, error=str(e)
            ))
    
    # Return 207 Multi-Status when mixed results
    has_failures = any(r.status >= 400 for r in results)
    status_code = 207 if has_failures else 201
    return JSONResponse(content=[r.model_dump() for r in results], status_code=status_code)
```

### Related ADR template

```markdown
# ADR-XXX: Bulk Operations Endpoint Design

## Status: [Proposed | Accepted]
## Context: [Describe batch use case — import workflow, multi-select UI]
## Decision: Dedicated /bulk endpoints with per-item status and 207 Multi-Status
## Consequences:
- Max batch size: [N] items
- Partial success returned as 207 with per-item status codes
- Batches exceeding [TIMEOUT] offloaded to async job queue
- Client SDK provides bulk helper with automatic chunking
```

---

## Async Messaging

### Context & forces

Services need to communicate without both being available simultaneously. Message loss is unacceptable for business-critical flows, but exactly-once delivery is expensive. Dead-letter queues handle poison messages that can never be processed.

### Decision

Use at-least-once delivery semantics with consumer-side idempotency. Messages that fail processing after N retries route to a dead-letter queue (DLQ) for manual inspection.

### Trade-offs

| Pro | Con |
|-----|-----|
| Temporal decoupling — producer/consumer independently available | Consumer must handle duplicate messages (idempotency) |
| Natural load leveling — queue absorbs traffic spikes | Message ordering not guaranteed (without partitioning) |
| Dead-letter queue captures poison messages for debugging | DLQ requires monitoring and manual intervention process |
| At-least-once is simple and reliable | Exactly-once requires transactional outbox or dedup (complex) |

### When to use

- Asynchronous command dispatch (process later)
- Work distribution across multiple consumer instances
- Smoothing traffic bursts to protect downstream services
- When sender must not wait for processing completion

### When NOT to use

- When you need immediate confirmation of processing
- Low-latency requirements (queue adds latency)
- Simple request-response between two services
- When message ordering is critical and partitioning isn't feasible

### Worked example

```python
# Producer with transactional outbox (avoids dual-write problem)
class OrderEventPublisher:
    async def publish_order_created(self, order: Order, session: AsyncSession):
        outbox_entry = OutboxMessage(
            id=str(uuid4()),
            topic="orders",
            key=order.id,
            payload=OrderCreatedEvent(order_id=order.id, ...).model_dump_json(),
            created_at=datetime.utcnow(),
        )
        session.add(outbox_entry)
        # Committed in same transaction as order — atomic

# Outbox relay (polls or uses CDC to publish)
class OutboxRelay:
    async def relay_pending(self):
        messages = await self.repo.get_unpublished(limit=100)
        for msg in messages:
            await self.broker.publish(msg.topic, msg.key, msg.payload)
            msg.published_at = datetime.utcnow()
        await self.repo.mark_published(messages)

# Consumer with idempotency
class OrderConsumer:
    async def handle(self, message: Message):
        if await self.dedup_store.seen(message.id):
            return  # Already processed — skip
        
        try:
            await self.process(message)
            await self.dedup_store.mark_seen(message.id, ttl=86400)
            await message.ack()
        except RetryableError:
            await message.nack()  # Redelivery
        except PoisonMessageError:
            await message.reject()  # Route to DLQ
```

### Related ADR template

```markdown
# ADR-XXX: Async Messaging for [Use Case]

## Status: [Proposed | Accepted]
## Context: [Describe temporal coupling issue or traffic spike scenario]
## Decision: At-least-once delivery with consumer idempotency and DLQ
## Consequences:
- Broker: [RabbitMQ / Kafka / Azure Service Bus]
- Delivery: at-least-once; consumers must be idempotent
- DLQ: messages failing after [N] retries route to [DLQ_NAME]
- DLQ alert: fires if DLQ depth > [THRESHOLD]
- Deduplication window: [X] hours
- Transactional outbox prevents message loss on producer crash
```

---

## Backend for Frontend (BFF)

### Context & forces

Different clients (web SPA, mobile app, internal admin tool) have different data needs, latency budgets, and interaction patterns. A generic API serving all clients either under-fetches (chatty — mobile makes 5 calls to render a screen) or over-fetches (sends data the client doesn't need, wasting bandwidth).

### Decision

Create per-client-type Backend-for-Frontend services that aggregate, filter, and reshape data from downstream microservices into client-optimized responses.

### Trade-offs

| Pro | Con |
|-----|-----|
| Each client gets exactly the data it needs | More services to deploy and maintain |
| Reduces client-side orchestration complexity | Risk of duplicating business logic across BFFs |
| BFF can cache/aggregate — fewer calls from slow networks | Ownership boundaries: who owns BFF vs backend service? |
| Enables client-specific auth flows (e.g., cookie vs token) | API evolution requires updating both BFF and client |
| Mobile can use compact payloads; web can use rich responses | Can become a bottleneck if not independently scalable |

### When to use

- Multiple client types with fundamentally different data needs
- Mobile clients on slow networks needing minimal payload and fewer round-trips
- When backend APIs are too granular for client consumption
- Different auth mechanisms per client type (session cookies vs bearer tokens)

### When NOT to use

- Single client type (just build a well-designed API)
- Clients that can use GraphQL (solves over/under-fetching without BFF)
- When backend already returns client-optimized responses
- Small teams that can't maintain additional services

### Worked example

```python
# Mobile BFF — aggregates 3 backend calls into 1 response
from fastapi import APIRouter

mobile_bff = APIRouter(prefix="/mobile/v1")

@mobile_bff.get("/home")
async def mobile_home_screen(user_id: str = Depends(get_current_user)):
    """Single call replaces 3 separate calls from mobile client."""
    # Fan out to backend services in parallel
    user_task = user_service.get_profile(user_id)
    orders_task = order_service.get_recent(user_id, limit=3)
    promos_task = promo_service.get_active(user_id)
    
    user, orders, promos = await asyncio.gather(
        user_task, orders_task, promos_task,
        return_exceptions=True,
    )
    
    return MobileHomeResponse(
        greeting=f"Hi, {user.first_name}" if not isinstance(user, Exception) else "Hi there",
        recent_orders=[
            OrderSummary(id=o.id, status=o.status, eta=o.eta)
            for o in (orders if not isinstance(orders, Exception) else [])
        ],
        promotions=[
            PromoCard(title=p.title, image_url=p.mobile_image_url)
            for p in (promos if not isinstance(promos, Exception) else [])
        ],
    )

# Web BFF — richer response with different structure
web_bff = APIRouter(prefix="/web/v1")

@web_bff.get("/dashboard")
async def web_dashboard(user_id: str = Depends(get_current_user)):
    """Web needs more data, supports lazy loading, paginated tables."""
    ...
```

### Related ADR template

```markdown
# ADR-XXX: Backend-for-Frontend for [Client Type]

## Status: [Proposed | Accepted]
## Context: [Describe client-specific data needs and chattiness problem]
## Decision: Dedicated BFF for [mobile / web / admin] aggregating [services]
## Consequences:
- BFF owned by: [frontend team / platform team]
- Aggregates calls to: [user-service, order-service, promo-service]
- Client SDK communicates with BFF only — not backend services directly
- BFF caches aggregated responses for [X]s
- Deployment: scales independently from backend services
- Rule: NO business logic in BFF — only aggregation, filtering, reshaping
```
