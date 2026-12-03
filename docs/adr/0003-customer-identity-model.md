# 0003 — Customer identity model

- Status: accepted
- Date: 2026-12-02
- Deciders: Tech Lead (self-identified). Drafted by Aldo.
- Approval: Tech Lead (self-identified), 2026-12-02, verbatim "accept all", then "option b" when asked for scope (option b = every recommendation D-1..D-15 plus replay-risk acceptance D-11 and webhook D-15).
- Related specs: `requirement-auth-identity.md` (OQ-5, OQ-6, AC-10, AC-14 to AC-18, AC-22, Section 8), `requirement.md` (CC OQ-3)

## Context

The spec (Section 8) compares three models. Facts from the code: `Account` holds `accountHolderName`, `email`, `phone` and no owner (A4F); `Account.id` is a UUID string; there is no uniqueness on email in the database (only an application-level `existsByEmail`); account-service is the only service that owns accounts. A token carries only the provider's subject (`sub`); services need a stable bank-owned ID that survives a change of provider.

Also decided here, because it follows from the model: **how a token subject maps to a customer** (OQ-5 and AC-10). Two ways:
1. The provider puts the internal customer ID in a custom claim.
2. The bank's own table maps `(issuer, subject)` to the internal customer ID, and the service looks it up.

Assumptions, confirm: one owner per account in v1 (OQ-6, AS-2); a person has one customer record.

Patterns applied: Security > Data Classification (customer data is `restricted`, see the spec's security field).

## Decision

Recommendation (Tech Lead decides): **Option B**, kept minimal.
- New `Customer` entity in account-service: internal `id` (UUID), `idpIssuer`, `idpSubject` (both nullable until bound, unique together when present), `name`, `email`, `phone`, `status` (`PENDING_BINDING`, `ACTIVE`, `BLOCKED`, `QUARANTINED`), timestamps.
- `Account.customerId` is a non-null foreign key to `Customer.id`. One owner per account in v1. The denormalised name, email and phone on `Account` stay, so existing API responses do not change.
- **Subject mapping by lookup (way 2), not by a provider claim.** The token's `sub` is the only identity claim trusted. Account-service resolves `(iss, sub)` to a Customer and checks `status = ACTIVE` on every account-owned operation. This keeps the provider replaceable (the original reason for Option B) and gives an immediate "customer blocked" check (EC-4) without a token deny-list (ADR-0005). Other services never need the customer ID: they ask account-service "does this caller own account X" through a service-only operation.
- The gateway has no database. Its rate-limit key is therefore the **verified token subject**, not the internal customer ID (AC-22 and AC-24). With one customer per identity (AS-2) this is a one-to-one key. This is an interpretation of "verified customer ID" in AC-22 and is listed for the Tech Lead as decision D-3.
- Unmatched or ambiguous existing accounts are not left with a null owner: each is attached to its own `QUARANTINED` Customer that can never be bound to a provider identity, so `NOT NULL` holds for every row (AC-14), customer-facing endpoints fail closed (AC-16), and the migration report lists them (ADR-0004).
- **Binding a provider identity to a migrated customer is not designed by this story** (it is onboarding, OQ-8). Binding must not be done automatically by email match unless the provider guarantees a verified email; the recommendation is an audited, staff-run binding step. This is decision D-4. Until binding exists no existing customer can use the API even though tokens validate (EC-3).

## Consequences

- Positive: stable internal customer ID; the provider can change by updating one mapping; a clear home for blocked status and, later, joint accounts (a link table, no redesign); account-service remains the single owner of customer data.
- Negative: extra database lookup per account-owned request (small, indexed, cacheable later; cost-optimisation Caching pattern if measured); account-service now stores customer PII in a new table (classification `restricted`, same store as today); the rate limiter key is the token subject, not the internal ID.
- Not covered: joint accounts and delegated access (out of scope, OQ-6); a dedicated customer-service (Option C) if more services need customer facts.
- Follow-ups: ADR-0004 (migration), the binding procedure and onboarding Feature (OQ-8), documentation of PII fields in the record-of-processing, Tess's data-quality fixture of representative duplicate emails.

## Alternatives considered

- **Option A: `customerId` column on `Account` only (value equals the token subject).** Smallest change. Rejected as the primary: the provider subject leaks into every table, name/email/phone stay duplicated per account, there is nowhere to hold customer status (EC-4), and a second account for the same person or a provider change forces a rebuild. Acceptable only as a temporary step with a dated follow-up (as the spec says).
- **Option C: new `customer-service`.** Cleanest boundary. Rejected for v1: new deployable, database, route and failure mode on every request, and its own ADR; the second consumer of customer facts does not exist yet.
- **Subject mapping by a provider claim carrying the internal customer ID.** Rejected as the primary: it ties token contents to provider configuration, needs the provider to be provisioned with our IDs at onboarding, and a stale claim outlives a status change until the token expires. It would let the gateway key rate limiting on the internal ID. Reconsider if a second service starts needing the internal ID on every request.
- **Link accounts to customers by email text without a Customer table.** Rejected: emails change, are not unique in the data today, and duplicate data per account.

## Revision History

| Rev | Date | Author | Summary of changes |
|-----|------|--------|--------------------|
| 1.0 | 2026-12-02 | Aldo (for Lex) + Ranbir Singh | Initial version, proposed. Not decided: the Tech Lead accepts or changes it. |
| 1.1 | 2026-12-02 | Aldo (for Lex) + Ranbir Singh | Status proposed -> accepted on the Tech Lead's approval ("accept all" -> "option b"). Body unchanged. |
