# Lessons — <domain or component name>

_Last meaningful update: YYYY-MM-DD_

> Cross-buddy institutional memory for this domain. Every buddy reads this when the active
> work touches this area. See `memory/_lessons/README.md` for the writing contract.
>
> Every entry: a date, the fact, and `By: <person> (<buddy>)` — the person who confirmed it. Optional:
> `Framework impact: <what the framework itself should change>` when the lesson shows a framework gap
> (a wrong tool name, a missing rule): Sam collects these for the framework team.

## Decisions in force

<!-- Dated, ADR-linked where applicable. Supersession-aware: when a new decision lands,
     mark the old one as superseded; remove it only after enough time has passed that
     nobody will reach for it. Example:
     - 2026-04-15 — Adopted OIDC via Microsoft Entra ID (ADR-0010). Replaces ADR-0007.
     - 2026-05-02 — Session storage in redis cluster mode (ADR-0011).
-->
- _no entries yet_

## Vendor quirks

<!-- Non-obvious behaviours of external systems / libraries that the team has hit. The
     thing you'd otherwise tell every new joiner verbally. Example:
     - IdP rate-limits /token at 200/min per client. AC-3 (unexpected error) fires more
       often than spec'd if we exceed.
-->
- _no entries yet_

## Patterns to reuse

<!-- Idioms, helpers, conventions that are the right answer in this domain. Example:
     - Correlation ID propagation: use app.http.client, not requests directly.
     - Audit logging on every callback (success + failure) — schema in app/audit/schema.py.
-->
- _no entries yet_

## Anti-patterns observed

<!-- Things the team tried that didn't work and shouldn't be tried again without new
     information. Example:
     - Mocking the IdP in integration tests is flaky; use the real fake-OIDC fixture.
-->
- _no entries yet_

## Open questions

<!-- Things unresolved. Date them; assign an owner if there is one. Lex surfaces these
     in the weekly digest. Example:
     - Refresh-token rotation policy — proposed in ADR-0013 (draft).
     - Multi-tenant identity mapping — no decision; Sofia investigating.
-->
- _no entries yet_

## Operational guardrails

<!-- Hard-learned behavioral rules from real errors. Promoted from personal memory when
     the error is cross-cutting (would affect other buddies or users). Format:
     "BEFORE [action], CHECK [condition]" + what went wrong.
     These are RULES, not suggestions — every buddy checks them before the matching action.

     Example:
     - 2026-06-07 — BEFORE modifying any PR (PATCH/PUT/amend): check PR state first —
       verify status != "completed". PRs can be merged between turns by teammates.
       Learned: Rex tried to PATCH PR #5809 after it was already merged → TF401181.
       Affects: any buddy using `az repos pr` commands.
       By: giulia (Rex)
     - 2026-05-15 — BEFORE triggering a pipeline run: verify the YAML file exists in
       the TARGET branch, not just locally. Learned: pipeline triggered on a branch
       where YAML hadn't been pushed → pipeline failed to start.
       Affects: Rex, Cody (when running CI locally).
-->
- _no entries yet_
