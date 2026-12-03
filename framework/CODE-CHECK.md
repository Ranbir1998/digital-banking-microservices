# CODE-CHECK.md — Final Review Checklist

> The semantic review contract, run **by the buddy** (Cody/Rex) before a PR. **CI G2 does not run an
> AI review** — it runs deterministic checks (Ruff/ESLint/mypy/tsc, spec-alignment, advisory fp-check);
> the items below are the buddy's judgement pass. A failing item blocks merge unless an ADR waives it.

---

## Pre-Review

- [ ] PR title format: `<level>-####: <subject>` — typically `US-####` (Story) or `TS-####` (Task) for code work (Conventional Commit prefix).
- [ ] PR description includes: spec link · ADR links (if any) · AC checklist · `test_preview` mapping · risk + rollback notes.
- [ ] Linked **Story** spec (`specs/US-####.md`) is in `status: design_approved`, `implemented`, or `merged`. Tasks ride their parent Story's status — the parent Story spec must meet the same bar.
- [ ] Branch follows `feature|bugfix|hotfix/<US|TS>-####-<slug>` convention.

## Spec Alignment

- [ ] Every AC in the spec has at least one passing test referenced in `test_preview`.
- [ ] Every `edge_cases` entry has at least one negative test.
- [ ] Implementation does not introduce behavior absent from the spec. If it does, `spec_sync_log` is updated **in this PR**.
- [ ] No silent divergence from `data_model` or `api_contract`.

## Correctness

- [ ] Logic matches the AC `GIVEN/WHEN/THEN` literally — not "close enough".
- [ ] Error handling: specific exception types, no empty handlers.
- [ ] Boundary conditions covered (empty inputs, null, max sizes, concurrent calls).
- [ ] Idempotency declared and tested where the spec requires it.
- [ ] No dead code, commented-out blocks, or `TODO` without a linked ADO item.

## Reuse (cross-project pattern check)

- [ ] No utility, component, helper, or pattern reinvented that already exists in the org-wide shared
      repo or in another project's published library — checked against `agent.md §12.8` (Cross-project
      component registry) and `product-context.md` Cross-project Components.
- [ ] If a similar pattern exists but cannot be reused (incompatible API, different runtime), the PR
      description records why; an ADR is added if the divergence is structural.

## Tests

- [ ] Coverage on changed lines ≥ 80% (editorial default — see `agent.md §6`; project may raise via `§12.5`).
- [ ] No flaky tests added; existing flake-quarantined tests not extended.
- [ ] E2E tests use Playwright; unit Python uses Pytest; unit JS/TS uses Jest/Vitest.
- [ ] **API contract tests** present for every new or modified endpoint: AI-generated Pytest
      assertions against `docs/api/openapi.yaml` are the default. (Schemathesis / Dredd
      property-based generation is *optional* per `agent.md §12.5`.)
- [ ] Performance tests (JMeter) present when the spec declares perf SLOs.
- [ ] Tests are deterministic — no `sleep`, no time-of-day dependence, no shared mutable state.

## OpenAPI Lint (when PR touches `docs/api/openapi.yaml`)

The buddy applies these checks when a PR modifies the OpenAPI spec; Spectral is the optional
deterministic CI lint (`agent.md §12.5`). The checklist below is
the canonical layer.

**Structural validity:**
- [ ] `docs/api/openapi.yaml` parses as valid OpenAPI 3.x (the AI loads the OAS JSON schema
      and validates against it).
- [ ] Every `$ref` resolves; no `$ref` siblings (e.g. an object that has both `$ref` and
      `description` at the same level).
- [ ] `operationId` is present, unique across the entire file, and follows the project's
      naming convention (camelCase by default).

**Required fields on every operation:**
- [ ] `summary` — one-line, present-tense action ("Create order").
- [ ] `description` — at least one sentence.
- [ ] `tags` — at least one; consistent with `docs/api/openapi.yaml#components/tags`.
- [ ] Success response (`200`, `201`, `204`, etc.) defined.
- [ ] Error responses for the failure modes implied by the spec's `edge_cases` (e.g. EC-1
      → `400`, security threat → `401`/`403`).

**Examples mandatory:**
- [ ] Request body has at least one `example` or `examples` entry.
- [ ] Every response with a body has at least one example.
- [ ] Examples are realistic (no `"foo": "bar"` placeholders).

**Error responses use the shared schema:**
- [ ] Every error response `$ref`s `#/components/responses/ErrorResponse` (or equivalent
      shared schema), not an inline error object.
- [ ] Error responses cite a stable error code that maps to the spec's `edge_cases`.

**Path style:**
- [ ] Paths are kebab-case (`/order-items`, not `/orderItems` or `/order_items`).
- [ ] No trailing slash on paths.
- [ ] Public paths begin with a version prefix (`/v1/`, `/v2/`, …).

**Breaking-change discipline:**
- [ ] If the PR removes or renames a request/response field, changes a response code, or
      changes a path: a new versioned path is introduced (`/v2/...`); the old path stays
      until the deprecation window expires.
- [ ] Deprecated operations are marked `deprecated: true` and document the replacement.

**OWASP API Security (Top 10) — the AI walks this list explicitly:**
- [ ] **API01 Broken Object Level Authorisation** — every operation that takes a resource ID
      documents the authz check or notes "Public" if intentional.
- [ ] **API02 Broken Authentication** — `security` defined at operation or root level for
      every protected operation.
- [ ] **API03 Excessive Data Exposure** — response schemas don't return more than the AC
      requires; PII / sensitive fields explicit in the spec's `security.pii`.
- [ ] **API04 Resource Consumption** — pagination on any list endpoint that can grow; rate
      limits documented in the API description.
- [ ] **API05 Broken Function Level Authorisation** — admin / privileged operations have
      distinct security definitions, not the same as user-facing ones.
- [ ] **API06 Unrestricted Access to Sensitive Business Flows** — high-stakes operations
      (payment, account deletion) document throttling / abuse-prevention.
- [ ] **API07 SSRF** — operations that take URLs as input document the allowlist / validator.
- [ ] **API08 Security Misconfiguration** — no debug endpoints exposed; CORS policy documented.
- [ ] **API09 Improper Inventory Management** — deprecated endpoints clearly marked; no
      undocumented endpoints in `openapi.yaml`.
- [ ] **API10 Unsafe Consumption of Upstream APIs** — when this service consumes external
      APIs, response validation rules are documented in `docs/integrations.md`.

Findings format (mirrors a linter for familiar output):
```
[severity] docs/api/openapi.yaml:<line> — <check failed> (rule: <check name>)
why:    <one line>
how:    <fix or doc link>
```

## Security

> For a structured, per-category walk of these items — OWASP Top 10 (2025) + API Security Top 10 (2023)
> + LLM Top 10 (2025) + Agentic Top 10, each **CWE-tagged** — run the opt-in
> `sdlc-review-security` skill (the optional fifth reviewer of the buddy-side code review).
> This checklist is the summary; that skill is the workflow. The requirement baseline is **OWASP ASVS
> 5.0 Level 2** unless `agent.md §12.5` records another level.

- [ ] `security` section of the spec was honored (auth scopes, data classification, PII).
- [ ] No secrets, credentials, tokens, or connection strings in code, configs, or PR description.
- [ ] OWASP Top 10 (2025) considered: injection, broken access control, IDOR, SSRF, deserialization, etc.
- [ ] The language guideline's **Security-sensitive patterns** followed for what the change touches —
  token validation, password storage, crypto/randomness, file paths, mass assignment, rate limits,
  CORS/CSRF/headers, logging & error handling (the `sdlc-stack-<stack>` skill for each stack in
  `agent.md §12.2` `stack` — its security topic files).
- [ ] New or upgraded dependencies come from the lockfile, pinned, and were justified (ADR for a new
  top-level dependency) — OWASP A03:2025 Software Supply Chain Failures.
- [ ] **Security gates green** (canonical scanner set): **secret scanning (gitleaks) in G1** · SAST (**Opengrep**) + OSS dependency + licence (**osv-scanner**) in G3-Static · **OWASP ZAP** + **grype** image scan in G3-Deploy. On brownfield, only *new* findings block (baseline); waivers are machine-enforced (`waiver-check.py`).
- [ ] New dependencies have approved licenses (no GPL-family or AGPL without legal approval).
- [ ] Logging does not leak PII or secrets.

## Performance

- [ ] No new synchronous I/O on hot async paths.
- [ ] Database queries use indexes; N+1 patterns avoided.
- [ ] Pagination on any list endpoint that can grow.
- [ ] Spec perf SLOs verified by JMeter run (when applicable).

## Docs

- [ ] `docs/api/openapi.yaml` updated for any public API change; OpenAPI Lint section above passes (AI by default; Spectral optional per `agent.md §12.5`).
- [ ] ADR added/updated if architecture changed.
- [ ] `docs/integrations.md` updated if upstream/downstream services changed.
- [ ] `product-context.md` glossary updated if new domain term introduced.
- [ ] Release-note entry drafted for the next deployment.

## Sign-Off

- [ ] G1 (test gen) green.
- [ ] G2 (lint, types & spec alignment) green.
- [ ] G3 (security & compliance) green.
- [ ] `definition_of_done` checklist in `specs/US-####.md` fully checked.
- [ ] **ADO work-item linkage verified**: spec ID resolves to an active ADO work item, and that work
      item references this spec file. (Required by G3 — proposal slide 11.)
- [ ] Tech Lead approval recorded.

---

## When something is waived
A standing waiver of a rule/gate lives in the **`agent.md §12.11` waiver registry** (rule ID · owner ·
justification · ADR · expiry · status) and auto-lapses at its expiry date. A PR that relies on one
must cite an `active`, non-expired registry row in its description and tag the Architect. A genuinely
one-off PR exception is documented inline + ADR-linked but **does not carry over** — every later PR
re-asserts compliance or re-justifies. An expired-but-still-relied-on waiver blocks merge.
