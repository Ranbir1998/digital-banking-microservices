# sdlc-write-adr — reference: worked example (independent ADR)

> Part of the `sdlc-write-adr` skill. A filled ADR showing the "new ADR needed" path — read it when you
> want to see the expected depth of Context, Decision, Consequences and Alternatives.

`docs/adr/0042-payments-idempotency.md`
```markdown
# 0042 — Payments service idempotency keys

- Status: accepted
- Date: 2026-05-08
- Deciders: Architect, Payments Tech Lead
- Related specs: US-1240

## Context
The orders → payments call can be retried by the API gateway under network errors. Today this can
result in duplicate charges (proposal slide 03, outcome B).

## Decision
Adopt RFC-style idempotency keys: clients send `Idempotency-Key` header on all POSTs to /v1/payments.
The service stores `(idempotency_key, response)` for 24 hours and replays the stored response on
collision.

## Consequences
- Positive: duplicate-charge class of bugs eliminated; clients can retry safely.
- Negative: 24h Redis state per request; ~+5MB/day at current volume.
- Follow-up: extend pattern to /v1/refunds.

## Alternatives considered
- Server-generated dedupe via (customer_id, amount, ±5s window) — rejected, false positives.
- Two-phase commit across orders + payments — rejected, complexity outweighs benefit at our scale.

## Revision History

| Rev | Date | Author | Summary of changes |
|-----|------|--------|--------------------|
| 1.0 | 2026-05-06 | Aldo + @laura | Initial version — proposed for US-1240 |
| 1.1 | 2026-05-08 | Aldo + @laura | Accepted by the Architect and the Payments Tech Lead |
```
