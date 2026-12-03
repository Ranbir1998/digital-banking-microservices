# 0005 — Token lifetime and revocation

- Status: accepted
- Date: 2026-12-02
- Deciders: Tech Lead (self-identified). Drafted by Aldo.
- Approval: Tech Lead (self-identified), 2026-12-02, verbatim "accept all", then "option b" when asked for scope (option b = every recommendation D-1..D-15 plus replay-risk acceptance D-11 and webhook D-15). This includes the Tech Lead's written acceptance of the replay risk of a stateless token until expiry (D-11: 10 minutes, ceiling 15, no deny-list).
- Related specs: `requirement-auth-identity.md` (OQ-4, NFR-3, EC-4, EC-16, AC-4, AC-30)

## Context

A stateless signed token stays valid until it expires, even if the customer is blocked or the token is stolen (EC-4, EC-16). The spec asks how quickly a blocked customer or stolen token must stop working. Redis already exists (rate limiter) and could hold a deny-list; the provider could be asked on every request (ADR-0001 rejected that).

Facts: account-service will load the Customer and check its status on every account-owned operation (ADR-0003). Every money-moving or account-reading operation is account-owned, directly or through the ownership lookup used by transaction-service. The framework pattern recommends 5 to 15 minute access tokens with refresh handled by the provider. Assumption, confirm: the longest tolerable delay for a replayed stolen token is the access-token lifetime. No target figure was given (OQ-14).

Patterns applied: Security > Token Lifecycle Management.

## Decision

Recommendation (Tech Lead decides): **short-lived access tokens only, plus a database status check, with no token deny-list in v1.**
- Access-token lifetime is set in the provider and **validated by the gateway as a maximum**: the gateway rejects tokens whose `exp - iat` exceeds a configured ceiling (`auth.jwt.max-lifetime`, default 15 minutes, so a misconfigured provider cannot issue day-long tokens). Proposed provider setting: 10 minutes. Both values are configuration, not code (NFR-3).
- Refresh, rotation and reuse detection belong to the provider (ADR-0001). The platform never sees refresh tokens.
- **Blocked customers take effect immediately for account data**: the account-owned check reads `Customer.status` from the database, so blocking a customer (or the migration's `QUARANTINED` state) denies the next request regardless of the token (EC-4).
- Replay of a stolen token inside its lifetime is **an accepted risk** (EC-16), limited by the short lifetime, TLS (NFR-4, Rex) and the identity binding in ADR-0003. The Tech Lead records that acceptance when accepting this ADR; Aldo does not accept it.
- Service tokens (ADR-0002) use the same ceiling.

No new dependency.

## Consequences

- Positive: no extra runtime state or dependency; revocation of access to money is immediate where it matters; no per-request network call.
- Negative: a stolen token works for up to its lifetime, including for read-only data not covered by the status check; a customer disabled in the provider can still use the existing token until it expires; endpoints added later that do not consult account-service would not get the immediate check (the shared module's ownership check, ADR-0006, is the way to keep them covered).
- Upgrade path: if a shorter bound is needed, add a Redis deny-list keyed by token ID or subject, checked at the gateway. Cost is a Redis call per request and a fail-open or fail-closed choice (see EC-8 and OQ-13).
- Follow-ups: the provider's session and refresh settings (Rex); OQ-16 alerting (audit data only in v1).

## Alternatives considered

- **Short lifetime plus a Redis deny-list.** Shorter exposure after revoke. Rejected for v1: adds a Redis dependency to every authenticated request and a new failure mode on the security path, while the database status check already covers the blocked-customer case. Recommended later if a stolen-token response time shorter than the lifetime is required.
- **Introspection on every request (opaque tokens).** Immediate revocation. Rejected: per-request provider call, latency and availability coupling (see ADR-0001).
- **Long-lived tokens with no status check.** Rejected: a blocked customer would keep access for hours, contradicting EC-4.
- **Very short lifetime (1 to 2 minutes) instead of a status check.** Rejected: more provider load and client refresh churn for little extra safety once the status check exists.

## Revision History

| Rev | Date | Author | Summary of changes |
|-----|------|--------|--------------------|
| 1.0 | 2026-12-02 | Aldo (for Lex) + Ranbir Singh | Initial version, proposed. Not decided: the Tech Lead accepts or changes it. |
| 1.1 | 2026-12-02 | Aldo (for Lex) + Ranbir Singh | Status proposed -> accepted on the Tech Lead's approval ("accept all" -> "option b"). This includes the Tech Lead's written acceptance of the replay risk of a stateless token until expiry (D-11: 10 minutes, ceiling 15, no deny-list). Body unchanged. |
