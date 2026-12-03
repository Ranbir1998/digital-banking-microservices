# 0006 — Shared authorisation module

- Status: accepted
- Date: 2026-12-02
- Deciders: Tech Lead (self-identified). Drafted by Aldo.
- Approval: Tech Lead (self-identified), 2026-12-02, verbatim "accept all", then "option b" when asked for scope (option b = every recommendation D-1..D-15 plus replay-risk acceptance D-11 and webhook D-15).
- Related specs: `requirement-auth-identity.md` (OQ-12, AC-17, AC-20, AC-21, AC-26, AS-7), `requirement.md` (CC AC-14)

## Context

AC-17 and AC-21 require one reusable way to get "who is the caller", check ownership and roles, and test that without a gateway or provider. The spec asks where it lives (library or copy per service, OQ-12). Today the repository has no parent POM and no shared module: six independent Maven projects, each with the Spring Boot parent, each Docker image built with its own folder as context (`docker-compose.yml`).

Facts: the gateway is reactive (WebFlux) and services are servlet (MVC), so a Spring Security adapter cannot be shared between them; the parts that can be shared are plain Java (identity model, claim mapping, role constants, check logic, test fake). Three services will need it soon (account now; transaction and payment later, AS-7).

## Decision

Recommendation (Tech Lead decides): **a small shared library, `banking-auth-commons`, plain Java, in the same repository**, e.g. `libs/banking-auth-commons/`, containing: `CallerIdentity` (subject, optional internal customer ID, caller type, roles), the claims-to-identity mapper, role constants, the `AccessGuard` API (`requireOwner`, `requireRole`, denial reasons), a `FakeCaller` test support class (AC-21), and a servlet adapter package. The reactive gateway uses only the identity model, claim mapper and constants; its security configuration stays in the gateway. It has no dependency except Spring Security's JWT types (already authorised by ADR-0001).

Build: a root aggregator POM lists the library and the services, or the library is installed locally before service builds. Docker build contexts for account-service, transaction-service and payment-service change to the repository root (Rex). Both items are build-file changes and wait for acceptance of this ADR and the others.

## Consequences

- Positive: one tested implementation of the checks, so a fix lands once; services stay small; AC-21 satisfied by `FakeCaller` with no gateway or provider; the credit card story reuses it (CC AC-14).
- Negative: a new build module and a change to how every service builds and is containerised (largest practical cost; affects Rex's pipeline and the G1 to G3 stages); a version-coupling between services and the library; a bug in the shared check affects every service (mitigated by tests and by services keeping their own endpoint rules).
- Follow-ups: Rex adapts Docker contexts and pipeline; the library is covered at the 80% changed-line floor in its own right.

## Alternatives considered

- **Copy the classes into each service.** No build change. Rejected: roughly eight classes duplicated per service would drift, and a security fix would need N changes. Acceptable only if the Tech Lead will not change Docker contexts now; then use identical packages and a drift check in review.
- **Publish the library to an artifact repository (Azure Artifacts) as a versioned dependency.** Cleanest versioning, no Docker context change (the artifact is fetched at build). Rejected for v1: needs a feed, credentials in CI and a release process for a library with three consumers. Good next step once the library stabilises.
- **Put the logic in the gateway only and let services trust it.** Rejected: contradicts ADR-0002 (services must verify the proof themselves).
- **A Spring Boot starter with auto-configuration.** More convenient wiring but hides security configuration. Rejected for v1: explicit security configuration per service is easier to review.

## Revision History

| Rev | Date | Author | Summary of changes |
|-----|------|--------|--------------------|
| 1.0 | 2026-12-02 | Aldo (for Lex) + Ranbir Singh | Initial version, proposed. Not decided: the Tech Lead accepts or changes it. |
| 1.1 | 2026-12-02 | Aldo (for Lex) + Ranbir Singh | Status proposed -> accepted on the Tech Lead's approval ("accept all" -> "option b"). Body unchanged. |
