# sdlc-assess-brownfield — reference: Per-buddy audit scope

> Part of the `sdlc-assess-brownfield` skill. What each specialist buddy reads, checks and produces in
> its Phase 0B audit. The invoked buddy reads its own section; Lex reads all of them at 0C.

## Ada (BA / PO) — Requirements audit

**Reads:** ADO work items via MCP (Epics, Features, Stories in active + upcoming scope)

**Checks:**
- Do Stories have acceptance criteria? Are they testable (GIVEN/WHEN/THEN)?
- Are there orphan Stories (no parent Feature)?
- Do Features have a clear scope boundary?
- Are priorities and sprint assignments consistent?
- Is there a product backlog with clear ordering?

**Produces:**
- Per-item readiness score for **every** current- and next-sprint story: `spec-ready` /
  `needs-rework` / `too-vague` / `skip`
- For **current-sprint** `spec-ready` items: writes the lite spec now (template `framework/specs/_TEMPLATE_story_lite.md`; rules in SKILL.md → "Lite spec template"). Next-sprint
  items get theirs in the normal workflow (see "Lite specs — which stories get one, and when")
- For a story whose spec already exists outside the repo (`spec_drafted`): commits that file instead
- For `needs-rework` / `too-vague` items: lists what's missing with severity (their lite spec comes after
  the rework, before coding)
- Recommendation: which items to spec first (active sprint wins)

## Aldo (Architect) — Architecture audit

**Reads:** Codebase structure + existing docs + config files. Deep scan adds: entry points, models, module boundaries.

**Checks:**
- What's the actual tech stack? (→ pre-fills §12.2)
- Are there implicit architecture decisions that need ADRs?
- Does the code follow any recognisable patterns from the WAF patterns library?
- Is there an existing API contract (OpenAPI, Swagger, Postman collection)?
- Are there existing architecture diagrams? What format?
- Data model: is there a schema, migrations tool, or just raw SQL?

**Produces:**
- **Writes** the `agent.md §12` pre-fill into `agent.md` — `§12.2` tech stack, `§12.3` folder
  structure (with Cody) — marked draft (see "Pre-fill goes into the files")
- **Codebase map — architecture half** (`docs/codebase-map.md`): layering, integration points,
  external systems, cross-cutting concerns (auth/logging/error handling). See the template below.
- **Writes** `product-context.md`: Domain Glossary, Key Flows, External Systems — marked draft
- Retroactive ADR candidates — list of decisions found in code that should be documented
  (each marked `status: accepted (retroactive)`, not `proposed`)
- Reference architecture diagram (Mermaid) from discovered components
- Pattern alignment report: which WAF patterns are in use vs which are missing
- Technical debt items → `docs/deferred-work.md`

## Cody (Developer) — Code quality audit

**Reads:** Code structure. Deep scan adds: source files for anti-pattern detection.

**Checks:**
- Does the code structure match framework conventions? (§12.3 folder layout)
- Which coding guideline applies? (the `sdlc-stack-python`, `sdlc-stack-typescript-frontend` skill, etc.)
- Anti-patterns from the forbidden-patterns list (empty try/catch, print logging,
  hard-coded URLs, mutable defaults, inline SQL, etc.)
- Existing linting/formatting configuration (ESLint, Ruff, Prettier, etc.)
- Dependency health: outdated, deprecated, or vulnerable packages

**Produces:**
- §12 alignment report (what matches, what diverges)
- **Codebase map — code half** (`docs/codebase-map.md`): module/package boundaries, where domain
  entities and code live, the "how to add a feature here" recipe, and 3–7 canonical exemplar files.
  See the template below.
- **Writes** `product-context.md` Codebase Patterns (canonical example + ADR per pattern) and
  `agent.md §12.4` lint / format / logging conventions — marked draft
- Anti-pattern findings with file locations (deep scan only)
- Guideline match recommendation (which `sdlc-stack-<lang>` skill fits)
- Deferred work entries for non-urgent code quality items

## Tess (QA) — Test audit

**Reads:** Test folder structure + CI test stages. Deep scan adds: test files for quality.

**Checks:**
- Test framework(s) in use (Pytest, Jest, Playwright, etc.)
- Test folder structure: unit / integration / e2e separation
- Coverage: is there a coverage tool configured? What's the current baseline?
- Test anti-patterns: did-not-throw, sleep waits, mocked DBs in integration tests,
  snapshot tests without human review
- AC coverage: can existing tests be mapped to ADO acceptance criteria?
- **Pyramid-layer disposition of inherited tests (FIRST — before CI-readiness).** Is each test shelved
  in the layer it actually belongs to? Classify every inherited test by **observed behaviour, never by
  its current folder, file name or marker** — those are exactly what may be wrong:

  | Observed behaviour (evidence) | Correct layer | Target |
  |---|---|---|
  | Pure logic — no I/O, no network, no DB/session fixture, no `sleep`, no env-dependent config; < 100 ms | **Unit** | `tests/unit/` · `@pytest.mark.unit` |
  | Real DB / queue / cache / filesystem / cloud SDK / HTTP to another service (imports such as `sqlalchemy`, `psycopg`, `redis`, `requests`/`httpx` against a live host, `boto3`, `azure.*`; fixtures like `db_session`; `DATABASE_URL`-style env) | **Integration** | `tests/integration/` · `@pytest.mark.integration` |
  | Asserts the API surface against `docs/api/openapi.yaml` (schema validation, Schemathesis) | **Contract** | `tests/contract/` · `@pytest.mark.contract` |
  | Drives a real browser / a deployed URL (Playwright, Selenium) | **E2E** | `e2e/` (runs in G3, never G1) |

  A test sitting in `tests/unit/` that opens a real DB passes CI-readiness triage on paper (no external
  credentials) and still breaks G1 the moment G1 is pointed at `unit` — which is what later pushes Rex
  into ad hoc pipeline workarounds (folder exclusions, padded timeouts). Disposition catches it first,
  and the fix is to **move the test, not to bend the pipeline**. Collect evidence cheaply: imports and
  fixtures per file, `pytest --durations=0` for timing, and a run with the network disabled.
- **CI-readiness of inherited tests (critical before G1 is turned on).** G1 is designed for **fast,
  offline, self-contained** unit tests. Inherited tests often are the opposite and will fail in CI for
  reasons unrelated to the change. Flag tests that: need heavy AI/ML libraries that exhaust the CI
  runner's memory; make **real external API calls** needing credentials; depend on services not present
  in CI (vector stores, `mem0`, live DBs); or rely on an **outdated/oversized requirements file** (e.g.
  still pulling frameworks the current stack dropped). Because gates run in sequence, a G1 that fails on
  these blocks G2/G3 from ever being validated.

**Produces:**
- **Writes** `agent.md §12.5` test strategy (frameworks, markers, coverage baseline, the CI-safe set) — marked draft (see "Pre-fill goes into the files")
- Test coverage baseline (number + trend if CI history available)
- Test-to-AC mapping: which ADO items have test coverage, which don't
- Anti-pattern findings with severity
- Recommendation: coverage target for new changes vs retroactive coverage
- **Test relocation plan** (`docs/test-relocation-plan.md`) — the disposition result, one row per
  inherited test (or per file when every test in it behaves the same):

  | Current path | Observed behaviour (evidence) | Correct layer | Target path | Action | Severity |
  |---|---|---|---|---|---|
  | `tests/unit/test_orders.py::test_persist` | opens a real Postgres session (`db_session` fixture) | Integration | `tests/integration/test_orders.py` | move | block |
  | `tests/unit/test_pricing.py::test_quote` | pure maths, then posts the quote to a live API | Unit + Integration | `tests/unit/…` + `tests/integration/…` | split | block |
  | `tests/integration/test_validators.py` | pure validation, no I/O | Unit | `tests/unit/test_validators.py` | move | fix |
  | `tests/test_api.py` (marked `unit`) | validates responses against `openapi.yaml` | Contract | `tests/contract/test_api_contract.py` | recategorize | block |

  **Actions:** `move` (right test, wrong place) · `split` (pure-logic assertions extracted into a unit
  test, the I/O part becomes an integration test) · `recategorize` (fix the marker where the project's
  layout is not folder-based) · `keep` (already correct). **Severity:** a mis-shelved test that G1 would
  run and fail for an environment reason is **block** — fixed before the gates go live, not discovered
  after; mis-shelved but harmless to G1 (a pure unit test in `integration/`) is **fix**. Each `block`
  row gets a named owner. **Not yet machine-enforced:** there is no pipeline check equivalent to
  `deferred-tests-check.py` for this — it relies on the block severity, the named owner, and G1 staying
  advisory (`gate_onboarding_mode: true`) until the plan's `block` rows are done.
- **CI-readiness triage** — runs on the **relocated** suite. A correctly shelved integration test that
  needs a service CI lacks is CI-deferred; a mis-shelved test is moved, **never** deferred — deferring it
  would hide the defect. The triage is a list splitting inherited tests into **CI-safe** vs **CI-deferred**
  (mark `@pytest.mark.skip`/`describe.skip` with an **owner + expiry**, recorded in `§12.10`'s
  `excluded_tests_file`, count published next to coverage; the list may only shrink — a test file that
  **fails at import** cannot be marked: it goes in G1's `pytestIgnorePaths` with a path row), plus a
  requirements-file cleanup list. **"CI-deferred" is not §6 "flake-quarantine"** (which blocks merge
  after 24h) — distinct names for distinct mechanisms. Recommendation: **G1 runs the CI-safe set**; it
  is not made Required over non-CI-ready inherited tests (gate onboarding mode keeps it advisory until
  the triage is done). When sizeable, this becomes its **own
  enabler Task / user story** ("make the inherited suite CI-ready"), not a silent blocker on the first
  real change.

## Rex (DevOps) — Pipeline audit

**Reads:** CI/CD pipeline definitions + infrastructure config.

**Checks:**
- How many pipeline stages exist? What do they run?
- Map existing stages to G1 (test generation) / G2 (code review) / G3 (merge checks)
- Are there quality gates (test pass required, coverage threshold, lint check)?
- **Does an ADO pipeline OBJECT actually exist and run?** A committed `azure-pipelines.yml` with no
  pipeline definition pointing at it runs nothing. A leftover "*-test" pipeline with zero runs is the
  classic tell. Confirm the object exists and has a green run — not just that the YAML is present.
- **Is the pipeline pointed at the project's real default branch** (`agent.md §12.1`), or an example
  value (`development`, …) that doesn't match the repo?
- **Are the gates actually enforced?** "Runs on PR" ≠ "blocks a PR" — is there a Build Validation
  **branch policy** making the pipeline Required? Without it, red gates don't block merges.
- **Any carried-over project-specific steps?** (e.g. another project's image-build step, service
  connections, container names) — these break the shared template out of the box; flag for removal.
- **Reconcile the existing pipeline — don't blindly replace it.** A clean reference gives a *target*,
  not an instruction. Sort **each existing stage/step** into **keep · delete · fix**; **fix the trigger**
  so its branch comes from `§12.1` (a wrong-branch trigger is the classic brownfield defect); ensure
  **one pipeline object per repo** (extra ones make the branch policy land on the wrong pipeline). When
  a step's purpose is unclear, **flag it — do not delete it.** Then add the gate imports, then the
  branch policy.
- Deployment strategy: manual, CD, blue-green, canary?
- Environment configuration: how are secrets managed? Feature flags?
- Infrastructure as Code: Terraform, Bicep, ARM, or manual?

**Produces:**
- **Writes** `agent.md §12.9` pipeline / deployment as found, and `§12.15` `components:` when the repo has more than one component — marked draft
- Pipeline gap analysis: which G1/G2/G3 gates exist vs missing
- Deployment maturity assessment
- **A remediation backlog of enabler Tasks on the *current* solution** — one Task per gap, ordered by
  risk, covering the **full CI baseline** (per the `sdlc-check-platform-prerequisites` skill → "CI
  baseline — the four mandatory steps"), not just stage wiring:
  - "**reconcile** the existing pipeline (keep/delete/fix each step; fix the trigger to the §12.1
    branch; one pipeline object per repo) — adopt `azure-pipelines.root.yml` as the target, don't blindly
    overwrite; remove carried-over project-specific build steps"
  - "point the pipeline at the §12.1 default branch (not an example value)"
  - "wire Preflight + G1 + G2 + G3 into the root pipeline"
  - "**create the ADO pipeline object** from the YAML and confirm one green run"
  - "**set the Build Validation branch policy** so the gates are Required (block PRs on red)"
  - "turn the gates on **as setup configured them: G1 + G2 + G3-Static on every PR from the first
    pipeline run** (`docs/ops/gate-config.md`); if the inherited suite isn't CI-ready yet (Tess's
    relocation plan `block` rows + test triage still open), set `gate_onboarding_mode: true` (§12.10,
    with its `advisory_until` date) so a red G1 doesn't stop G2 or the G3-Static security scans from
    being validated — the gates become Required in the branch policy by `advisory_until`; **G3-Deploy
    later**, once there is a registry and a deployed environment (`§12.14 deploy_readiness: ready`)"
  - "provide the last project-owned script (`smoke-test.py`) and pick the secret scanner
    (ADO Advanced Security or the free `gitleaks` fallback, recorded in §12) — the other gate adapters ship"
  - "set `traceabilityBaselineCommit` in the root pipeline to the commit that made the assessment **official** (Phase 0D): `git log --reverse --format=%H -S "assessment_status: official" -- framework/agent.md` (first line). Everything before it — the pre-framework history, setup's framework commit and every Phase 0 assessment commit — is preparation, not product work, so G3 spec traceability checks only what comes after. Set it when wiring G3, which on brownfield always follows the assessment" (Rex edits the YAML — the team does not)
  - "seed the security baseline (`seed-baseline.py --seed --out docs/ops/security-baseline.json` — a
    project file, never under `framework/`) and the `excluded_tests_file`; wire the
    `§12.11` waiver registry (enforced by `waiver-check.py`)"
  These are **enablement work, not product User Stories** — Rex owns them, tracked as Tasks / enablers
  (ask for the item; never a `TS-*-MAINT` id); they do **not** flow through Ada's requirements gate
  (see `agent.md §2`, Product vs enablement work). The team fixes the pipeline gaps *first*, so the
  gates are live **and enforced** before product features start. **Rex never reports the CI baseline
  "done" while the pipeline object is missing, a run has never gone green, or no branch policy is set.**
- **Debt filing ownership (so pre-existing findings become tracked work, not a silent amnesty):**
  **Rex files the security-baseline debt** — each seeded `security-baseline` finding becomes a
  risk-ordered maintenance Task (`TS-####` — never a new `TS-*-MAINT` id, `agent.md §9.1`) with a
  **named engineering remediation owner** and a
  date. **Tess files the CI-deferred test debt** — each row in `§12.10 excluded_tests_file` carries an
  owner + expiry and, when sizeable, a "make the inherited suite CI-ready" enabler Task, again with a
  named remediation owner. Debt with no named owner is not "filed" — the backlog only shrinks when
  someone owns each item.
- Migration plan: incremental pipeline improvements per sprint
- IaC recommendations if manual provisioning found
- **Platform pre-flight — not part of the assessment.** Many brownfield teams have nothing deployed
  yet, so the assessment never waits on cloud access. Rex runs the platform pre-flight
  (the `sdlc-check-platform-prerequisites` skill) in **his first session with the team after the
  assessment**, scoped by `agent.md §12.14 deploy_readiness`: `ready` → cloud + CI, verifying setup's
  answers; `not_ready` → CI checks only, cloud when the team is ready; `not_applicable` → CI checks only.
  The migration plan carries it as **one** Rex item ("platform pre-flight — first Rex session"), not as
  a list of platform findings. On a **shared platform RG/account** the pre-flight records existing IDs
  and **skips foundation provisioning**; missing RBAC is routed to scoped platform requests.
