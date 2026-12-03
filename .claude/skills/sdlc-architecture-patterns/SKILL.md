---
name: sdlc-architecture-patterns
description: >-
  Architecture patterns by quality pillar (reliability, security, cost, operations, performance).
  Use when drafting an ADR, filling Phase 02 design fields or reviewing a design.
license: Proprietary — see framework/NOTICE.md
metadata:
  type: knowledge
  buddies: "aldo, cody, rex, lex"
  phase: "any"
  source: sdlc-pack
  version: "1.42.0"
  generated-from: "framework/patterns/reliability.md, framework/patterns/security.md, framework/patterns/cost-optimization.md, framework/patterns/operational-excellence.md, framework/patterns/performance-efficiency.md"
  source-digest: "70d983c6af74f86b"
---

# sdlc-architecture-patterns — Architecture patterns (five quality pillars)

> Generated from `framework/patterns/reliability.md`, `framework/patterns/security.md`, `framework/patterns/cost-optimization.md`, `framework/patterns/operational-excellence.md`, `framework/patterns/performance-efficiency.md` — do not edit here. To change it: edit the source, list it in `.framework-customized`, run `python framework/scripts/knowledge_skills.py` and commit both.

## How to use this skill

1. Read this index to find the patterns relevant to the decision.
2. Open **only** those pattern files; cite the pattern in the ADR or design field.

## Topics

| Source | Topic | Covers | File | Size |
|---|---|---|---|---|
| Reliability Patterns | About this guide |  | [references/reliability-01-about-this-guide.md](references/reliability-01-about-this-guide.md) | 1 KB |
| Reliability Patterns | Circuit Breaker | Context & forces; Decision; Trade-offs; When to use; When NOT to use; Worked example; Related ADR template | [references/reliability-02-circuit-breaker.md](references/reliability-02-circuit-breaker.md) | 4 KB |
| Reliability Patterns | Retry with Exponential Backoff | Context & forces; Decision; Trade-offs; When to use; When NOT to use; Worked example; Related ADR template | [references/reliability-03-retry-with-exponential.md](references/reliability-03-retry-with-exponential.md) | 3 KB |
| Reliability Patterns | Bulkhead | Context & forces; Decision; Trade-offs; When to use; When NOT to use; Worked example; Related ADR template | [references/reliability-04-bulkhead.md](references/reliability-04-bulkhead.md) | 3 KB |
| Reliability Patterns | Timeout | Context & forces; Decision; Trade-offs; When to use; When NOT to use; Worked example; Related ADR template | [references/reliability-05-timeout.md](references/reliability-05-timeout.md) | 3 KB |
| Reliability Patterns | Fallback & Graceful Degradation | Context & forces; Decision; Trade-offs; When to use; When NOT to use; Worked example; Related ADR template | [references/reliability-06-fallback-graceful.md](references/reliability-06-fallback-graceful.md) | 4 KB |
| Reliability Patterns | Health Check Pattern | Context & forces; Decision; Trade-offs; When to use; When NOT to use; Worked example; Related ADR template | [references/reliability-07-health-check-pattern.md](references/reliability-07-health-check-pattern.md) | 4 KB |
| Reliability Patterns | Idempotency Keys | Context & forces; Decision; Trade-offs; When to use; When NOT to use; Worked example; Related ADR template | [references/reliability-08-idempotency-keys.md](references/reliability-08-idempotency-keys.md) | 3 KB |
| Security Patterns | About this guide |  | [references/security-09-about-this-guide.md](references/security-09-about-this-guide.md) | 1 KB |
| Security Patterns | Authentication Placement | Context & forces; Decision; Trade-offs; When to use; When NOT to use; Worked example; Related ADR template | [references/security-10-authentication-placement.md](references/security-10-authentication-placement.md) | 4 KB |
| Security Patterns | Token Lifecycle Management | Context & forces; Decision; Trade-offs; When to use; When NOT to use; Worked example; Related ADR template | [references/security-11-token-lifecycle-management.md](references/security-11-token-lifecycle-management.md) | 5 KB |
| Security Patterns | Zero-Trust Service Communication | Context & forces; Decision; Trade-offs; When to use; When NOT to use; Worked example; Related ADR template | [references/security-12-zero-trust-service.md](references/security-12-zero-trust-service.md) | 4 KB |
| Security Patterns | Data Classification & Encryption | Context & forces; Decision; Trade-offs; When to use; When NOT to use; Worked example; Related ADR template | [references/security-13-data-classification.md](references/security-13-data-classification.md) | 5 KB |
| Security Patterns | Secrets Management | Context & forces; Decision; Trade-offs; When to use; When NOT to use; Worked example; Related ADR template | [references/security-14-secrets-management.md](references/security-14-secrets-management.md) | 4 KB |
| Security Patterns | Audit Trail | Context & forces; Decision; Trade-offs; When to use; When NOT to use; Worked example; Related ADR template | [references/security-15-audit-trail.md](references/security-15-audit-trail.md) | 5 KB |
| Security Patterns | Credential & Password Storage | Context & forces; Decision; Trade-offs; When to use; When NOT to use; Worked example; Related ADR template | [references/security-16-credential-password-storage.md](references/security-16-credential-password-storage.md) | 4 KB |
| Security Patterns | Cryptography & Key Management | Context & forces; Decision; Trade-offs; When to use; When NOT to use; Worked example; Related ADR template | [references/security-17-cryptography-key-management.md](references/security-17-cryptography-key-management.md) | 4 KB |
| Cost Optimization Patterns | About this guide |  | [references/cost-18-about-this-guide.md](references/cost-18-about-this-guide.md) | 1 KB |
| Cost Optimization Patterns | Caching Strategy | Context & forces; Decision; Trade-offs; When to use; When NOT to use; Worked example; Related ADR template | [references/cost-19-caching-strategy.md](references/cost-19-caching-strategy.md) | 3 KB |
| Cost Optimization Patterns | Connection Pool Management | Context & forces; Decision; Trade-offs; When to use; When NOT to use; Worked example; Related ADR template | [references/cost-20-connection-pool-management.md](references/cost-20-connection-pool-management.md) | 3 KB |
| Cost Optimization Patterns | Rate Limiting | Context & forces; Decision; Trade-offs; When to use; When NOT to use; Worked example; Related ADR template | [references/cost-21-rate-limiting.md](references/cost-21-rate-limiting.md) | 3 KB |
| Operational Excellence Patterns | About this guide |  | [references/operational-22-about-this-guide.md](references/operational-22-about-this-guide.md) | 1 KB |
| Operational Excellence Patterns | Shared Error Model | Context & forces; Decision; Trade-offs; When to use; When NOT to use; Worked example; Related ADR template | [references/operational-23-shared-error-model.md](references/operational-23-shared-error-model.md) | 3 KB |
| Operational Excellence Patterns | API Versioning | Context & forces; Decision; Trade-offs; When to use; When NOT to use; Worked example; Related ADR template | [references/operational-24-api-versioning.md](references/operational-24-api-versioning.md) | 2 KB |
| Operational Excellence Patterns | Database Migration Strategy | Context & forces; Decision; Trade-offs; When to use; When NOT to use; Worked example; Related ADR template | [references/operational-25-database-migration-strategy.md](references/operational-25-database-migration-strategy.md) | 3 KB |
| Operational Excellence Patterns | API Gateway | Context & forces; Decision; Trade-offs; When to use; When NOT to use; Worked example; Related ADR template | [references/operational-26-api-gateway.md](references/operational-26-api-gateway.md) | 3 KB |
| Operational Excellence Patterns | Event-Driven Architecture | Context & forces; Decision; Trade-offs; When to use; When NOT to use; Worked example; Related ADR template | [references/operational-27-event-driven-architecture.md](references/operational-27-event-driven-architecture.md) | 4 KB |
| Operational Excellence Patterns | Webhook Pattern | Context & forces; Decision; Trade-offs; When to use; When NOT to use; Worked example; Related ADR template | [references/operational-28-webhook-pattern.md](references/operational-28-webhook-pattern.md) | 4 KB |
| Performance Efficiency Patterns | About this guide |  | [references/performance-29-about-this-guide.md](references/performance-29-about-this-guide.md) | 1 KB |
| Performance Efficiency Patterns | Cursor-based Pagination | Context & forces; Decision; Trade-offs; When to use; When NOT to use; Worked example; Related ADR template | [references/performance-30-cursor-based-pagination.md](references/performance-30-cursor-based-pagination.md) | 3 KB |
| Performance Efficiency Patterns | Bulk Operations | Context & forces; Decision; Trade-offs; When to use; When NOT to use; Worked example; Related ADR template | [references/performance-31-bulk-operations.md](references/performance-31-bulk-operations.md) | 3 KB |
| Performance Efficiency Patterns | Async Messaging | Context & forces; Decision; Trade-offs; When to use; When NOT to use; Worked example; Related ADR template | [references/performance-32-async-messaging.md](references/performance-32-async-messaging.md) | 4 KB |
| Performance Efficiency Patterns | Backend for Frontend (BFF) | Context & forces; Decision; Trade-offs; When to use; When NOT to use; Worked example; Related ADR template | [references/performance-33-backend-for-frontend-bff.md](references/performance-33-backend-for-frontend-bff.md) | 4 KB |
