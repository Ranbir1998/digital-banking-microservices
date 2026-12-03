# 0002 — Service trust model and service identity

- Status: accepted
- Date: 2026-12-02
- Deciders: Tech Lead (self-identified). Drafted by Aldo.
- Approval: Tech Lead (self-identified), 2026-12-02, verbatim "accept all", then "option b" when asked for scope (option b = every recommendation D-1..D-15 plus replay-risk acceptance D-11 and webhook D-15).
- Related specs: `requirement-auth-identity.md` (OQ-2, AC-9 to AC-13, AC-17, NFR-6), `requirement.md` (CC AC-18)

## Context

Two questions (OQ-2): how does a service know a request really passed the gateway and who the caller is, and what identity do the SAGA calls carry.

Facts from the code:
- `docker-compose.yml` publishes every service port to the host (8081 to 8085) in addition to the gateway on 8080, and everything is plain HTTP (A8F). A trusted header set by the gateway would be forgeable by anyone who can reach a service port.
- transaction-service calls account-service `deduct` and `credit` over Feign with no credentials; fraud-detection-service calls `balance` (A7F).
- The `credit` call is also made from a Kafka listener in transaction-service (`TransactionService` line ~141, via `TransactionEventConsumer`), so there is **no inbound HTTP request or user token in scope** when it happens. A service identity must be obtainable by the service on its own.
- Compose network and port publishing is Rex's work (NFR-6). We cannot assume it is fixed when this ships.
- The spec requires a direct call with a forged customer ID to fail even if the network is misconfigured (AC-11) and that customer credentials get 403 on service-only endpoints (AC-13).

Patterns applied: Security > Authentication Placement (authn at the edge, authz in the service) and Zero-Trust Service Communication.

## Decision

Recommendation (Tech Lead decides): **option (b), the gateway forwards the original token and each service validates it itself.** No trusted identity header exists. Each service is an OAuth2 resource server with the same issuer, audience and algorithm configuration as the gateway (ADR-0001). The gateway still authenticates first (so bad requests never reach services and rate limiting is by identity), strips every client-supplied identity header (AC-9, hygiene only), and forwards `Authorization` unchanged.

Service identity: **each calling service has its own client in the identity provider and uses the OAuth2 client-credentials grant** to get a short-lived JWT, cached until shortly before expiry, attached by a Feign request interceptor. It works from a Kafka listener thread because it needs no inbound request. The service token has no customer subject, carries a service role (`ROLE_SERVICE` mapped from a configured claim) and the calling client ID. Account-service accepts it only on endpoints marked service-only (`balance`, `deduct`, `credit`) and rejects customer tokens there with 403 (AC-13, EC-13); service tokens are rejected on customer endpoints except where a role grants it (EC-12).

Defence in depth at the gateway: the gateway returns 404 for the service-only operations (`PUT /api/v1/accounts/*/deduct`, `/credit`) so they are not reachable from outside even with a valid token. Paths and the Feign interface stay unchanged in v1 (no contract break between services).

Service client secrets are configuration (environment or secret store, ADR scope OQ-3), never in the repository (AC-28). New dependency if accepted: `spring-boot-starter-oauth2-client` in transaction-service and fraud-detection-service (plus the resource-server starter in account-service). Not added until this ADR is accepted.

## Consequences

- Positive: a forged header is meaningless (there is none to forge); a direct call to a service port without a valid token gets 401 (AC-11) with no reliance on network isolation; reuses one library and one set of claims rules; service callers are individually identifiable and revocable in the provider; auditing the caller type is natural (AC-26).
- Negative: every service needs the security library and the trust configuration (more places to misconfigure, mitigated by the shared module, ADR-0006); every service holds a JWKS cache and depends on provider reachability for key refresh; the SAGA now depends on the provider issuing service tokens, so a provider outage after the cached service token expires stops transfers (fail closed; mitigated by the token cache and a short retry per the Retry pattern; the Circuit Breaker pattern on the Feign client is a follow-up); small extra latency per hop for local JWT validation.
- Open risk: Kafka is still unauthenticated and consumers act on any message (for example account-service credits an account on `transaction.completed`, and blocks on `fraud.detected`). This ADR does not cover it. Recommend a later ADR; logged in the report to Lex.
- Follow-ups: Rex stops publishing service ports (NFR-6) and adds TLS (NFR-4); each service client registered in the provider (Rex); customer endpoints in transaction-service and payment-service adopt the same pattern in later stories (AS-7).

## Alternatives considered

- **(a) Network isolation plus a trusted identity header.** Rejected: weakest; one published port or a misconfigured network defeats it, and A8F shows ports are published today. Fails AC-11 whenever the network is wrong.
- **(c) Gateway issues a short-lived internal token or signed header that services verify.** Viable and the likeliest runner-up. Rejected for v1: it makes the gateway a second token issuer holding a signing key (another secret, rotation and audit scope) and invents our own token format, for little gain over forwarding the provider's token. Revisit if the bank wants to hide provider tokens from internal hops.
- **(d) Mutual TLS between services and gateway, with workload identity.** Strongest transport-level identity and what the framework pattern prefers for production. Rejected as the primary mechanism here because the current compose environment has no certificate infrastructure or service mesh, and it identifies the workload but not the end customer, so ownership checks would still need a token or header. Compatible with this ADR as an additional layer later (Rex).
- **Service identity by a per-service shared key or HMAC header instead of client credentials.** Rejected: static secrets are shared between caller and callee, there is no expiry, and rotation needs coordinated restarts. Client credentials give expiry and per-client revocation.
- **Move SAGA endpoints to an unrouted `/internal` path.** Cleaner separation than the gateway 404 rule, but changes the Feign contract in two services in the same PR. Recorded as a possible hardening; not recommended for v1 to limit change.

## Revision History

| Rev | Date | Author | Summary of changes |
|-----|------|--------|--------------------|
| 1.0 | 2026-12-02 | Aldo (for Lex) + Ranbir Singh | Initial version, proposed. Not decided: the Tech Lead accepts or changes it. |
| 1.1 | 2026-12-02 | Aldo (for Lex) + Ranbir Singh | Status proposed -> accepted on the Tech Lead's approval ("accept all" -> "option b"). Body unchanged. |
