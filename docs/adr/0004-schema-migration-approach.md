# 0004 — Schema migration approach for account-service

- Status: accepted
- Date: 2026-12-02
- Deciders: Tech Lead (self-identified). Drafted by Aldo.
- Approval: Tech Lead (self-identified), 2026-12-02, verbatim "accept all", then "option b" when asked for scope (option b = every recommendation D-1..D-15 plus replay-risk acceptance D-11 and webhook D-15).
- Related specs: `requirement-auth-identity.md` (OQ-5, A12F, AC-14, AC-16, EC-11)

## Context

ADR-0003 adds a `customers` table and a non-null `accounts.customer_id` to a table that already holds data. Today no service has a migration tool and all use `spring.jpa.hibernate.ddl-auto: update` (A12F). `ddl-auto: update` can add a nullable column but cannot backfill, cannot add a not-null constraint to populated rows, cannot rerun safely, and leaves no audit of what ran. AC-16 needs a migration that is repeatable without duplicates, reports unlinked accounts and fails closed.

Facts: only account-service changes schema in this story; the database is MySQL 8.0 (compose); the existing tables were created by Hibernate, so their exact DDL is not in the repository; there are no tests in any service today (`src/test` is absent), so the migration must be proven on a MySQL test instance, not H2 (MySQL syntax and constraint behaviour differ).

Pattern applied: Operational Excellence > Database Migration Strategy (versioned forward-only migrations, expand-contract).

## Decision

Recommendation (Tech Lead decides): **adopt Flyway in account-service only**, versioned SQL migrations, expand-contract.

- `V1__baseline_accounts.sql`: the current `accounts` schema, used for fresh databases. Existing databases are baselined at version 1 (`baseline-on-migrate`, baseline version 1), so V1 is skipped there. V1 is generated from Hibernate's current DDL and reviewed.
- `V2__customers_expand.sql`: create `customers`; add nullable `accounts.customer_id` and the foreign key; add the `customer_migration_report` table.
- `V3__customers_backfill.sql`: idempotent by construction (`INSERT ... SELECT ... WHERE NOT EXISTS`, `UPDATE ... WHERE customer_id IS NULL`). Grouping rule: normalise email (trim, lower case); one Customer per group; if every account in the group has the same normalised phone the Customer is `PENDING_BINDING`; if the group is conflicting (same email, different phone or name) each account gets its own `QUARANTINED` Customer. Every quarantined account is written to the report with a reason code (`CONFLICTING_PHONE`, `CONFLICTING_NAME`, `MISSING_EMAIL`). The report holds the account number and reason, not email or phone.
- `V4__customers_contract.sql`: `customer_id` becomes `NOT NULL`. It fails the deployment if any row is still null, which is the intended fail-closed behaviour.
- `ddl-auto` in account-service moves from `update` to `validate`, so entity and schema drift fails startup. Other services are unchanged.
- Deployment: V2 and V3 ship with the code that writes `customer_id`; V4 ships in the next release (expand-contract over two deployments). In the single-instance compose environment both may ship together.
- Rerun proof (AC-16, DoD): a test runs the V3 statements twice against a MySQL 8 copy of representative data and asserts identical results, no duplicates and no change to linked accounts.

New dependencies if accepted: `flyway-core` and, if the Boot-managed Flyway version requires it for MySQL 8, `flyway-mysql` (confirm at implementation; versions come from the Boot BOM). For tests: a MySQL 8 instance. Two ways, and the Tech Lead picks one (D-7): Testcontainers (a new test dependency that needs its own ADR) or a MySQL service container in the pipeline (Rex). Not added until this ADR is accepted.

## Consequences

- Positive: schema changes are versioned, reviewed and auditable; the backfill is rerunnable; a failed V4 stops a bad rollout; entity drift is caught at startup; the same mechanism serves later changes.
- Negative: one new dependency and a baseline to maintain; V1 must match what Hibernate created in every existing environment (the `validate` startup check catches a mismatch, at the cost of a failed first deploy); the quarantine rule creates customers that need manual follow-up; other services keep `ddl-auto: update` until their own stories.
- Follow-ups: Rex adds the MySQL test instance and a pre-deploy backup step; Tess builds representative duplicate-email fixtures (EC-11); a later Task for the other services' schemas.

## Alternatives considered

- **One-off reviewed SQL script run by Rex.** Smallest dependency footprint. Rejected as the primary: no record of what ran in which environment, each environment can drift, and the next schema change would face the same gap. Acceptable as a stopgap if the Tech Lead refuses a dependency, with the same V2 to V4 content and a run-log kept in `docs/ops/`.
- **Liquibase.** Equivalent capability. Rejected only because Flyway's plain SQL is simpler to review for a team with no migration experience and the changes here are small; XML or YAML changesets add a second language. Not a strong preference.
- **Keep `ddl-auto: update`, add a nullable column, tighten later.** Rejected: cannot backfill, cannot add the constraint, and silently masks drift. Fails AC-14 ("enforced by the data store").
- **Backfill in Java application code at startup.** Rejected: runs on every instance start, harder to prove idempotent, and mixes migration with service logic.

## Revision History

| Rev | Date | Author | Summary of changes |
|-----|------|--------|--------------------|
| 1.0 | 2026-12-02 | Aldo (for Lex) + Ranbir Singh | Initial version, proposed. Not decided: the Tech Lead accepts or changes it. |
| 1.1 | 2026-12-02 | Aldo (for Lex) + Ranbir Singh | Status proposed -> accepted on the Tech Lead's approval ("accept all" -> "option b"). Body unchanged. |
