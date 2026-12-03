---
name: sdlc-write-tests
description: >-
  Writes and gates tests from a spec: AC-to-test mapping, test_preview audit, coverage, tool matrix,
  flaky tests. Use when writing tests, auditing a test_preview, or triaging a flaky, failing or
  inherited test.
license: Proprietary — see framework/NOTICE.md
metadata:
  type: task
  buddies: "tess, cody, aldo"
  phase: "03-04"
  source: sdlc-pack
  version: "1.40.0"
---

# sdlc-write-tests — Generate and gate tests from the spec

> Workflow for AI when generating, organising, and gating tests. Loaded with the spec.

## Rules that always apply

- No untagged skip / `@Disabled`, retry or longer timeout. Flaky: fix now if the cause is clear, else a skip tagged `quarantined:YYYY-MM-DD` + a `flake-quarantine.json` row, owner logged, ≤ 24 h. Inherited, not CI-ready: CI-deferred (owner + expiry, `§12.10`).
- Each AC and edge case has a `test_preview` row (lite: `test_mapping`); one test per row, with its ID.
- Browser UI: each user-facing AC gets an authored Playwright E2E flow.
- Integration = the real boundary (DB / HTTP / broker); mocked = a unit or slice test.
- One test runner per project, contract tests included — never Pytest in a non-Python repo.
- A new dependency, any scope, needs an accepted ADR first — no build-file edit (pom.xml, package.json, *.csproj, requirements) without it.
- Nothing built or run → "not compiled, tests not run", never "done", "complete" or "ready to commit"; never a made-up coverage pass.

## Workflow

Follow these steps in order; each ends with **NEXT**. "Load `<skill>`" = the Skill tool in Claude Code,
or open `.claude/skills/<skill>/SKILL.md` in Copilot / Cursor; skip a load already done for this task.

1. **Readiness.** Load `sdlc-prepare-deliverable` and run its "Order — before every deliverable" for
   these tests (inputs, the existing tests, the effort estimate, a 2–4 line confirmation). Ready here =
   the spec with its `test_preview` (a lite spec: `test_mapping`), "AC → Test Mapping".
   **NEXT:** step 2.
2. **Stack knowledge.** Load `sdlc-stack-<stack>` for each stack in `agent.md §12.2` the code under test
   uses (agent code: also `sdlc-stack-agentic-ai`) — read its index, then its testing topic and only the
   other topic files the tests need (always the security topics for input, auth, data or secrets).
   **NEXT:** step 3.
3. **Map.** Every AC and edge case has its row ("AC → Test Mapping"); scope with `test-scope.json` when
   it exists ("Change-scope handoff from coding"). A Feature journey: "Cross-Story integration tests". A
   Phase 02 audit: "Auditing a `test_preview`".
   **NEXT:** step 4 (an audit only: step 6).
4. **Write.** Stay on the project's runner ("Existing-test-framework preservation", "Tool Matrix
   (canonical)"), read `references/runner-conventions.md` now, place each test by "Test Pyramid". A flaky
   or inherited test: "Flaky tests", "Pre-existing / inherited tests (CI-deferred)".
   **NEXT:** step 5.
5. **Run and judge.** Run the tests and the coverage, then the judge ("Coverage Gate", "Coverage
   Rules"); flag the "Anti-Patterns".
   **NEXT:** step 6.
6. **Hand over.** The verdict per AC and what is still open. After the user approves: load
   `sdlc-sync-artifacts` and follow it ("Artifact sync after QA"; sub-agent: return the file path and the
   open questions instead). Phase complete or a status is to change: load `sdlc-hand-off`.
   **NEXT:** done — end with a next-step suggestion to the user.

## Goal
Generate tests directly from the spec's `acceptance_criteria`, `edge_cases`, `security`, and perf SLOs.
Coverage is tied to the spec, not to developer judgement.

## Test Pyramid
- **Unit** — many. Pure functions, single-class behaviour, validators. Fast (< 100ms each). **Runs in G1** (on commit).
- **Integration** — fewer. Seconds. **Runs in G1**. Exercises the real boundary — a real test DB, the
  HTTP stack, the broker (e.g. Testcontainers); only third-party services outside it get test doubles.
  A test with the service or its repository mocked is a **unit or slice** test — name and file it so,
  never "integration".
- **Contract** — fewer. API surface vs `docs/api/openapi.yaml`. **Runs in G1**.
- **E2E** — fewer still. Real browser, real backend in test env. Slow but high signal. **Runs in G3** (on staging after deploy).
- **Load / perf** — only when the spec declares SLOs. **Runs in G3** (on staging — needs real infrastructure for meaningful p95/p99).

If the inverse pyramid emerges (mostly E2E), reject and re-balance.

**Layer = observed behaviour, not location.** A test's layer is what it *does* (pure logic → unit; real
DB / queue / network / cloud SDK → integration; API surface vs `openapi.yaml` → contract; real browser →
E2E), not the folder or marker it happens to carry. For inherited (brownfield) suites Tess checks this
first and writes `docs/test-relocation-plan.md` — see the `sdlc-assess-brownfield` skill (Tess audit).

> **Why E2E and perf run in G3, not G1:** G1 fires on every commit — the code isn't deployed yet.
> E2E tests need a real browser hitting a real backend; JMeter needs real infrastructure to
> produce meaningful latency numbers. Both run in G3 after the code is deployed to staging.
>
> **This is about *where they run*, not *who writes them*.** Tess **authors** the E2E (Playwright)
> and perf (JMeter) tests from the spec — the pipeline only *executes* them later. Don't defer
> authoring to "the pipeline": a user-facing AC without an authored E2E flow is incomplete.

## AC → Test Mapping
Every AC and every edge case must appear in the spec's `test_preview` table. The AI populates this
table as part of spec authoring; it then generates tests against those rows. Each row → **exactly one
test**, carrying the row's Test ID (e.g. `US-1234.AC-3`).

**Lite spec (brownfield, `specs/US-####-lite.md` at `active`).** It has no `test_preview` and no
`edge_cases`: its GIVEN/WHEN/THEN ACs plus the `test_mapping` table replace them (G1's
`ac-coverage-check.py` reads `test_mapping` for a lite spec). Every AC has a `test_mapping` row; a row
that says "No test exists" is the work to do, not a reason to stop. Fill its Existing test / File
columns as you write each test.

**Author an E2E per user flow.** In a project with a browser UI, every user-facing AC / user journey
gets an **E2E (Playwright)** row here — as the first mapping row shows (`AC-1 → E2E → Playwright`) —
*on top of* its unit row. Tess writes these `*.spec.ts` flows from the acceptance criteria
(`test.step('AC-N — …')` per AC); they are not optional and not "the pipeline's job." Unit +
integration alone do **not** satisfy a user-facing AC. (An API-only service has no browser — see
"Fit the project's surfaces" below.)

| Source | Test ID | Layer | Tool |
|---|---|---|---|
| AC-1 | `US-####.AC-1` | E2E | Playwright |
| AC-1 | `US-####.AC-1.unit` | Unit | Pytest / Jest |
| AC-2 | `US-####.AC-2.contract` | Contract | Pytest (Python default) · Schemathesis (optional) |
| EC-1 | `US-####.EC-1` | Unit | Pytest |
| security | `US-####.SEC.authz` | Integration | Pytest |
| perf SLO | `US-####.perf` | Load | JMeter |

The tools shown are a Python project's: use your stack's rows of the Tool Matrix below.

## Auditing a `test_preview` (Phase 02, before `design_approved`)

Tess audits the table before the Tech Lead decides `design_approved` (Aldo, who fills it in Phase 02,
runs the same checks). A gap is flagged at Phase 02, and the spec does not advance to
`design_approved` until it is fixed.

- **ACs and edge cases** — count the ACs in `acceptance_criteria` and the rows with an `AC-*` source;
  the same for `edge_cases` and `EC-*` rows. A mismatch is a gap.
- **Security** — each threat in `security` / `threat_notes` (csrf, authz, replay …) has at least one
  integration test row.
- **Perf** — a perf SLO declared anywhere in the spec has a JMeter row.
- **Visual states** — each state named in the `ux:` section has a Playwright snapshot row.
- **User-facing ACs** — with a browser UI, each user-facing AC / user journey has an E2E flow row
  (Playwright) on top of its unit + integration rows; a spec is NOT test-ready with only unit +
  integration. E2E *runs* in G3 on staging, but *authoring* it is Tess's job now — don't defer it to
  "the pipeline."
- **Fit the project's surfaces** — ask only for the Tool Matrix rows of the surfaces the project has
  (`agent.md §12.2` stack, `§12.15` components, the spec's `ux:` block). An API-only service has no
  browser: its end-to-end layer is the contract + integration tests against the API (and G3's smoke
  test) — never ask for Playwright rows there. No perf SLO → no JMeter row.
- **Covered is covered** — before calling something missing, read every row's source and what its test
  asserts. A threat or AC that an existing row already exercises (e.g. an `EC-*` row that tests the
  IDOR case) is covered: say which row covers it, and suggest a cross-reference rather than a duplicate.
- **Lite spec** — audit the `test_mapping` table against the GIVEN/WHEN/THEN ACs instead (every AC → a
  row); there is no `test_preview` or `edge_cases` to ask for.

## Coverage Gate — deterministic + AI judge (belt and suspenders)

AC coverage is enforced two ways, because presence and quality are different questions:

**1. Deterministic (G1, `ac-coverage-check.py`).** Parses the active spec and **fails G1** if any
`AC-n` or `EC-n` has no row in `test_preview` (a lite spec: any `AC-n` with no `test_mapping` row).
This is the *presence/mapping* half — cheap, no AI — and it is what makes the phase-doc claim "G1
fails if any AC is unmapped" actually true. It cannot
judge whether a mapped test is any *good*, only that it exists.

**2. AI judge/actor (Tess).** After tests are generated, Tess acts as a **judge** verifying, per AC,
that the mapped tests actually exercise **both the happy path AND at least one negative/edge path** —
not just that a row exists. The loop:

1. **Judge** — for each AC and edge case, read its mapped tests and decide: does a test assert the
   happy outcome? Does a test assert the failure/negative outcome the AC/edge case implies? Emit a
   compact verdict per AC (`covered` / `happy-only` / `missing`), with the reason.
2. **Act** — regenerate **only** the missing cases (don't rewrite passing ones), then re-judge.
3. **Escalate** — after a **bounded** number of iterations (default **2**), stop and surface what's
   still uncovered to the human rather than looping. Never loop silently; never fabricate a passing
   verdict.

> **Model tier (per `framework/agents/core/model-and-retry.md` (core §8)):** run the judge at Tess's default **Tier 2 (Balanced)**;
> escalate to **Tier 3 (Heavy)** only for hard cases (complex business-logic ACs, subtle negative
> paths). This is our model-tier convention — not a fixed vendor/model choice.

The deterministic gate is the floor (mechanical, blocking); the judge is the ceiling (quality,
advisory-then-fix). A spec passes coverage only when every AC/edge case is both **mapped** and
**meaningfully tested**.

**Only what you ran counts.** Tests you could not build or run (no shell, a command refused) are
*"not compiled, tests not run"*: say so, list the commands to run (build, tests, coverage), and never
call them "done", "complete" or "ready to commit".

## Change-scope handoff from coding (optional, degrades gracefully)

To auto-scope generation/execution to what actually changed, Tess consumes an **optional** machine
handoff Cody emits at the end of coding — a generic `test-scope.json` (see the `sdlc-implement-story` skill):

```json
{ "changed_files": [{ "path": "src/api/orders.py", "layer": "api", "acs": ["AC-1", "AC-3"] }],
  "layers_touched": ["api", "db"] }
```

Tess uses it to prioritise the impacted layers/ACs first. **It is an execution-scoping aid, not the
source of truth** — the spec's `test_preview` remains authoritative, and when the file is absent or
stale Tess falls back to full spec-driven scoping with no loss of correctness. Never gate on it.

## Existing-test-framework preservation

Before generating tests, **detect the project's one established test pattern and runner, and stay on
it** — never introduce a second framework alongside it. If the repo already uses Jest, do not add
Vitest; if it uses `unittest`, do not scatter `pytest`-only idioms through it; match the existing file
layout, naming, fixtures, and assertion style. A mixed test estate is a maintenance tax and a CI-config
trap. When the project genuinely has none, pick from the Tool Matrix and record the choice
(`agent.md §12.5`). This complements the stack-aware guideline loading and the brownfield CI-deferred
handling below ("Pre-existing / inherited tests"). (See the anti-pattern below.)

## Tool Matrix (canonical)

Before you pick or use a tool, load the `sdlc-stack-<stack>` skill for the stack under test and read its
testing topic (`Recipe: Testing`; for a frontend, its Angular / React / Vitest recipes): that stack's
runner set-up, test layout and examples.

| Layer | Tool | CI gate | Use when |
|---|---|---|---|
| Unit (Python) | **Pytest** | G1 (on commit) | Backend logic, validators, services |
| Unit (JS/TS) | **Jest** or **Vitest** (Angular: `ng test`, Vitest by default since v21) | G1 (on commit) | UI components, reducers, utilities |
| Unit + integration (Java / Kotlin) | **JUnit 5** (via Maven or Gradle; coverage **JaCoCo**) | G1 (on commit) | Services, domain logic, Spring slices — whatever the build's `test` phase/task runs |
| Unit + integration (.NET) | **xUnit** (or the project's NUnit / MSTest; coverage **coverlet**) | G1 (on commit) | Services, domain logic, ASP.NET Core `WebApplicationFactory` tests |
| API contract (Python) | **Pytest** with AI-generated assertions against `docs/api/openapi.yaml` | G1 (on commit) | Every new or modified endpoint — one test per response code per operation |
| API contract (Java / Kotlin) | **JUnit 5** + **RestAssured** or **MockMvc**, same assertions | G1 (on commit) | As above |
| API contract (.NET) | **xUnit** + **`WebApplicationFactory`**, same assertions | G1 (on commit) | As above |
| API contract (TypeScript) | **Jest** / **Vitest** + **supertest**, same assertions | G1 (on commit) | As above |
| E2E + visual regression | **Playwright** | G3 (on staging) | User flows in a real browser against deployed app |
| Load / performance | **JMeter** | G3 (on staging) | Spec declares latency / throughput SLOs |

**Optional layer** (off by default; opt in per project via `agent.md §12.5`):

| Layer | Tool | Use when |
|---|---|---|
| API contract (property-based) | **Schemathesis** or **Dredd** | High API churn, regulated workloads, large external surface — want the property-based generator on top of the AI-generated contract tests |

Project-specific extensions go in `agent.md §12.5`. Do not introduce additional tools without an ADR:
a new dependency of any scope (a test library too) needs an accepted ADR first — never edit the build
file (`pom.xml`, `package.json`, `*.csproj`, `requirements*.txt` / `pyproject.toml`) without it.
Use only the rows for the surfaces the project has: no browser UI → no Playwright; no perf SLO → no
JMeter.

## Conventions

The conventions per runner — Playwright, Pytest, JUnit, xUnit / NUnit / MSTest, Jest / Vitest, the API
contract tests, Schemathesis / Dredd, JMeter — are in
[references/runner-conventions.md](references/runner-conventions.md): read your runner's part before
you write its tests.

## Coverage Rules
- Default threshold: **≥ 80% on changed lines**. *Editorial default — see `agent.md §6` for provenance (the source proposal cites "3× test coverage" as an outcome, not a percentage gate).* Project may raise via `agent.md §12.5` — the root pipeline's `coverageThreshold` parameter carries it to G1; it can only be raised, lowering it needs a `§12.11` waiver.
- Coverage on new files: ≥ 80% absolute (same provenance).
- Coverage tools: `pytest-cov` (Py), `jest --coverage` / `vitest --coverage` (JS/TS).
- Coverage report attached to the PR; G2 reads it.
- Past the %, audit for: "did not throw" assertions, time-of-day or sleep-based timing, shared mutable
  state, and mock + real-DB mismatch (integration tests must use a real test DB).

## Flaky tests (§6 flake-quarantine)

A flaky test passes and fails on the same code. Triage it the day it shows up:

1. **Confirm and look it up** — re-run it alone and in the suite; check "Known flakes" in personal memory
   (it may be a repeat).
2. **Diagnose** — usually one of the anti-patterns below: a sleep-based wait, shared mutable state, test
   order, time of day, an unmocked external call, a race in fixture setup.
3. **Fix now** when the cause is clear (a deterministic wait, an isolated fixture, a fake clock).
4. **Otherwise quarantine and log it** — both: skip it with the reason `quarantined:YYYY-MM-DD` (the
   skip takes it out of the run; `flake-check.py` reads the tag from a JUnit report) **and** add its
   row to `flake-quarantine.json` (`[{"test": "<node id>", "quarantined_at": "YYYY-MM-DD"}]` — the
   ledger G1 checks). Log it in "Known flakes" with an owner, and fix it within the day: G1's
   `flake-check.py` fails the build once a quarantine is older than **24h** (`agent.md §6`).

Never hide a flake behind a retry, a longer timeout or an untagged `@skip` / `@Disabled` /
`[Fact(Skip = …)]` — not even "for now" with a ticket link: the tagged skip plus its quarantine row
(step 4) is the only way to park a flaky test.

## Pre-existing / inherited tests (CI-deferred)

On a **brownfield** repo, inherited tests that can't run in CI yet — heavy AI/ML libs, real external
API calls, absent services, a stale requirements file — are **CI-deferred**, not silently skipped.
Each is recorded in `agent.md §12.10`'s `excluded_tests_file` (a markdown table: `| Test ID | Owner |
Expiry | Reason |`, stable pytest node ids or paths), the count is published next to coverage, and the list is
**enforced shrink-only** in G1 (`deferred-tests-check.py`): a new deferral not in the registry, or a
row past its expiry, fails G1. Turn G1 on against the **CI-safe** set first; a deferred test comes up
to standard when its code is next touched (Tess triages this — see the `sdlc-assess-brownfield` skill).
A test file that **fails at import** cannot be deferred with a marker — it yields no test, and its
collection error stops the whole G1 run. Put its path in G1's `pytestIgnorePaths` (`pytest --ignore`)
and give it a path row in the registry; G1 counts ignored paths and import failures as CI-deferred too.

**"CI-deferred" is NOT §6 "flake-quarantine".** Flake-quarantine is for *flaky* tests and **blocks
merge after 24h**; CI-deferred is for *inherited-not-yet-CI-ready* tests carried with an owner + expiry.
Different mechanisms — never conflate them. A bare `@skip` with no registry row is forbidden.

## Cross-Story integration tests (Feature `test_strategy`)

A user journey that spans several Stories (e.g. SSO sign-in → migration → revoke) is tested in the
Feature spec's `test_strategy` (`framework/specs/_TEMPLATE_feature.md`), NOT on any single Story.
Generate it as a Playwright journey, `e2e/<feature-slug>-journey.spec.ts`, and pin the Figma frame
versions the same way Story specs do (Tess audits this at the Feature's Phase 02 approval).

## Anti-Patterns

Flag these in a review or audit — don't silently fix them:

- Tests that assert "no exception thrown" with no behavioural assertion.
- `time.sleep` / `setTimeout` waits in tests — use deterministic waits (Playwright `expect`, fakes).
- Snapshot tests that swallow regressions (huge auto-generated snapshots no human reads).
- One test that asserts five ACs at once.
- Mock + real-DB mismatch: integration tests that mock the DB. Use a real test database.
- A test called "integration" with the service, repository or HTTP layer mocked (e.g. a MockMvc test
  over a mocked service) — it's a unit or slice test; rename it, and map the integration row to a test
  that crosses the real boundary.
- Disabled / skipped tests merged without a linked issue and removal date. For a flaky or inherited
  test a ticket is not enough: it needs its `quarantined:` skip tag and `flake-quarantine.json` row, or
  its §12.10 CI-deferred registry row.
- **Mixing test frameworks/runners in one project** — adding Vitest where Jest is established, or
  `pytest`-only idioms into a `unittest` estate. Detect the one existing pattern and stay on it
  (see "Existing-test-framework preservation").
- **A `test_preview` row with no real assertion behind it** — a mapping that exists to satisfy the
  deterministic gate but whose test only asserts "did not throw" (the AI judge is what catches this).

## Artifact sync after QA

After the test audit is complete, offer to commit and push any artifacts modified:

- `docs/deferred-work.md` — test-related findings logged as deferred work
- `docs/test-baseline.md` or coverage reports — updated baselines
- `framework/agents/memory/_lessons/*.md` — testing lessons discovered
- `specs/US-####.md` — if spec gaps were found and `spec_sync_log` updated

Follow the `sdlc-sync-artifacts` skill (Artifact sync).
