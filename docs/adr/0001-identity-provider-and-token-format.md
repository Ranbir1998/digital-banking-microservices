# 0001 — Identity provider and token format

- Status: accepted
- Date: 2026-12-02
- Deciders: Tech Lead (self-identified). Drafted by Aldo.
- Approval: Tech Lead (self-identified), 2026-12-02, verbatim "accept all", then "option b" when asked for scope (option b = every recommendation D-1..D-15 plus replay-risk acceptance D-11 and webhook D-15). D-1b (production provider: Keycloak or managed service) is still open and has had no answer: Keycloak is accepted for dev/test only; the production provider is NOT decided.
- Related specs: `requirement-auth-identity.md` (US-#### once created; OQ-1, OQ-3, OQ-8), `requirement.md` (CC OQ-2)

## Context

Nothing in the platform authenticates callers today (A1F, A2F): no Spring Security, no JWT or OAuth2 library in any `pom.xml`, and the gateway has only a rate limiter. The Credit Card Details API cannot ship until callers carry a verified identity. The spec requires: validation at the gateway on every request (AC-1 to AC-8), key rotation without restart (AC-30), cached keys, no per-request call to the provider (NFR-2), a short lifetime (NFR-3), and no secrets in the repository (AC-28).

Forces and facts, from the code:
- The gateway is Spring Cloud Gateway 2023.0.0 on Spring Boot 3.2.0 (reactive); services are servlet-based Boot 3.2.0 on Java 17.
- `sdlc-stack-java` says: validate tokens by signature against the issuer's JWKS plus issuer, audience, expiry and not-before; never accept shared-secret HS256 user tokens; pin the algorithm.
- `docs/architecture.md` and `agent.md §12.2` name no cloud or identity vendor ("Cloud: replace"). Assumption, confirm: no managed IdP is contracted yet.
- Assumption, confirm: the bank wants customers to authenticate with an authorization-code + PKCE flow handled by the provider, with the browser or mobile client never holding a client secret.
- Sign-up, sign-in screens and MFA are out of this story (OQ-8); they come from the provider or a later Feature.

Patterns applied: `sdlc-architecture-patterns` > Security > Authentication Placement (validate at the gateway) and Token Lifecycle Management.

## Decision

Recommendation (for the Tech Lead to confirm or change): use an **OpenID Connect provider that issues asymmetrically signed JWT access tokens (RS256, optionally ES256)**, and validate them locally in the gateway (and in each service, see ADR-0002) as an OAuth2 resource server using the provider's JWKS endpoint. Trust configuration is only: issuer, JWKS location, accepted audience, accepted algorithms, clock skew. Nothing in the code depends on which provider is chosen.

Provider choice inside this recommendation is a separate Tech Lead decision (D-1b): **(a) bank-run Keycloak** or **(b) a managed service** (Entra External ID, Auth0, Okta). Aldo's lean: Keycloak in `docker-compose` for local, CI and test environments (Rex), because it needs no vendor contract and lets the ACs be tested end to end; the production provider follows the bank's standards and procurement. The gateway design is the same either way.

Rejected for v1: an in-house issuer and opaque tokens with introspection (below).

If accepted, this ADR authorises these new dependencies, and only these. No `pom.xml` is edited until the ADR is `accepted`:
- gateway: Spring Security reactive resource server (`spring-boot-starter-oauth2-resource-server`; versions from the Boot BOM, no explicit version);
- account-service (and later services): the same starter, servlet flavour.
- Test: `spring-security-test` (a test dependency also needs this ADR).

## Consequences

- Positive: tokens are validated locally with cached keys (NFR-2, NFR-1 likely met, to be measured); key rotation is handled by JWKS refresh (AC-30); no password or credential handling in our code (Security > Credential Storage pattern not needed); the algorithm is pinned, so `none` and HS256 are rejected (AC-3).
- Negative: a provider must exist before AC-1 can be tested end to end (until then, tests use a locally generated RSA key pair and a stub JWKS, no secret in the repo); until sign-in is delivered (OQ-8) no real customer can obtain a token; the bearer token is only as safe as the client storage (the framework recommends a backend-for-frontend or in-memory storage, not localStorage; the front end team owns that).
- Risk to confirm at implementation: how the chosen Spring Security version behaves when the JWKS endpoint is down after the cache expires (EC-2). Fail closed is required; the behaviour must be proven by a test, not assumed.
- Risk: Spring Boot 3.2.0 and Spring Cloud 2023.0.0 are past open-source support (the `sdlc-stack-java` skill states Boot 3.x left support on 2026-06-30). Adding the security layer on an unsupported base is a standing risk. Recommend a separate upgrade Task (Rex or Lex to run SCA, which Aldo did not run) rather than bundling it here.
- Follow-ups: ADR-0002 (how services trust the call), ADR-0005 (lifetime), `docs/integrations.md` row (added as `proposed`), provider test tenant (Rex), onboarding Feature (OQ-8), token storage guidance for the front end.

## Alternatives considered

- **(a) Keycloak, bank-run.** Kept as the lean for non-production and a candidate for production. Cost: the bank operates and patches it; high-availability, backup and upgrade become an operations duty.
- **(b) Managed identity service.** Kept as a candidate for production. Cost: vendor lock-in and contract, data residency questions for banking PII, test tenants cost money. Same gateway configuration.
- **(c) New in-house `auth-service` that issues JWTs.** Rejected: most code, most security risk, widest PCI-DSS audit scope; it would need password storage, MFA, rotation and abuse handling that providers already do. It also adds a new deployable and a new dependency for every request path.
- **(d) Opaque tokens with introspection on each request.** Rejected for v1: adds a network call and a runtime dependency to every request (breaks NFR-2, adds latency), though revocation is immediate. The revocation need is met differently in ADR-0005.
- **(e) HS256 JWTs signed with a shared secret held by gateway and services.** Rejected: anyone holding the secret can mint tokens for any customer, and the secret would be in every service's configuration (contradicts the stack guideline and AC-28 intent).

## Revision History

| Rev | Date | Author | Summary of changes |
|-----|------|--------|--------------------|
| 1.0 | 2026-12-02 | Aldo (for Lex) + Ranbir Singh | Initial version, proposed. Not decided: the Tech Lead accepts or changes it. |
| 1.1 | 2026-12-02 | Aldo (for Lex) + Ranbir Singh | Status proposed -> accepted on the Tech Lead's approval ("accept all" -> "option b"). D-1b (production provider: Keycloak or managed service) is still open and has had no answer: Keycloak is accepted for dev/test only; the production provider is NOT decided. Body unchanged. |
