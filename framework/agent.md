# agent.md

> Base manual for AI assistants and humans working in this repository.
> Sections **§1 – §11** are **shared and identical across every adopting repo**. Do not edit them in a project.
> Section **§12 Project Overrides** is the **single project-specific pivot** — every per-project deviation lives there.

---

## §1 Purpose

This document tells AI assistants (Cursor, Copilot) and humans how we build software here.
It pairs with `AGENTS.md` (the always-on rules) and the skills in `.claude/skills/` (workflows and knowledge, installed by setup). Together they form the **shared context**
that the proposal calls "Layer 1" + "Layer 2".

Goals:
- One quality bar across all teams.
- AI output that is correct on the first try, not on the third PR round.
- Specs as the single source of truth, not tribal knowledge.

## §2 Operating Model

- **Spec-driven workflow**: Spec → Review → Build → Verify → Sync. No code starts before a Tech-Lead-approved spec.
- **Three-layer context**: org standards (this file + `AGENTS.md` + the skills in `.claude/skills/`) · project context (`§12` + `product-context.md` + `docs/`) · task spec (`specs/US-####.md`).
- **Three CI gates** *(canonical definition — every buddy answers about the gates from here; a role changes which gate a buddy **acts on**, never what a gate **is** or when it runs):*
  - **G1 — tests.** Unit + integration + contract tests, coverage, flake check. **Runs on every commit/push to a PR branch** (a PR can't go green without it). Template: `framework/pipelines/azure-pipelines.g1.yml`.
  - **G2 — deterministic code checks (no LLM in CI).** Lint + types (**Ruff · ESLint · mypy · tsc** — the enforcers for FP-01/02/03/04/08/09), the **spec-alignment** check, and an **advisory** FP-06/07 heuristic (`fp-check.py`). **Runs on the PR, after G1** (`dependsOn: G1`). The four-reviewer **semantic** review runs **buddy-side** (Cody/Rex, the `sdlc-review-code` skill) with whole-repo context a CI diff cannot give — it is not a CI gate. Template: `azure-pipelines.g2.yml`.
  - **G3 — security, compliance & integration (two tiers).** **G3-Static** (SAST **Opengrep** · SCA + licences + source SBOM **osv-scanner** · spec traceability · PR summary comment) is checkout-only and **runs on the PR + push, after G2** — so the security gate can block a merge (`runG3: true`, `g3StageCondition: succeeded()`). **G3-Deploy** (container build → **grype** image scan → push · E2E Playwright · load/perf JMeter · **OWASP ZAP** DAST · release note) needs a registry + deployed staging and runs **per environment** (`runG3Deploy: true` once the platform-prerequisites gate is `go`). **Secret scanning is NOT in G3 — it moved to G1** (`gitleaks`, every PR). On brownfield a **baseline** means only *new* findings block; **waivers** are machine-enforced (`waiver-check.py`). Bandit / Trivy / Dependency-Check / SonarQube are optional (§12.5). Templates: `azure-pipelines.g3-static.yml`, `azure-pipelines.g3-deploy.yml` (composed by `g3.yml`).
  - **Enforcement mechanism (ADO):** G1, G2 and **G3-Static** are made *required* on PRs by a **Build Validation branch policy** on the target branch — the `pr:` trigger alone runs them but does **not** block a bad PR. **G3-Deploy** runs on **merge to the protected/release branch** (and/or an **Environment approval check** before deploy). ADO has **no native "on PR approval" trigger** — don't design around one. A committed pipeline YAML also does nothing until the **ADO pipeline object** is created from it. Full adoption steps: `framework/pipelines/README.md` + the `sdlc-check-platform-prerequisites` skill (CI baseline).
  - These three are **automated CI gates**, distinct from the **two human gates** in §4 (`requirements_approved`, `design_approved`) — review checkpoints, not pipeline stages. Standing up the gates is Rex-owned **enablement**, not a product feature (see "Product vs enablement work" below).
- **Precedence & inheritance** *(the single ordering rule — other files point here, they do not restate it)*: rules flow **org standards → project context (§12) → task spec**. A lower layer may **extend or narrow** a higher layer but **never weaken** a non-negotiable or security rule. Resolve conflicts in this order: the §1–§11 non-negotiables are a **floor** no lower layer can lower; §12 overrides the base **only where the base invites it** (§12.4, §12.5 — "extend, never weaken"); within those bounds the approved spec is authoritative for task content; and `_BUDDY_BASE.md` PRIORITY-0 safety rules always apply. **Skills sit below all of these:** the always-on rules (`AGENTS.md` and this file) > the buddy core (`_BUDDY_BASE.md`) > the pack's `sdlc-*` skills > approved external skills (§12.16) — a skill adds a procedure and never overrides a rule. On any unresolved conflict, **surface it — never silently pick a side**.
- **Product vs enablement work**: the spec workflow and the "no code without an approved spec" guard apply to **product / behavioural** work (Ada → Aldo → Cody → Tess). **Enablement / platform work** — CI/CD gate setup, IaC, pipeline scaffolding, spikes — is **Rex-owned**, tracked against a **Task / enabler** (or a §9.1 synthetic maintenance item), and does **not** require a product User Story. The CI gates are the machinery the workflow runs on, not a deliverable that flows through it.

### §2.1 Tailoring vs framework change — who owns which file

Every improvement lands in one of two places, and the difference decides whether a framework update
will keep it or overwrite it. Buddies classify an improvement against this table before proposing it
(see `framework/agents/core/improvement-and-deferred.md` "Proactive improvement loop"); Sam's Process
Improvement Report tags each action with the owner here.

**Project-owned — tailor these freely; they survive a framework update.** These are yours: either
not shipped under `framework/`, or copied once at setup and never overwritten.

| File / area | Notes |
|---|---|
| `agent.md §12` (all sub-sections) | The project pivot. Copied **once** (first-run only), so your edits stay. Narrow/extend the base here — do **not** rewrite §1–§11 (see below). |
| `product-context.md` | Vision, personas, glossary — yours. Copied once. |
| `specs/**` | Your Epics / Features / Stories / Tasks. |
| `docs/**` | ADRs (`docs/adr/`), `docs/ops/gate-config.md`, `docs/ops/platform-prerequisites-*.md`, metrics, codebase-map, migration plan. |
| Your **own** domain lesson files in `framework/agents/memory/_lessons/` (e.g. `auth.md`, `payments.md`) | You create them; they are **not** shipped, so an update never touches them. |
| Your root pipeline `azure-pipelines.yml` and `pipelines/smoke-test.py` | The project's own pipeline entry + the one project-owned gate script. |

**Framework-owned — shipped and refreshed on every update.** A local edit here is **overwritten** on
the next `setup` unless it is tracked (see the exception path). The right way to change one is a **new
framework version by the core team**, so every project benefits and no one carries a per-update merge.

| File / area | Why it is shared |
|---|---|
| `agent.md §1–§11` | The org baseline — identical across every adopting repo. Extend/narrow it from `§12`, never by rewriting it here. |
| `framework/agents/*.md` + `_BUDDY_BASE.md` | Buddy prompts + shared doctrine. |
| `.claude/skills/sdlc-*` (installed by setup from the framework pack) · `framework/guidelines/*.md` · `framework/patterns/*.md` | Skills, language/devops guidelines, architecture patterns (the guidelines and patterns are the sources setup turns into the `sdlc-stack-<stack>`, `sdlc-devops-guide` and `sdlc-architecture-patterns` knowledge skills). |
| `framework/pipelines/azure-pipelines.*.yml` · `framework/pipelines/scripts/*` (except `smoke-test.py`) · `zap-baseline.conf` · `gitleaks.toml` · `scanner-pins.json` | The shared gate templates + adapters. Configure them from your **root pipeline parameters** (`docs/ops/gate-config.md`), don't edit the templates. |
| `framework/AGENTS.md` (installed as the managed block in the root `AGENTS.md`) · `framework/CLAUDE.md` · `copilot-instructions.md` · `CODE-CHECK.md` · `spectral.yaml` · `TOOLING-BOM.md` | The generated rules sources + review checklist + BoM. |
| Spec/template files (`framework/specs/_TEMPLATE*`, `framework/templates/*`) | The shapes every project starts from. |
| The **starter** lesson files (`ci-gates.md`, `code-review.md`, `coding-standards.md`, `specs-and-requirements.md`, `infrastructure.md`) | Shipped seeds — your real lessons go in your own domain files above. |

**The exception path — a framework file you must change for this project only.** Register it in
`.framework-customized` (one path per line). The updater backs those files up to `.framework-backup/`
**before** overwriting, and the Dev Lead re-applies/merges after the update (skill
`sdlc-sync-artifacts`, "Customization tracking"). Use it sparingly: if a change is generally useful, propose it as a
**framework version** instead — that removes the per-update merge entirely and gives it to every team.

## §3 Repo Map

```
<repo>/
│
├── framework/              # the SDLC framework pack — SHARED, committed, updated by the Dev Lead
│   ├── agent.md            # THIS FILE — §1–11 shared doctrine, §12 project-specific
│   ├── VERSION             # framework version (single source of truth)
│   ├── CODE-CHECK.md       # final review checklist (G2)
│   ├── spectral.yaml       # OpenAPI lint ruleset
│   ├── AGENTS.md           # always-on rules for every AI tool → installed as the root AGENTS.md (managed block)
│   ├── skills/             # the workflows buddies follow — Agent Skills, one folder each → installed to .claude/skills/
│   │   ├── <name>/SKILL.md            # front matter (name, description) + body; optional references/ · assets/
│   │   ├── sdlc-draft-spec/           # spec authoring + gap analysis (Ada)
│   │   ├── sdlc-design-ux/            # UX spec, Figma handoff, a11y (Faye)
│   │   ├── sdlc-implement-story/ · sdlc-describe-pr/   # spec-bound implementation + PR description (Cody)
│   │   ├── sdlc-write-tests/          # test generation from ACs (Tess)
│   │   ├── sdlc-review-code/ · sdlc-review-security/   # PR review automation (Cody / Rex)
│   │   ├── sdlc-draw-architecture-diagrams/ · sdlc-write-adr/ · …   # C4 / sequence diagrams, ADRs (Aldo)
│   │   ├── sdlc-run-adversary-review/ # optional red-team pass (Ada / Aldo / Cody / …)
│   │   ├── sdlc-assess-brownfield/    # Stage 0 assessment (Lex-orchestrated)
│   │   ├── sdlc-capture-baseline/ · sdlc-track-kpis/ · sdlc-run-sprint-ops/ · …   # sprint KPIs + adoption (Sam)
│   │   ├── sdlc-check-platform-prerequisites/  # cloud / ADO pre-flight (references/azure.md · aws.md · gcp.md)
│   │   └── sdlc-start-session/ · sdlc-hand-off/ · sdlc-manage-memory/ · …   # shared buddy procedures
│   ├── patterns/           # architecture patterns library (Aldo) — WAF pillars; source of sdlc-architecture-patterns
│   │   ├── reliability.md             # circuit breaker, retry, bulkhead, timeout, idempotency
│   │   ├── security.md                # auth placement, token lifecycle, zero-trust, secrets
│   │   ├── cost-optimization.md       # caching, connection pools, rate limiting
│   │   ├── operational-excellence.md  # error model, versioning, migrations, gateway
│   │   └── performance-efficiency.md  # pagination, bulk ops, async messaging, BFF
│   ├── guidelines/         # per-language coding recipes (Cody) — sources of the sdlc-stack-<stack> / sdlc-devops-guide skills
│   │   ├── python.md · java.md · dotnet.md
│   │   ├── typescript-frontend.md · typescript-backend.md
│   │   ├── agentic-ai.md              # LangGraph + Azure (load alongside a language)
│   │   └── devops.md                  # pipelines, IaC (Rex)
│   ├── specs/              # spec TEMPLATES only (real specs live at repo root, below)
│   │   ├── _TEMPLATE.md               # index → level-specific templates
│   │   ├── _TEMPLATE_epic.md          # Epic    (intent only)
│   │   ├── _TEMPLATE_feature.md       # Feature (coordinates Stories)
│   │   ├── _TEMPLATE_story.md         # Story   (the canonical unit)
│   │   ├── _TEMPLATE_story_lite.md    # condensed brownfield Story
│   │   └── _TEMPLATE_task.md          # Task    (technical sub-work)
│   ├── templates/          # platform-prerequisites.md, etc.
│   ├── scripts/platform/   # discover-azure / -ado / -aws / -gcp.ps1
│   ├── pipelines/          # CI gate definitions
│   │   ├── azure-pipelines.g1.yml     # G1 — unit / integration / contract tests
│   │   ├── azure-pipelines.g2.yml     # G2 — lint, types & spec alignment (no LLM in CI)
│   │   ├── azure-pipelines.g3.yml     # G3 — security / license / E2E
│   │   └── zap-baseline.conf
│   └── agents/             # buddy DEFINITIONS (your local config is GENERATED from these)
│       ├── _BUDDY_BASE.md             # shared buddy core (always-on; procedures live in skills/)
│       ├── core/                      # the core's references (read when their moment comes)
│       ├── ada / aldo / cody / faye / tess / rex / lex / sam-*-buddy.md
│       ├── README.md
│       └── memory/                    # project-scoped buddy memory
│           ├── README.md
│           └── _lessons/              # cross-buddy lessons (_TEMPLATE.md)
│
├── product-context.md      # vision, personas, glossary, key flows — SHARED, committed
│
├── AGENTS.md               # always-on project rules for Cursor, Copilot, Claude Code — SHARED, committed (managed block)
├── .claude/skills/         # installed skills: task skills + generated knowledge skills — SHARED, committed
│                           #   (read natively by Claude Code, GitHub Copilot and Cursor)
│
├── specs/                  # the actual spec instances — SHARED, committed
│   ├── E-####.md · F-####.md          # one per ADO Epic / Feature
│   ├── US-####.md · TS-####.md        # one per ADO User Story / Task
│   └── US-####-lite.md                # condensed brownfield specs (graduate → US-####.md)
│
├── docs/                   # project documentation — SHARED, committed
│   ├── adr/                           # NNNN-<slug>.md architecture decisions
│   ├── api/openapi.yaml               # canonical API contract
│   ├── integrations.md                # upstream / downstream catalog
│   ├── releases/                      # release notes (Rex)
│   ├── codebase-map.md                # brownfield Stage 0: durable code/architecture map
│   ├── brownfield-migration.md        # brownfield Stage 0: migration plan (Lex)
│   └── deferred-work.md               # brownfield: tech-debt backlog
│
└── ── GENERATED locally per person by the setup script · GIT-IGNORED (never committed) ──
    ├── .cursor/rules/                 # Cursor: <buddy>.mdc (your role's buddy always on)
    ├── .cursor/mcp.json               # MCP servers (local paths / auth)
    ├── CLAUDE.md                      # Claude Code: @AGENTS.md import + your primary buddy appended
    ├── .claude/agents/                # Claude Code: <buddy>.md
    ├── .sdlc/memory/                  # personal buddy memory (one file per buddy, every AI tool)
    ├── .github/copilot-instructions.md# Copilot: entry + your primary buddy appended
    ├── .github/agents/                # Copilot: <buddy>.agent.md (pick it in the Chat agent dropdown)
    └── .vscode/mcp.json               # Copilot MCP config
```

**Two layers, one repo.** Everything under `framework/` plus `product-context.md`, `specs/`,
`docs/`, the root `AGENTS.md` and `.claude/skills/` is **shared and committed** — the team pulls it
and works from the same source of truth. The tool-specific config (`.cursor/`, `.claude/agents/`,
`CLAUDE.md`, `.github/agents/`, `.github/copilot-instructions.md`, MCP files) is
**generated locally per person** by the setup script and **git-ignored** — each teammate gets the
buddy matched to their role, so it must never be committed (a pull would overwrite everyone's
buddy with the last pusher's).

## §4 Spec Workflow

The workflow honours the ADO hierarchy (Epic / Feature / User Story / Task) and uses **two
review gates**: Phase 01 Requirements approval and Phase 02 Design approval. Story-level specs
go through both; Epics and Tasks use the simpler single-gate variants documented in their
templates. ADO remains the official tracking system; specs are the source of truth for
technical content. Sync between them runs through the **ADO MCP client** at every status
transition — the **recommended path**. Azure CLI (`az devops`) scripts and manual updates in
ADO are technically possible fallbacks; neither is recommended because both reintroduce the
manual friction the framework is designed to remove.

1. **Generate (Phase 01)** — AI drafts the spec at the right level (`E/F/US/TS`) from the ADO
   work item, using the `sdlc-draft-spec` skill. Phase 01 minimum bar for Story specs is `id` +
   `summary` + `acceptance_criteria` (GIVEN/WHEN/THEN) + `definition_of_done`. Phase 02 fields
   may be left as `pending_design`.
2. **Review (Phase 01 gate — Tech Lead)** — Reviews intent. Target: **15–30 min, one pass**
   (lower end for typical stories; upper end for denser ACs / complex parents).
3. **Approve (Phase 01 gate)** — the Tech Lead approves explicitly; the AI assistant (Ada) then sets
   `status: requirements_approved` (who decides and who records each transition: the `sdlc-hand-off`
   skill) and runs the ADO MCP sync (*update the work item* — §10 "ADO operations") to mirror spec link, ACs,
   DoD, and status tag back to the ADO work item. Append to `ado_sync_log`.
4. **Elaborate (Phase 02)** — Architect / Tech Lead fills in the deferred fields: `data_model`,
   `api_contract`, `edge_cases`, `security`, `dependencies`, `test_preview`. Authors any new
   ADRs; updates `docs/api/openapi.yaml` and `docs/integrations.md`.
5. **Approve (Phase 02 gate — Architect / Tech Lead)** — Reviews technical realisation; after the
   explicit approval the AI assistant (Aldo) sets `status: design_approved`. ADO MCP sync mirrors
   finalised technical content (data_model summary, api_contract link, dependencies as predecessor
   links, status tag).
6. **Build (Phase 03)** — Developer + AI implement against the `design_approved` spec, with
   `AGENTS.md` + `framework/agent.md` + the active spec loaded.
7. **Verify (Phase 04)** — G1 (unit/integration/contract tests from ACs) → G2 (deterministic lint/types + spec alignment; semantic review buddy-side) → G3 (E2E + perf on staging after merge).
8. **Sync (continuous)** — If implementation reveals spec gaps, update both the spec and the
   code in the **same PR** with a `spec_sync_log` entry, and re-run the ADO MCP sync.
9. **Deploy (Phase 05)** — G3 (security/license/secrets scan) + manual approver. ADO MCP sync
   transitions the work item to `merged` and links the release note.

## §5 Coding Standards

- **Simplicity (YAGNI)**: write the **simplest implementation that satisfies the AC** — no speculative abstraction, parameters, config, indirection, or generality beyond what the spec requires. Prefer readable straight-line code over clever/premature structure. Add complexity only when a concrete requirement forces it; if a simpler version passes the ACs, that's the version to ship.
- **Naming**: project-language conventions (snake_case Python, camelCase JS/TS, PascalCase types/components). No abbreviations except domain-standard (`id`, `url`, `db`).
- **Errors**: catch specific exception types; never empty handlers; always log context (request id, spec id where relevant).
- **Logging**: structured (key=value or JSON). Levels: `debug` (dev only), `info` (lifecycle), `warn` (recoverable), `error` (action required). Never `print` / `console.log` in production code.
- **Configuration**: infrastructure from environment (`pydantic-settings` / `.env`), validated at startup. No hard-coded secrets, URLs, ports, or environment names.
- **Secrets & credentials**: ALL secrets (API keys, connection strings, tokens, certificates) must be stored in a **secrets vault** (Azure Key Vault, AWS Secrets Manager, or HashiCorp Vault — see `framework/patterns/security.md`, installed as the `sdlc-architecture-patterns` skill). Applications retrieve them at runtime via vault SDK or managed identity — never from `.env` files in production, never from code, never from repo config. `.env` files are acceptable only for local development with non-sensitive test values. G3 pipeline enforces this via secret scanning — ADO Advanced Security (with Push Protection) where licensed, else the free `gitleaks` fallback (§8).
- **Externalized content** (not env vars): operator-facing copy, workflow templates, procedure text, evidence labels, and agent mock fixtures live in versioned repo config (e.g. `config/agents/*.yaml`) or LangFuse (LLM prompts only) — never inline in graph nodes, service implementations, or route handlers. Override path via project-specific env var (see §12.4). **Content placement matrix:**

  | Content type | Where it lives | NOT here |
  |---|---|---|
  | Secrets, API keys, connection strings, certificates | **Secrets vault** (Key Vault / Secrets Manager) — runtime injection via managed identity or vault SDK | `.env` in production, code, repo config, pipeline definitions |
  | Non-secret config (base URLs, feature flags, timeouts) | `.env` / settings (`pydantic-settings`) | code |
  | LLM system/user prompts | LangFuse (+ repo YAML fallback) | Python/TS files |
  | Deterministic workflow copy (status checks, procedure steps, evidence templates) | Repo config YAML (e.g. `config/agents/`) | node implementations |
  | Mock / CI LLM fixtures | `tests/fixtures/` or repo config | inline in test code |
  | Operator UI labels | Frontend i18n (see ADR-0015) | backend code |
  | Behaviour / ACs | Specs (`specs/*.md`) | anywhere else |

- **Comments**: explain **why**, not **what**. Prefer clear names and structure over comments — a comment earns its place only when the code can't express the *why*; skip comments that restate the code. **Keep them maintained:** when you change code, rewrite the whole comment to describe *current* behaviour — never leave a changelog-style trail narrating only the latest edit.
- **Public API**: every change must update `docs/api/openapi.yaml` in the same PR.
- **No new top-level dependency** without an ADR.

## §6 Testing Standards

- Test pyramid: many unit, fewer integration, fewer E2E. Match the ratio implied in the `sdlc-write-tests` skill.
- Every AC → ≥1 automated test. Every `edge_cases` entry → ≥1 negative test. **Enforced in G1** by
  `ac-coverage-check.py` (deterministic — fails if any AC/edge case has no `test_preview` row); test
  *quality* (happy AND negative paths) is Tess's AI judge/actor loop (the `sdlc-write-tests` skill, "Coverage Gate").
- **Tools** (canonical):
  - Unit (Python): **Pytest**
  - Unit (JS/TS): **Jest** or **Vitest**
  - E2E: **Playwright** (browser + visual regression)
  - Load / performance: **JMeter** when the spec has perf SLOs
- **Optional layer** (off by default; enable per project in `§12.5` if you want it):
  - API contract testing: **Schemathesis** or **Dredd** against `docs/api/openapi.yaml`. When
    not enabled, contract correctness is verified by AI-generated integration tests in Pytest
    that assert against the OpenAPI spec for each new/modified endpoint (one test per response
    code per operation). The AI substitute covers ~80% of what Schemathesis catches without
    the property-based test runner; teams with high API churn or regulated workloads should
    keep the property-based generation and enable the optional tool.
- Coverage threshold on changed lines: **80%** unless §12 raises it. *Provenance:* the Strategic Proposal targets "3× test coverage" as an *outcome*, not a gate threshold. **80% is an editorial default** in this framework, chosen as an industry-standard floor; Engineering Management should confirm or revise this number before adoption. Projects that need a higher floor set it in `§12.5` (the root pipeline's `coverageThreshold` parameter carries it to G1); lowering it needs a `§12.11` waiver.
- Tests must be deterministic. Flake-quarantined tests block merge after 24h.

## §7 Review Standards

- The **review object is the spec, not the code** (proposal slide 08).
- Spec review: targeted at intent, ACs, edge cases, security. **15–30 min, one pass.**
- Code review: AI runs the `sdlc-review-code` skill and `framework/CODE-CHECK.md` automatically on every PR. Humans confirm; they don't re-discover.
- A PR cannot merge unless: **G1 green · G2 green · G3-Static green** · `definition_of_done` checked off · linked Story spec in `design_approved`, `implemented`, or `merged` status (Story specs only — Tasks ride their parent Story's status). The **G3-Deploy** tier runs per-environment after merge / on a release (it needs a registry and a deployed environment), so it gates a **release**, not a PR — the earlier "G3 green" wording was unsatisfiable, since the deploy tier is excluded from PR builds.

## §8 Security

- **Authn / Authz**: every endpoint declares required scopes/roles. Default-deny.
- **Data classification**: declared in the spec's `security` section. PII → encrypted at rest and in transit; never in logs.
- **Secrets**: never in code, configs in repo, ADO comments, or PR descriptions. Rotate on suspected exposure.
- **Requirements baseline**: **OWASP ASVS 5.0, Level 2** by default — the requirement set the spec's `security` block and the design are checked against. A project records a different level (`asvs_level`) in `§12.5`; lowering it below L2 is a §12.11 waiver.
- **Secure coding**: each `framework/guidelines/*.md` (installed as an `sdlc-stack-<stack>` skill, where these are the security topic files) opens its `## Security-sensitive patterns` section with that language's **Secure coding approach** (principles, framework built-ins, what the gates catch) followed by wrong/correct patterns per topic — authentication, password storage, cryptography, injection, SSRF, path traversal, mass assignment, rate limiting, CORS/CSRF/headers, XXE, logging & errors, ReDoS, supply chain.
- **Threat model**: at minimum consider OWASP Top 10 (2025) per change. Auth bypass, IDOR, injection, SSRF, deserialization explicitly checked in the `sdlc-review-code` skill.
- **Structured security review (opt-in)**: for code handling untrusted input, auth, secrets, or an LLM, run the `sdlc-review-security` skill — a per-category walk of OWASP Top 10 (2025) + OWASP API Security Top 10 (2023) + OWASP Top 10 for LLM Applications (2025) + OWASP Top 10 for Agentic Applications, each finding **CWE-tagged**. Enable it as the optional **fifth reviewer** in the buddy-side code review (`sdlc-review-code`) or run it standalone. It reasons over the categories the G3 scanners can't judge (broken access control, business-logic authz, prompt injection); the scanners stay mandatory. Its write-time counterpart is the `## Security-sensitive patterns` section in each `framework/guidelines/*.md`.
- **Scans** — canonical tooling; the full set, licences and gate mapping are in
  **`framework/TOOLING-BOM.md`**. **Not "all open source":** the Semgrep registry rules and the
  SonarQube analyzers both moved to source-available licences in late 2024, which is why the SAST
  engine is **Opengrep** (LGPL-2.1), not Semgrep. The mandatory baseline is six tools; the rest are
  `§12.5` opt-ins enabled at setup.
  - **Lint + types (G2)**: **Ruff** (Python) and **ESLint** (JS/TS) are the real enforcers for
    FP-01/02/03/04/08/09; **mypy** / **tsc** type-check. Brownfield adopts on changed files.
  - **SAST (G3-Static)**: **Opengrep** — multi-language, local **pinned** ruleset (never a live
    registry fetch), no telemetry, inter-procedural taint. **Bandit** is an optional Python-depth
    add-on.
  - **OSS dependency + licence + source SBOM (G3-Static)**: **osv-scanner** — lockfile-native, so it
    reads `requirements.txt` / `package-lock.json` directly. `osv-gate.py` applies a four-class SPDX
    licence policy (network/strong copyleft and unknown block; weak/permissive allow).
    **Dependency-Check** remains an optional JVM/.NET add-on.
  - **Secret detection (G1)** — the **capability is mandatory** and runs on **every PR**, blocking on
    a finding. **`gitleaks` is the free default** (scans the PR diff; full history at onboarding);
    **ADO Advanced Security Secret Protection** is the licensed option and adds **push protection**
    (blocking the secret before it reaches the server — no free server-side equivalent). The pack
    ships a **`gitleaks` pre-commit hook** (`framework/hooks/pre-commit`) — the control that runs
    before the secret reaches the server and before any review sees the diff.
  - **DAST (G3-Deploy)**: **OWASP ZAP** — the **passive baseline** scan by default (missing headers,
    cookie flags, info leaks). It does **not** find SQLi/XSS/injection; for those, enable the
    **active full scan** (`zapScanMode: full`) against a **disposable** environment, since it mutates
    state.
  - **Container image (G3-Deploy)**: **grype** scans the built image **before push** (Trivy is an
    equivalent alternative; `trivy config` adds IaC misconfiguration checks in G3-Static).
  - **Spec traceability + ADO work-item linkage** — see the G3-Static stage.
  - **SBOM**: source SBOM from **osv-scanner**, image SBOM from the container scanner. A **release
    attestation, not a gate input**.
- **No LLM call runs in CI.** The semantic code review is buddy-side (the `sdlc-review-code` skill,
  Cody/Rex, whole-repo context); CI is entirely deterministic. FP-06/07 have an advisory heuristic
  check (`fp-check.py`, G2) that reports but does not block until promoted via `§12.10`.
- **Optional scanners** (off by default; enable per project in `§12.5`, prompted at setup):
  - **Spectral** for deterministic OpenAPI lint. **Schemathesis** for API contract property testing.
    **SonarQube Community Build** for long-horizon quality trend. **ADS Code Security** (CodeQL) where
    licensed. See `TOOLING-BOM.md §4`.
  - **SonarQube Community Edition** for long-horizon quality metrics (coverage trend, duplication
    density across the codebase). When not enabled, the buddy-side code review covers per-PR
    quality checks (`framework/CODE-CHECK.md` "Correctness" + "Reuse" sections).
- **License policy**: copyleft licenses (GPL family, AGPL) require legal approval before
  adoption. Permissive (MIT, Apache-2.0, BSD-2-Clause, BSD-3-Clause, ISC) are pre-approved.
- **Gate reachability (G-9)**: a gate that makes an outbound call — G3's staging deploy / ZAP, and the
  scanners reaching GitHub / PyPI / Docker Hub / `osv.dev` — only works if the CI
  agent can reach it. In a **deny-by-default tenant a hosted agent's egress IP cannot be allowlisted in
  practice** (published ranges exist but are large and rotate weekly), so the call 403s or times out.
  This is a topology problem, not a pipeline problem:
  run the job on a **fixed-egress agent** (self-hosted or a Managed DevOps Pool behind a NAT gateway)
  and allowlist it (`staticEgressPool` parameter), use a private endpoint, or run inside the network;
  mirror scanner rulesets internally and pin `opengrep --config` to a local copy. Flag an unreachable
  endpoint as a **blocking `Unreachable` gap at setup** (the `sdlc-check-platform-prerequisites` skill), and never
  let a "could not run" (403/timeout) be swallowed into a green gate. Record the choice in `§12`.

## §9 Commit / PR Rules

- **Commits**: Conventional Commits, with the spec ID first in the subject: `<type>(<scope>): <SPEC-ID> <subject>`. Example: `feat(orders): US-1234 add idempotent submission`. Types: `feat` `fix` `docs` `style` `refactor` `perf` `test` `build` `ci` `chore` `revert`, plus `spec` for Ada's spec-document commits.
- **Branches**: `feature/US-####-<slug>`, `bugfix/US-####-<slug>`, `hotfix/<slug>`, `lite/<slug>` (a lite change, §9.1).
- **PR description**: spec link · ADR links · AC checklist · `test_preview` mapping · risk + rollback notes.
- **Squash on merge** by default. Merge commit only when preserving history adds value.

### §9.1 Enforcement and exemptions

The §9 commit format is checked on every PR commit (G2) and again over the release range (G3):

| Layer | Tool | Hard fail or warn? |
|---|---|---|
| Local | `framework/hooks/pre-commit` (optional) is the **gitleaks** secret hook — it does not check the commit format. Cody writes the format; a `commit-msg` hook is a project choice | — |
| CI G2 | `framework/pipelines/scripts/spec-alignment.py` — **every commit in the PR range** | spec ID missing on any commit = hard fail; a cited spec missing or not approved = hard fail; Conventional Commits prefix = **warning**, hard fail with `requireConventionalPrefix: true` (`--require-conventional-prefix`) |
| CI G3 | `framework/pipelines/scripts/spec-trace.py` — every commit since the last release tag (or the traceability baseline) | spec ID = hard fail; a numeric id ADO says does not exist (404) = hard fail (ADO unreachable = warning); prefix = the same `requireConventionalPrefix` knob. It does **not** read `ado_sync_log` or work-item state — keeping `ado_sync_log` current is the buddies' job (`§4`), reviewed, not CI-checked |

**Exempt subjects:**

- Plain merge commits produced by `git merge`
  (`Merge branch '...'`, `Merge pull request #...`,
  `Merge remote-tracking branch ...`). These are tool artefacts, not
  user-authored commits.
- ADO-default merge subjects
  (`Merged PR <n>: <type>(<scope>): <SPEC-####> <subject>`). The wrapped
  subject still carries the format and is validated.

**Epic / Feature spec documents:** code is always traced to a Story or Task, so a commit
normally needs a `US-`/`TS-` id. The one exception is a commit that changes **only**
Epic/Feature spec documents (`specs/E-####.md`, `specs/F-####.md`) — Ada writes these, often
before any Story exists. It references that `E-`/`F-` id, e.g.
`spec(F-1200): Phase 01 requirements approved`. A commit that touches anything else alongside
them still needs a `US-`/`TS-` id.

**Synthetic spec IDs for routine maintenance:**

Framework-bot commits and dependency-update commits often have no
natural Story/Task to point at. Use a permanent synthetic Task work
item per maintenance category:

| Category | Example commit subject |
|---|---|
| Framework version bump | `chore(framework): TS-FRAMEWORK-MAINT update SDLC framework to v1.5.0` |
| Dependency upgrade (security) | `chore(deps): TS-DEPS-MAINT bump bicep CLI to 0.30.x` |
| Lint config tweak | `chore(lint): TS-LINT-MAINT widen ruff target-version to py312` |

The `TS-FRAMEWORK-MAINT`, `TS-DEPS-MAINT`, `TS-LINT-MAINT` work items
live as permanent open Tasks in ADO (not closed) so each has an
`ado_sync_log` to append to. The gates accept the `TS-*-MAINT` form
without an ADO lookup (they are synthetic by design). Each maintenance commit appends a one-line entry
to that Task's `ado_sync_log`.

Without these synthetic IDs, every framework upgrade fails G2 — which
is exactly the symptom observed when the framework chore-bot
produced ~12 spec-ID-less `chore: update SDLC framework` commits in
a row.

These three are the only `TS-*-MAINT` ids — never invent another (a
`TS-ORDERSERVICE-FP-MAINT` is not maintenance, it is untracked product work).
`TS-FRAMEWORK-MAINT` is framework upkeep only: a version update, lessons curation, a framework-file
customisation, the brownfield assessment's commits (a retroactive ADR among them). Gate wiring, CI
and IaC enablement cite their Task / enabler item — ask for it.

**Defect and Forbidden-Pattern fixes in product code** are product work, not maintenance:

- Tracked against the **Story** the code belongs to — branch `bugfix/US-####-<slug>`, the commit cites
  `US-####`, and a `spec_sync_log` entry when the fix changes observable behaviour — or against a
  **Task** (`TS-####`) whose parent Story is approved. Ask the user which work item it is; none yet →
  ask them to create the Task (or route to Ada for the Story).
- An **emergency fix in production** uses a `hotfix/<slug>` branch; it still gets a post-hoc Story
  spec, and its commits cite that Story's id.

**What the spec gates exempt is computed from the diff, never declared** (G1 AC coverage, G2 spec
alignment — `_speclib.enablement_exemption`):

- A maintenance id exempts a change only when **every** changed file is in its scope:
  `TS-FRAMEWORK-MAINT` — `framework/`, `.claude/skills/`, `AGENTS.md` and the framework's root files;
  `TS-DEPS-MAINT` — dependency manifests and lockfiles; `TS-LINT-MAINT` — lint configs. Product code in
  the same change → the spec gates apply.
- A `hotfix/<slug>` or `lite/<slug>` branch is exempt only for a **lite change**: at most 50 changed
  lines of product code in at most 5 files (test lines don't count), a test changed with it (FP-11),
  and nothing that is never lite — an endpoint added or changed, `docs/api/`, a dependency or build
  file, a database migration, `framework/`, a pipeline or IaC file, security-sensitive code (auth,
  security, crypto, tokens). Larger → it is a Story or Task, with its spec.
- "Documents only" (a spec or design commit before approval) is `specs/`, `docs/` and the shared
  lessons — but never `docs/api/` (the contract) or `docs/ops/platform-prerequisites-*.md` (the
  platform gate Preflight reads).

## §10 Tooling

- **IDE / AI**: Cursor (primary), Copilot (where licensed). Both load `AGENTS.md` + `framework/agent.md` + active spec; skills in `.claude/skills/` load on demand.
- **Work items (official source of truth)**: Azure DevOps (ADO). Hierarchy: Epic → Feature → User Story → Task. Spec ID format mirrors the level: `E-####` (Epic), `F-####` (Feature), `US-####` (Story), `TS-####` (Task) — the numeric portion is the ADO work-item ID.
- **ADO read/write from AI** *(recommended sync path)*: **ADO MCP client** (Microsoft's Azure DevOps MCP server). Loaded into Cursor / Copilot / Claude Code so the assistant can: read work items, render specs back into ADO fields (Acceptance Criteria, Description, Tags), set status tags at every gate, create predecessor links from `dependencies`, and post comments with `spec_sync_log` entries. Project credentials and project name configured in `§12.1`. **Alternative paths are technically possible but not recommended**: Azure CLI (`az devops`) scripts work but require ongoing maintenance; manual updates in ADO work but are slow and error-prone. Both reintroduce the friction the framework removes.
- **CI/CD**: Azure Pipelines. A Preflight stage + the gate stages (G1 / G2 / G3-Static / G3-Deploy). The stage templates call scripts in `framework/pipelines/scripts/` — **the gate adapters ship runnable** (tests/coverage, gitleaks secret gate in G1, Ruff/ESLint/mypy/tsc, Checkstyle/Spotless, `dotnet format` + spec-alignment + fp-check in G2, Opengrep SAST + osv-scanner SCA/licence + ZAP + grype gates in G3, spec-trace, release-note, THIRD-PARTY-NOTICES, the PR-comment poster, baseline + waiver enforcement; **no AI key — no LLM runs in CI**; needs only an ADO PAT for PR comments). **Only `smoke-test.py` is project-owned** (needs the app's routes); `preflight.py` fails the run on a missing script, an unset required variable, a platform gate that isn't `go`, or a malformed §12.11/§12.10 registry. See `framework/pipelines/scripts/README.md`.
- **Framework feedback**: monthly, the Dev Lead forwards the **framework feedback pack**
  (`framework/scripts/feedback_pack.py`, built by the metrics pipeline) to the framework team — counts,
  rates and framework names only, never a name, prompt, code, work item or project detail. Where it goes:
  `§12.17`.
- **API contracts**: OpenAPI 3.x. Lint with **Spectral** (rules at `framework/spectral.yaml`), enabled per project in `§12.5`; the buddy-side review also checks the `CODE-CHECK.md` "OpenAPI Lint" items. (No LLM lint runs in CI.)
- **Diagrams**: Mermaid in Markdown for ADRs. No binary diagram formats in the repo.
- **Design**: Figma. UX specs link Figma node IDs; never embed PNGs as primary truth.
- **Figma read access from AI**: **Figma Dev Mode MCP server** (Figma's official, 2025+). Two deployment modes — Remote (hosted by Figma at `https://mcp.figma.com/mcp`, available on all paid plans; **recommended default**) and Desktop (local server at `http://127.0.0.1:3845/mcp`, requires the Figma desktop app + a Dev or Full seat). The MCP exposes: design tokens / variables, component hierarchy, layout data, code generation from selected frames, and Code Connect integration. Used by Ada (UX spec authoring), Cody (UI implementation), and Tess (visual-regression baseline review). Per-project config in `§12.1`.

### ADO operations — what the buddies call, on any server release

The framework names **operations**, never a project's or a release's tool names. Organisation,
project and team come from `§12.1` (`ado_mcp_project`, `ado_mcp_team`), never from an example.
Use the server's tool for the operation as **your tool list** shows it (Claude Code prefixes it
`mcp__azure-devops__`; Cursor and Copilot show it under the server's name). If the operation isn't in
the list, say so — never invent a tool name.

| Operation | `@azure-devops/mcp` today: tool · `action` |
|---|---|
| Read a work item (fields, revision, relations) | `wit_work_item` · `get` (`get_batch` for several) |
| Update fields, state, tags (the status sync) | `wit_work_item_write` · `update` — read first, then prepend `{"op": "test", "path": "/rev", "value": <rev>}` so a concurrent edit fails instead of being overwritten |
| Create a work item / child items | `wit_work_item_write` · `create` / `add_child` |
| Add a comment (a `spec_sync_log` entry) | `wit_work_item_comment_write` · `add` |
| Link work items / a work item to a PR | `wit_work_item_link_write` · `link` / `link_to_pull_request` |
| Query by WIQL | `wit_query` · `wiql` |
| My work items | `wit_work_item` · `my` |
| Work items in a backlog | `wit_backlog` · `list_work_items` |

Setup pins `@azure-devops/mcp@2.11.0` (the release this table was checked against) and loads only the
`core`, `work` and `work-items` tool groups: 15 tools instead of 44, about 7.6k tokens of tool definitions
in every session instead of 22k. A different `-d` list in your MCP config is kept. Older releases had one
tool per operation (`wit_my_work_items`, `wit_list_backlog_work_items`, …): the operation is the same —
use what your tool list shows. An `ado_sync_log` entry records the
operation and the tool as it was called.

## §11 Escalation

- **Spec disagreement**: Tech Lead decides. If unresolved, Architect.
- **Standards exception**: recorded as a **time-boxed waiver** in `§12.11` (owner + expiry + ADR) with Architect approval. Waivers auto-lapse at their expiry date — they are not permanent ADR carve-outs.
- **Rule authoring (non-negotiables)**: any rule added to §1–§11 or the Forbidden Patterns MUST name its enforcement mechanism — agent-context / lint / CI gate / HITL checklist. An unenforceable rule is a wish: reword it, gate it, or leave it out.
- **Security finding**: triage within one business day. Critical → block merge until resolved.
- **Tooling outage** that blocks G1/G2/G3: do not bypass; escalate to DevOps. Never `--no-verify` without an exception ticket.

---

## §12 Project Overrides

> **The single project-specific pivot.** Every team customization lives below.
> Replace the placeholders before using this file in a real repo.

### §12.1 Project identity
- **Project name**: `Digital Banking Microservices`
- **Domain**: `<replace — e.g. data platform, agentic system, microservices>`
- **Default branch**: `main`
- **ADO organization**: `<replace — e.g. https://dev.azure.com/<org>>`
- **ADO project**: `<replace>`
- **ADO work-item filter** (how the team scopes its items — set one or both):
  - **Area path**: `<replace or leave blank>` (e.g. `MyProject\Team Alpha`)
  - **Tags**: `<replace or leave blank>` (comma-separated — e.g. `TeamAlpha, PaymentsSquad`)
  - **Tag match mode**: `any` (OR, default) | `all` (AND) — only relevant with 2+ tags
  - If both blank, buddies query the whole project. See `framework/agents/core/working-rules.md` → "ADO scope" for filter semantics.
- **ADO work-item types in use**: `Epic`, `Feature`, `User Story`, `Task` (default — adjust if the project uses custom types)
- **Primary contacts**: Tech Lead `<handle>` · Architect `<handle>` · PM `<handle>`

#### ADO MCP server (canonical install)

The framework standardises on Microsoft's official Azure DevOps MCP server,
**`@azure-devops/mcp`** (repo: <https://github.com/microsoft/azure-devops-mcp>). It runs via
`npx`; no global install. The canonical MCP config block for any AI client is:

```json
{
  "servers": {
    "azure-devops": {
      "type": "stdio",
      "command": "npx",
      "args": ["-y", "@azure-devops/mcp@2.11.0", "<your-org-name>", "-d", "core", "work", "work-items"],
      "env": {
        "ado_mcp_project": "Digital Banking Microservices",
        "ado_mcp_team": "<team-name>"
      }
    }
  }
}
```

- Cursor: the setup script writes the project's `.cursor/mcp.json`. Manual: the same file, the user-level `~/.cursor/mcp.json`, or Settings → MCP Servers.
- Claude Code: the setup script writes the project's `.mcp.json` (key `mcpServers`). Manual user-level entry: `claude mcp add -s user …`.
- VS Code (Copilot MCP, where supported by your version): create `.vscode/mcp.json` with
  the same structure plus an `inputs` block for the org prompt — see the Microsoft repo
  README.

**PAT scopes required:** Work Items: Read & Write (essential). Code: Read and Build: Read
are optional defence-in-depth and don't trigger the "excessive scopes" flag in Rex's audit.

**Domain filtering (optional):** pass `-d core work work-items` etc. as extra args to load
only specific tool categories. Available: `core`, `work`, `work-items`, `search`,
`test-plans`, `repositories`, `wiki`, `pipelines`, `advanced-security`.

Project-specific overrides (which domains to load, which project / team defaults, secret
distribution mechanism) go in `~/.cursor/mcp.json` (Cursor) / `.mcp.json` (Claude Code) / `.vscode/mcp.json` (Copilot).

#### Figma Dev Mode MCP server (canonical install — for projects with UI scope)

Figma's official Dev Mode MCP server (2025+). Read-mostly access to Figma frames, components,
design tokens, and code-generation hints. **Remote deployment is the default**; the Desktop
deployment is an alternative for teams that need offline access or have specific enterprise
constraints.

**Remote (recommended — available on all paid Figma plans):**

```json
{
  "mcpServers": {
    "figma": {
      "url": "https://mcp.figma.com/mcp"
    }
  }
}
```

OAuth flow on first connect via the Figma account selector. No personal access tokens to
distribute or rotate. Works with all major MCP clients (Cursor, Claude Code, VS Code).

**Desktop (alternative — requires the Figma desktop app and a Dev or Full seat):**

```json
{
  "mcpServers": {
    "figma-desktop": {
      "url": "http://127.0.0.1:3845/mcp"
    }
  }
}
```

Enable in the Figma desktop app: open a Design file → toggle Dev Mode in the bottom toolbar →
"Enable desktop MCP server" in the inspect panel. The server runs at `127.0.0.1:3845` while the
Figma app is open.

**Claude Code CLI shortcut for Desktop:**

```bash
claude mcp add --transport http figma-desktop http://127.0.0.1:3845/mcp
```

**Verify:**
```
Prompt: "Read the components in Figma file <file-key> via the figma MCP."
Expected: a list of components. If not, check the OAuth connection (Remote) or that the Figma
desktop app is running with Dev Mode enabled (Desktop).
```

**Figma access requirements per project (fill in for this repo):**

- **Figma file keys** in scope: `<file-key-1>`, `<file-key-2>` (the URLs your UX specs reference)
- **Deployment chosen**: Remote (default) | Desktop (note the reason — e.g. air-gapped network)
- **Plan / seat**: Confirm your team has a paid Figma plan; Dev/Full seats required only if
  using Desktop deployment.

### §12.2 Tech stack
- **Current value: `stack: java`** — selects the stack knowledge skills (sdlc-stack-<id>); ids: python, java, dotnet, typescript-backend, typescript-frontend, agentic-ai
  - Setup detects it on a brownfield repo and asks the Dev Lead to confirm; change it here and re-run
    setup (update) to install the matching skills. Buddies load guidelines **only** for these
    stacks, one topic file at a time (`framework/CONTENT-MODEL.md`). Unset → every stack is installed.
    `agentic-ai` is installed whatever this says: its rules (FP-06/07) apply to any change that touches
    LangGraph / LangChain / agent code.
- **Backend language(s)**: `<e.g. Python 3.12, Java 17>`
- **Backend framework(s)**: `<e.g. FastAPI, Spring Boot>`
- **Frontend**: `<e.g. Angular 20 + Material>`
- **Datastores**: `<e.g. SQL Server, Redis, ADX, Neo4j>`
- **Cloud**: `<e.g. Azure — Storage, Search, Event Hub, AKS>`
- **AI / orchestration**: `<e.g. LangChain, LangGraph, OpenAI Azure>`

### §12.3 Folder structure (this repo)
```
<paste actual top-level layout — include at minimum:>
config/agents/           # Workflow templates, procedure text, LLM prompt fallbacks (YAML)
src/agents/              # LangGraph graphs, tools, content loaders (NO inline copy)
tests/fixtures/          # Mock/CI LLM fixtures, ranker stubs, test data
```

### §12.4 Coding overrides (extend, never weaken §5)
- Lint config: `<path>` · type-check: `<path>`
- Naming exceptions: `<list, with reason>`
- Logging library: `<name + config path>`
- Agent content pack: `<path, e.g. config/agents/>` · env override: `<e.g. AGENT_CONTENT_DIR>`
- LLM prompt management: `<LangFuse enabled? yes/no>` · env: `<e.g. LANGFUSE_PROMPTS_ENABLED>`

### §12.5 Testing + scanner overrides (extend §6 and §8)

**Required testing tools** (canonical, all open-source):
- Framework choices confirmed: `<Pytest | JUnit 5 (Java) | xUnit (.NET) | Jest | Vitest | Playwright | JMeter — check what applies>`
- Coverage threshold: `<≥80% default — raise here if needed>` — the root pipeline's
  `coverageThreshold` parameter carries it to G1 (keep the two equal); it can only be raised: lowering
  it needs a `§12.11` waiver.
- Test data fixtures: `<path>`
- Env URLs (dev/test/staging): `<list>`
- Performance SLOs: `<p95, p99, throughput targets — drive JMeter scenarios>`
- `asvs_level`: `L1` | `L2` | `L3` (default `L2`) — the OWASP ASVS 5.0 level the application is built
  and reviewed to (`§8`). `L3` for high-assurance systems (e.g. payments, health, safety); `L1` only
  for low-risk internal tools, and only with a §12.11 waiver.
- `g2_fail_level`: `block` | `fix` | `suggest` | `nit` (default `block`) — the **minimum G2 severity
  that fails the gate**. Owned by the **Architect** (not a free pipeline knob). The pipeline's
  `severityFailLevel` parameter mirrors this. Default `block` = only block-severity findings fail;
  tighten to `fix` to also block fix-severity findings. (Regardless of this level, G2's always-block
  rules still fail — see `§12.11`.)

**Optional tools** (off by default; turn on per project if your context warrants them):

| Optional tool | Default | Turn on when | When NOT to turn on |
|---|---|---|---|
| **Schemathesis** or **Dredd** for API contract testing | off | High API churn, regulated workloads, large external API surface | Internal-only APIs with light churn — AI-generated Pytest contract tests cover ~80% of value at lower cost |
| **Spectral** for deterministic OpenAPI lint | off | Regulated workloads, large API surface, or you want a deterministic OpenAPI gate in CI | Small API surface — the buddy-side review covers the `CODE-CHECK.md` "OpenAPI Lint" items |
| **SonarQube Community Edition** for codebase-wide quality metrics | off | You want trend graphs (coverage trend, duplication density) across the codebase over time; you have ops capacity to host SonarQube | Small team — G2 lint/types + the buddy-side review cover per-PR quality. No long-horizon trend graphs without Sonar though. |

For each optional tool the team enables, note it here:
- `<tool name>`: enabled because `<reason>`. ADR link: `<docs/adr/NNNN-...>`

### §12.6 Architecture decisions reference
- Active ADRs: `docs/adr/`
- Key constraints: `<e.g. multi-tenant, on-prem-only, FedRAMP scope>`
- `word_template`: `<path to the architect/designer-provided .docx template>` | `none` (default `none`)
  — used by Aldo when exporting architecture deliverables to Word. Works two ways (auto-selected): as a
  **styling** reference-doc (org fonts/heading styles/headers) and/or a **placeholder** skeleton with
  `{{TOKENS}}` Aldo fills. See the `sdlc-plan-architecture-deliverables` skill.
- `architecture_deliverables`: `<optional — which OOTB deliverables this project produces by default,
  e.g. Architecture Document · Blueprint · NFR matrix · threat model; from the sdlc-plan-architecture-deliverables skill>`

### §12.7 Domain glossary pointer
- See `product-context.md` for personas, key flows, glossary.

### §12.8 Cross-project component registry
- Shared libraries reused: `<list with versions>`
- Components owned by this project that others reuse: `<list>`

### §12.9 Deployment overrides
- Pipeline: `<azure-pipelines.yml path>`
- Environments + approvers: `<dev (auto) → test (QA approve) → prod (Release Mgr approve)>`
- Rollback strategy: `<blue-green | canary | redeploy-previous>`

#### Environment → gate map (when does G3 run?)

**G1 + G2 + G3-Static run on every commit/PR** (G3-Static is checkout-only security scanning). **G3-Deploy is off by default** and runs only where this table says so (it needs a registry + deployed env).
G3 is split into two tiers by what they need:

| Tier | Jobs | Needs |
|---|---|---|
| **`G3_Static`** | SAST (Opengrep) · OSS deps + licence + SBOM (osv-scanner) · spec traceability · release note · PR summary | **nothing** — no registry, no staging, no platform gate. Minutes. Secret scanning is in **G1**, not here. |
| **`G3_Deploy`** | container build · health + smoke · E2E · load/perf · DAST | container registry + deployed staging + `platform-prerequisites-<env>.md` = `go` |

Fill this in for your project — **one row per environment, never per branch**:

| Environment | Branch pattern / tag | Gates | Trigger |
|---|---|---|---|
| `<dev>` | `<develop>` | G1, G2, **G3_Static** | on PR/commit |
| `<demo>` | `<release/*>` | G1, G2, G3_Static, **G3_Deploy** | G3_Deploy manual (before a demo) |
| `<prod>` | `<main>` / tag `<v*>` | G1, G2, G3_Static, **G3_Deploy** | G3_Deploy on release tag |
| *(default)* | anything unmatched — `feature/*`, spikes | G1, G2, **G3_Static** | on PR/commit |

> **Default (C9 / decision 8):** G1 + G2 + **G3_Static** run on every PR and push — G3_Static is
> checkout-only security scanning, so it belongs shift-left where it can block a merge. Only **G3_Deploy**
> is scoped per environment (it needs a registry + deployed staging). Set `runG3: false` to opt a repo
> out of static security scanning entirely.

**Why per environment and not per branch.** Teams create short-lived branches constantly; a per-branch
decision does not scale, and nobody should be asked which gates to run each time a branch appears. You
declare a handful of **patterns** and everything unmatched falls through to the default — so a feature
branch created this afternoon needs *zero* configuration, and `release/*` is one pattern that covers
every release branch the project will ever create.

**How to wire it — two options:**
1. **Recommended:** run G3 from the separate `framework/pipelines/azure-pipelines.release.yml`. It has
   `trigger: none` + `pr: none`, so no branch push or PR can start it — you run it manually, on a tag, or
   on a schedule. Nothing to mis-scope.
2. **In the CI root:** set `runG3: true` (and `runG3Deploy` when the platform gate is `go`), then scope
   the stage with the **`g3StageCondition`** parameter in your own `azure-pipelines.yml`:

   ```yaml
   # release branches only
   g3StageCondition: "and(succeeded(), ne(variables['Build.Reason'], 'PullRequest'), startsWith(variables['Build.SourceBranch'], 'refs/heads/release/'))"
   ```

   The DEFAULT is `g3StageCondition: "succeeded()"` — G3_Static runs on PRs and pushes (C9/decision 8).
   Narrow it with the release-branch condition above only if you deliberately want the static tier
   post-merge instead of blocking PRs.

   > **Before v1.37.1 this option could not be used.** The condition was hardcoded inside
   > `azure-pipelines.g3-static.yml`, no parameter exposed it, and `pipelines/README.md` lists that
   > file as shared and not to be edited. Scoping is a parameter now, so all three hold at once.

**G3_Static blocks a merge by default.** It runs on PRs (`g3StageCondition: "succeeded()"`), so combined
with making the pipeline **required** in branch policy it genuinely gates — the state `adoption-report.py`
scores green. A post-merge-only condition scores **amber** (it cannot block the merge that already
happened). It costs a few checkout-only jobs per PR, which is a deliberate
choice rather than the default.

> ⚠ **`Build.SourceBranch` is a runtime variable.** Branch matching must be a runtime `condition:`
> (`startsWith(variables['Build.SourceBranch'], 'refs/heads/release/')`). A compile-time
> `${{ if startsWith(variables['Build.SourceBranch'], …) }}` is evaluated during template expansion when
> that variable is **empty**, so it silently no-ops — the pipeline still *looks* correctly configured.

**Rex owns this table** — keeps it current, confirms the right tier ran before a release or demo, and
flags when a **new environment** appears. Rex does *not* interrogate every new branch.

#### Gate configuration contract — one knob, one place

Every gate knob, its default, and **where you set it**. `setup-project.py` prints these values into
`docs/ops/gate-config.md` grouped the same way. Scanner *version pins* are framework-managed in
`framework/pipelines/scanner-pins.json` — not project knobs.

| Knob | Default | Where you set it |
|---|---|---|
| `runG3` (static security tier on/off) | `true` | root pipeline parameter |
| `g3StageCondition` (when G3_Static runs) | `succeeded()` (PRs+push) | root pipeline parameter |
| `runG3Deploy` (deploy tier on/off) | `false` | root pipeline parameter |
| `g3DeployStageCondition` (when G3_Deploy runs — never on a PR, whatever is set) | `''` (= `g3StageCondition`) | root pipeline parameter → G3-Deploy |
| `sbomSpdx` (also write an SPDX SBOM; needs an osv-scanner pin that writes SPDX) | `false` (CycloneDX only) | root pipeline parameter → G3-Static |
| `scanPaths` (what SAST / SCA / SBOM read; space-separated — §12.15) | `.` (whole repo) | root pipeline parameter → G3-Static |
| `scanExcludePaths` (paths another team owns: findings recorded `excluded`, never judged — §12.15) | `''` | root pipeline parameter → G3-Static |
| `secretScanner` (`gitleaks` \| `advanced-security`) | `gitleaks` | root pipeline parameter → G1 |
| `secretScanMode` (`enforce`\|`warn`\|`not-applicable`) | `enforce` | root pipeline parameter → G1 |
| `zapScanMode` (`baseline` \| `full`) | `baseline` | root pipeline parameter → G3-Deploy |
| `containerScanMode` (image scan: `enforce`\|`warn`\|`not-applicable`; adopt via `warn` → `seed-baseline.py --adopt-gate container` → `enforce`) | `not-applicable` | root pipeline parameter → G3-Deploy |
| `nodeVersion` (the project's Node version) | `24.x` (Active LTS; Node 20 reached end-of-life in April 2026) | root pipeline parameter → G1, G2, G3-Deploy |
| `enableBandit` (optional Python SAST) | `false` | root pipeline parameter → G3-Static |
| `opengrepConfig` (SAST ruleset, local path) | shipped FP ruleset | root pipeline parameter → G3-Static |
| `securityBaselineFile` (brownfield baseline — e.g. `docs/ops/security-baseline.json`, never under `framework/`) | `''` (strict) | root pipeline parameter |
| `maxAllowedSeverity` (severity floor) | `High` | root pipeline parameter |
| `smokeEnvFile` (deploy smoke env) | `''` | root pipeline parameter → G3-Deploy |
| `staticEgressPool` (fixed-egress pool, G-9) | `''` (hosted) | root pipeline parameter |
| `pytestIgnorePaths` (test paths kept out of G1 via `pytest --ignore`; each is CI-deferred — §12.10) | `[]` | root pipeline parameter → G1 |
| Spectral / Schemathesis / SonarQube (enable) | off | **pipeline variables** (`EnableSpectral`, …) |
| Trivy config / Dependency-Check / ADS Code Security | off | wire per `TOOLING-BOM.md §4` |
| coverage threshold, `g2_fail_level`, test markers | see §12.5 | `agent.md §12.5` |

### §12.10 Brownfield mode
- **Current value: `gate_onboarding_mode: false`** — `true` = G2 and G3-Static run even if G1 is red (onboarding); `false` = the strict order (steady state).
- **Current value: `assessment_status: draft`** — `draft` → `official` (Lex, after the team's review); teammates' setup waits for `official`.
- **Current value: `brownfield_mode: true`** — `true` while Brownfield Discovery (Phase 00) and the migration run; Lex sets `false` at steady state.
- `brownfield_mode`: `true` | `false` (default `false`)
- `assessment_status`: `none` | `draft` | `official` (default `none`) — the state of the
  up-front brownfield assessment. Set to `draft` by the setup script when the Dev Lead
  bootstraps a brownfield project; the Dev Lead orchestrates the assessment (via Lex) and the
  deliverables are produced as drafts. After the team reviews them, the Dev Lead has Lex set
  this to `official`. **This flag gates team onboarding: other roles set up only once it is
  `official`** — the setup script hard-blocks a team-member run while it is `draft`.
- `discovery_scan_depth`: `deep` | `structure` (default `deep`) — recorded by Lex at kick-off
  so buddies know how much to trust "no similar code found".
- `codebase_map`: `docs/codebase-map.md` | `none` — the durable map of how the system is built
  (produced during discovery; loaded into Cody/Aldo context).
- `gate_onboarding_mode`: `true` | `false` (default `false`) — onboarding a repo whose inherited
  test suite isn't CI-ready yet. When `true`, the root pipeline's `onboardingMode` parameter lets
  **G2 and the G3-Static security tier run even if G1 is red** (still ordered after G1) so G2/G3 can
  be validated before the inherited suite is fully green (the scans read the code, not the tests; the
  deploy tier is not loosened; a **red preflight still stops every gate**) — otherwise a failing G1 blocks every later gate from
  ever being exercised. Decided **once at setup** (Dev Lead/Rex); Rex mirrors it onto the pipeline
  parameter — and, in a pipeline that composes `azure-pipelines.g3.yml` itself rather than copying
  `root.yml`, also onto the G3 composer's `onboardingMode`, which applies the same rule. **Steady state is `false`** — Lex sets it back when triage is done, same lifecycle as
  `brownfield_mode`. This is a per-project onboarding decision, **not** a relaxation of the default
  strict gate order.
- `advisory_until`: `<YYYY-MM-DD>` — **required whenever `gate_onboarding_mode: true`.** The date by
  which the gates will be promoted from advisory to **required in branch policy**. `preflight.py` warns
  once the date passes and **fails the build** once it is more than 14 days overdue; `adoption-report.py`
  scores it RED. Move the date deliberately if you must — but do not leave it unset.

  > **Why this is enforced.** A gate that cannot block a merge changes no behaviour. Comparing two
  > adoptions of this framework in the same quarter, the team that made G1 **required** reached ~75%
  > adoption with cycle time down 62%; the team that left it advisory reached ~35% with throughput flat.
  > The gates were equally present in both. Advisory mode is a sensible *start* and a terrible
  > *destination*, and without a deadline nothing ever promotes it — so the deadline is part of the config.
- Set `brownfield_mode` to `true` when the framework is adopted on an existing project with code,
  ADO tickets, and artifacts already in place. Activates Phase 00 (Brownfield Discovery) — see
  the `sdlc-assess-brownfield` skill.
- When `true`, buddies adjust expectations: lite specs accepted, coverage thresholds apply
  only to new/changed lines, retroactive ADRs use `status: accepted (retroactive)`,
  pipeline gates added incrementally. **Cody also runs the codebase-trace + confirm-before-code
  step and requires a filled `known_technical_context` before implementing an active item.**
- Set back to `false` by Lex, on the Dev Lead's approval, when the migration plan reaches its "steady
  state" milestone.

**Baseline block (existing code that predates the gates).** The gates must not fail on day one against
everything written before the rules applied. Two records make that safe — both are project-owned files,
committed once and thereafter allowed to **shrink only**:

- `security_baseline_file`: `docs/ops/security-baseline.json` | `none` (default `none`) — **a project
  file: keep it under `docs/ops/`, never under `framework/`** (framework-owned — an update and preflight's
  edited-file check treat that tree as the pack's). The findings that
  already existed at adoption, one entry per finding as `id:path` (SAST, SCA, secrets; container and DAST
  findings by id — a bare id would cover its rule in every file; a baseline seeded before v1.39.3 is
  narrowed once with `seed-baseline.py --narrow --findings-dir <the seed run's findings>`). Seed it once from the first full G3 run (`seed-baseline.py --seed`); G3
  keeps scanning the whole app but only **new** findings block. Baseline findings become risk-ordered
  debt — a maintenance Task (`TS-####`) each, never a new `TS-*-MAINT` id (§9.1) — with an owner and
  a date; the count is reported each sprint. `seed-baseline.py
  --verify` enforces shrink-only — a new finding can be fixed or waived (§12.11) but **never appended**.
  Three things block regardless of the baseline: a live credential, a critical CVE in an internet-facing
  dependency, and any finding in a file the PR touches.
- `coverage_scope`: `changed` | `all` (default `changed`) — G1 gates coverage on changed lines via
  `diff-cover` (the `coverageScope` pipeline parameter). This is why the whole-repo `--cov=.` gate was
  removed: it contradicted "changed lines" and failed brownfield repos immediately.
- `excluded_tests_file`: `ci-deferred-tests.md` | `none` (default `none`) — inherited tests that can't
  run in CI yet (heavy AI/ML libs, real external calls, absent services, stale requirements). A
  **markdown table** — one row per test: `| Test ID | Owner | Expiry | Reason |`, where `Test ID` is the
  stable pytest node id (`tests/test_x.py::TestC::test_y`; JS/TS maps its runner's stable ids the same
  way) **or a path** — a file or directory (`tests/maf/`) covering every test under it. A test file that
  **fails at import** (a dependency missing in CI) yields no node id for a marker to deselect, and stops
  the whole G1 run at collection: list it in G1's `pytestIgnorePaths` (passed as `pytest --ignore`) and
  give it a path row. G1 counts all three kinds — deselected tests, ignored paths, files failing at
  import — and each must be covered by a row (a glob in `pytestIgnorePaths` needs a row with the same
  glob). The count is published next to coverage. **Enforced shrink-only** by `deferred-tests-check.py`
  in G1 (when this field is set): a currently-deferred test **not** in the registry, or a row past its
  `Expiry`, **fails G1** — compared against the **target branch's committed registry** so a PR can't grow
  it in the same change; resolved rows are reported for trimming. This is **"CI-deferred"**, a distinct
  state from §6 **"flake-quarantine"** (which blocks merge after 24h) — never conflate them. A bare
  `@skip` with no registry row is forbidden; deletion is allowed only when a test asserts nothing,
  duplicates another, or is broken beyond recognition, with the reason in the PR.

### §12.11 Waivers & exceptions to §1–§11

A waiver is a **deliberate, time-boxed** suspension of one enforcement mechanism — not a permanent
carve-out. Each row names the rule, who owns it, why, and when it lapses. **At `Expires` the rule
returns automatically, with no new decision.** An `active` waiver past its expiry is a compliance
finding. **Renewing the same waiver a third time is a signal the rule is mis-framed — open an
amendment (bump `VERSION` + CHANGELOG per §9.1), don't extend again.** Empty by default.

**This table is machine-enforced — including its shape.** A missing table, a renamed required column
(`Rule`/`Status`/`Expires`/`Owner`/`ADR`/`Approved by`/`Granted`), or a row whose cell count drifted would otherwise be read as *fewer
waivers* — silently un-excusing a finding, or letting an expired waiver stop blocking. Both
`waiver-check.py` and `preflight.py` validate the table first and **fail the build** on a malformed
one. Keep the header row intact and one cell per column when editing.

`waiver-check.py` runs once, early, in the Preflight stage: it
**fails the build** on any `active` row past `Expires` and on any row with `Renewals ≥ 3`, and warns
30 days out. It also exports the active, non-expired ids, which the G3 gates read (`--waivers`) to
downgrade matching findings — so a waived pass is visible and an expired waiver blocks again on its own.
The `Renewals` count must be **incremented on each renewal** (never overwrite `Expires` and lose the
history the third-renewal rule needs). Keep waivers separate from the baseline: the baseline is bulk
pre-existing debt with one governing record, not hundreds of rows. Authoring is the **Architect's** (Rex
owns `SEC-…` security rows); the G2 severity threshold and fail level live in `§12.5`, not here.

**A waiver applies only when it is complete:** every `active` row needs an `Owner`, its `ADR`, who
approved it (`Approved by` — the Architect, or Rex for a `SEC-…` row), the `Granted` date and the
`Expires` date. A row missing one is **not applied and fails the build**, and so does an over-renewed
one (before v1.41 an incomplete row still waived its finding, and an over-renewed one stayed active).
**A secret is excused only by a row whose `Scope` names its file** — a `*` row never covers a live
credential.

| Rule (ID / §) | Scope | Enforcement suspended | Owner | Justification | ADR | Approved by | Granted | Expires | Renewals | Status |
|---|---|---|---|---|---|---|---|---|---|---|
| _e.g._ `FP-05` | `tests/fixtures/sample.env` | G3 secret scan / push protection | `<handle>` | placeholder keys in a demo fixture | `docs/adr/00NN-...` | `<architect handle>` | 2026-07-01 | 2026-08-01 | 0 | active |
| _e.g._ `B324` | `*` | G3 SAST | `<handle>` | rule is wrong for this codebase everywhere | `docs/adr/00NN-...` | `<architect handle>` | 2026-07-01 | 2026-08-01 | 0 | active |

**`Scope` — the file the waiver applies to, or `*` for the whole repository.** This column exists
because a waiver is almost always about one *occurrence*, not a whole rule. Before v1.38.0 the
registry could only say "suspend this rule", and the gates matched the same way — so waiving one
false positive waived every finding of that rule. In one real repository a single
`generic-api-key` row covered 31 findings: 28 harmless placeholders and **3 live credentials**,
silenced together. The safe-looking action hid the risk.

- A path (`tests/fixtures/sample.env`) waives the rule **in that file only**. Add `:<line>` to narrow
  further. Paths are repo-relative and case-insensitive.
- `*` keeps the old rule-wide meaning. It stays available because sometimes a rule genuinely is
  wrong everywhere — the point is that it must now be **chosen**, not the only option.
- **Migration:** a row with no `Scope` cell reads as `*`, so nothing changes on upgrade. The
  validator accepts both shapes; `setup-project.py` reports the new column to projects whose
  `agent.md` predates it. Narrow your rows when you next touch them — an unscoped secret waiver is
  the case above.

- Lex surfaces waivers nearing/past expiry in status reads and tracks the **active-waiver count** as a
  health metric (see `lex-dev-lead-buddy.md`); Rex owns security-rule (`SEC-…`) waivers.
- PR-level waivers (`CODE-CHECK.md`) must reference an `active`, non-expired row here — or be a genuine
  one-PR exception that still cannot carry over.

**Always-block rules and precedence.** Three finding classes **block regardless of the baseline** (they
are never absorbed as pre-existing debt): (1) a **secret-scanner finding**; (2) a **critical**-severity
finding; (3) any finding in a **file this change touches**. These are enforced in `_gatelib.classify()`
(the G3 gate adapters). **Precedence is explicit: an always-block rule overrides the baseline, but an
`active`, non-expired waiver in this table still wins** — a waiver is a deliberate, owned, time-boxed
human decision; the baseline is bulk untriaged debt. So to accept an always-block finding you must add a
waiver row here (owner + expiry + ADR), not merely baseline it. (Scope note: CI enforces "secret",
"critical", and "touched file" — it does **not** validate credential liveness or auto-classify a
dependency as internet-facing; those stay human-judged.)

### §12.12 Model strategy
- `default_tier_policy`: `cost-optimized` | `quality-first` | `balanced` (default `balanced`)
  - `cost-optimized`: buddies default to their lowest viable tier; upgrade only when
    task complexity demands it. Overshoot warnings are prominent; undershoot warnings
    are relaxed (team accepts quality tradeoff for cost savings).
  - `quality-first`: buddies default to their highest recommended tier; downgrade
    suggestions are informational only.
  - `balanced`: buddies use their declared default tier; warn on both overshoot and
    undershoot equally.
- `enforce_tier_check`: `warn` | `confirm` | `off` (default `confirm`)
  - `warn`: buddy mentions the mismatch but proceeds without waiting for confirmation
  - `confirm`: buddy warns and asks the user to confirm before proceeding on the wrong tier
  - `off`: no tier checking (for teams that standardised on one model across all buddies)
- Per-buddy overrides (optional — leave empty if defaults are fine):

  | Buddy | Override | Reason |
  |---|---|---|
  | `<replace>` | `<replace>` | `<replace>` |

  Override values: `tier-1`, `tier-2`, `tier-3`, or `any` (no check for this buddy).
  See `framework/agents/core/model-and-retry.md` (core §8) for tier definitions and the model tier check protocol.

### §12.13 Token optimization
- Context loading is progressive by design (v1.40.0, `framework/CONTENT-MODEL.md`): each buddy carries
  the always-on core, its prompt and a capability index; procedures (task skills) and guidelines
  (knowledge skills, one topic file per section) load from `.claude/skills/` only when needed, and the
  stack knowledge installed is limited to `stack` in §12.2. Nothing to configure here. (The former
  `use_optimized_guidelines` / `.opt.md` mechanism is retired — it was never loaded by any tool.)
- `compress_mcp_descriptions`: `true` | `false` (default `false`)
  - When `true`, MCP tool descriptions are compressed at setup time using
    `compress_mcp.py` — verbose multi-paragraph descriptions are trimmed to first
    sentence + parameter list.
  - Reduces input tokens from tool schemas (e.g. the ADO MCP server has 90 tools).

### §12.14 Platform prerequisites
The high-level platform facts — declared at setup when the project is ready to deploy, otherwise
asked by Rex when it becomes ready. They are Rex's **intake defaults** for the pre-flight workflow
(the `sdlc-check-platform-prerequisites` skill); Rex then verifies them by read-only discovery and gates
deploy on the result. Unknown → Rex assumes the strictest safe path.

- `deploy_readiness`: `ready` | `not_ready` | `not_applicable` — **decides the scope of the platform
  pre-flight.** The CI / ADO checks (pipeline object, branch policy, service connections) always run.
  - `ready` — already deployed (CD or manual) or the cloud resources are already provided. Setup asks
    the fields below and turns G3-Deploy on; Rex's pre-flight covers **cloud + CI** (run in Rex's first session —
    on brownfield after the assessment, not part of it — verifying setup's answers).
  - `not_ready` — will deploy, not yet. Every greenfield starts here; brownfield when it says so. The
    fields below stay `<unset>` and G3-Deploy off; Rex runs **CI checks only** and, when the team says
    it is ready, asks these fields, flips this to `ready` and runs the cloud pre-flight.
  - `not_applicable` — this project does not deploy through the framework. No cloud checks anywhere and
    G3-Deploy off; Rex never raises them unless the team changes this value.
- `cloud_provider`: `azure` | `aws` | `gcp` — selects the cloud profile (`references/<cloud>.md`) in the `sdlc-check-platform-prerequisites` skill.
- `platform_model`: `greenfield` | `brownfield-shared` | `partial`
  - greenfield: this config is the source of truth; Rex generates foundation IaC + guides setup.
  - brownfield-shared / partial: Rex's Stage-0 discovery proves/overrides it (never run foundation
    provisioning against a shared platform RG/account).
- `procurement_channel`: `<cloud-specific — e.g. Azure: global-cio | cloud-optimizer | unknown>`
  - Drives who may create role assignments / IAM. `unknown` → strictest (no self-assign of RBAC).
- `platform_ownership`: `dedicated` | `shared` — dedicated project RG/account vs shared platform one.
- `ci_identity`: `<service-connection / OIDC role / SA name>` — must match what the CI platform has.
- `uses_llm`: `true` | `false` (default `false`) — when `true`, Rex also reads the available/deployed
  models in the target env (Azure OpenAI / AWS Bedrock / GCP Vertex) during discovery, so the
  agentic design can be checked against models that actually exist. Skipped entirely when `false`.
- `environments`: configure **dev** now as the baseline. Do NOT pre-define test/prod — Rex carries
  each higher env forward as a **reviewed delta from dev** when the team stands it up.
- **Reachability (G-9)** — the CI network path for gates that make outbound calls (cloud-neutral):
  - `ci_static_egress`: `<fixed-egress agent pool name>` | `none` (default `none`) — the pool with a
    stable, allowlistable egress (self-hosted / a Managed DevOps Pool behind a NAT gateway / a
    VPC-attached runner). Mirrors the pipeline's `staticEgressPool`. `none` = Microsoft-hosted, whose
    egress IP **cannot be allowlisted in practice** (published ranges exist but are large and rotate
    weekly) — only safe where the endpoints are reachable from hosted agents.
  - `ci_egress_ip`: `<NAT egress IP/CIDR>` | `none` — the address to reconcile against endpoint
    allowlists (secret store, staging ingress, scanner sources).
  - `deny_by_default_endpoints`: `<list of endpoints discovery must probe for reachability>` — the
    outbound targets in a locked tenant (e.g. staging ingress, secret store, package/registry mirrors).
  These are **intake defaults**; the environment-specific facts (per-endpoint verdicts) live in the
  gate document (`docs/ops/platform-prerequisites-{env}.md` §4b), not here.
- Per-environment gate docs live at `docs/ops/platform-prerequisites-{env}.md` (template:
  `framework/templates/platform-prerequisites.md`). Deploy is gated on `gate_status: go`.

**Current values (dev):** declared at setup.
- `deploy_readiness`: `not_ready` — Rex asks the platform questions when the team is ready to deploy
- `cloud_provider` / `platform_model` / `procurement_channel` / `platform_ownership` / `ci_identity` / `uses_llm`: `<unset>`
- `environments`: `dev` (baseline; test/prod added later as deltas by Rex)


### §12.15 Monorepo / multi-component repositories
The shipped gate templates assume a **single-component repo** — one `requirements.txt` / one
`package.json`, one Dockerfile, coverage and lint scoped to the whole PR diff. A repo with several
independently-built components (a monorepo, or an app split into `services/*`, `apps/*`, `packages/*`)
does **not** need forked templates for most of this; prefer the built-in knobs, and fork G1 only as a
last resort (the one place it is sanctioned — Rex flags it at onboarding).

Declare the layout here so Rex and the buddies reason about it, then wire the knobs:

```
components:          # one row per independently-built unit (illustrative)
  - name: api        path: services/api       language: python   dockerfile: services/api/Dockerfile
  - name: web        path: apps/web           language: node     dockerfile: apps/web/Dockerfile
```

Rex wires every knob below into the project's `azure-pipelines.yml` (its copy of the root pipeline)
— the team declares the layout above; it does not edit the YAML.

- **G1 — tests & coverage (no fork needed for the common case).** Every component's requirements file
  goes in G1's `requirementsFiles` parameter (F4) so all are installed before the suite — Rex adds
  `requirementsFiles: [ 'services/api/requirements.txt', 'tools/requirements.txt' ]` under the G1
  include in `azure-pipelines.yml`. If the JS/TS project is not at the repo root, Rex sets the root
  pipeline's `nodeWorkingDirectory` (e.g. `frontend`):
  stack detection, `npm ci`, the unit tests and the coverage report then run there. Coverage and the
  AC-coverage gate run on the **changed lines** of the PR regardless of which component they are in, so
  a change touching two components is gated in both. **Fork G1 into per-component jobs only** when
  components need *different* Python/Node versions, marker sets, or independent coverage floors — each
  job gets its own `requirementsFiles`, `pytestMarkers`, and `diff-cover` scope. This is the single
  sanctioned reason to copy a gate adapter into a project. **Java / .NET (v1.39.4):** G1 detects
  `pom.xml` / `build.gradle(.kts)` at `javaWorkingDirectory` and any `*.sln` / `*.csproj` under
  `dotnetWorkingDirectory` (both root parameters, default `.`), runs the build's tests with JaCoCo /
  coverlet coverage, and gates the same changed lines; `javaVersion` / `dotnetVersion` pick the JDK
  and SDK. The pack's own `framework/` never counts as a stack. Any detected flag can be forced with
  a `HasPython` / `HasNode` / `HasJava` / `HasDotnet` pipeline variable.
- **G2 — lint & types.** Python: `lintScope` defaults to the changed `.py` files across the whole
  repo (the pack's own `framework/` excluded), which is already correct for a monorepo. JS/TS: the same
  `nodeWorkingDirectory` makes `npm ci`, ESLint and `tsc` run in that folder against its own config,
  with only that folder's changed files linted. One parameter covers **one** JS/TS project: with two
  independent ones (each with its own `package.json`), Rex points it at the primary one and adds a
  project-side lint job for the other to `azure-pipelines.yml`. Java and .NET lint run in the same
  `javaWorkingDirectory` / `dotnetWorkingDirectory` (Checkstyle's FP rules on changed `.java` files,
  Spotless when the build declares it; `dotnet format --verify-no-changes` on changed `.cs` files).
- **G3-Deploy — one stage, every image.** The **primary** image — the app the smoke test, E2E and ZAP
  exercise — is `dockerfilePath` / `buildContext` / `containerPort` (root parameters) plus the
  per-environment `containerRegistry` / `imageName` / `dockerRegistryServiceConnection` **variables**.
  Every other image in the `components:` table goes in the root parameter **`g3AdditionalImages`**
  (`name`, `dockerfile`, optional `buildContext`, `containerPort`, `healthEndpoint`, `buildArguments` —
  e.g. a frontend's `--build-arg VITE_API_BASE_URL=…`): each is built,
  scanned and pushed in the **same** `G3_Deploy` stage, and health-checked when it has a port; E2E and ZAP
  run once. Rex plans this from the table and the repo's Dockerfiles **before** switching the tier on
  (the `sdlc-check-platform-prerequisites` skill → `references/g3-deploy.md`,
  "Before switching G3-Deploy on"). The stage name is fixed, so the
  template cannot be included twice; Rex never edits `framework/pipelines/*` and never adds push-only
  stages beside it (they ship images no gate has scanned). The UI's folder for E2E is
  `nodeWorkingDirectory`.
- **G3-Static — repo-wide by default, scopable.** Opengrep / osv-scanner / spec-traceability scan the
  whole checkout, so one G3-Static stage covers every component. When the repository is **shared with
  other teams**, their findings would block this team's PRs (a critical always blocks), so Rex sets two
  root parameters: `scanPaths` (the directories this pipeline owns — SAST, SCA and the SBOM read only
  these) and/or `scanExcludePaths` (directories another team owns and scans in its own pipeline — their
  SAST/SCA findings are recorded as `excluded` and never judged). Use them for **ownership boundaries
  only**: an exclusion has no owner and no expiry, so debt this team owns goes in the baseline (§12.10)
  and a false positive gets a §12.11 waiver. Record each excluded path and its owning team in the
  `components:` table. Spec-traceability is not path-scoped.

See also: `§12.5` (testing/scanner overrides the per-component G1 jobs extend) and the
`requirementsFiles` / `buildContext` / `dockerfilePath` parameters in the pipeline templates.
### §12.16 External skills
Skills from other frameworks or the internet that this project **approved**. A buddy uses no other
external skill. Setup vendors each row into `.claude/skills/<name>/` (committed), refuses a fetched
copy on a checksum mismatch, an expired review or a reserved `sdlc-` name, and lists what a reviewer
must look at (scripts, pre-approved tools, download-and-run commands, instructions to override or hide
things, hidden Unicode). Every tool loads whatever is in `.claude/skills/`, so only
an approved copy stays there: setup **moves out** to `.framework-backup/external-skills/<name>/`
(nothing is deleted) a skill whose row was removed, whose row has a problem (expired review, branch
pin, reserved `sdlc-` name), whose copy was edited after its review (the approved copy is fetched
again), or that has no recorded checksum and isn't approved in this run — and a `replace:` it carried
stops applying, so the pack skill returns. `setup --doctor` **fails** an external skill still installed
without a valid row, without a checksum or with an edited copy, and reports expired reviews and
personal skills that shadow the project's. Precedence: §2 (Precedence & inheritance) — a skill adds a
procedure and never overrides a rule. Details: `framework/CONTENT-MODEL.md`.

| name | source | version | checksum | use_for | mode | reviewed_by | reviewed_on | review_until |
|---|---|---|---|---|---|---|---|---|
| <replace — e.g. pdf-tools> | <git URL[//path-in-repo] or local folder> | <tag or commit> | <sha256:… — setup prints it> | <all or buddy ids> | complement | <@handle> | <YYYY-MM-DD> | <YYYY-MM-DD> |

- `name` — the skill folder / front-matter name (a-z, 0-9, single hyphens; never `sdlc-…`).
- `version` — a tag or a commit; a branch is refused. `checksum` — leave empty the first time: setup
  shows the checksum and the risk scan and records it when the Dev Lead approves.
- `mode` — `complement` (adds a procedure) or `replace:<sdlc-skill>` (used instead of that pack skill,
  only with `use_for: all`). A core skill or a knowledge skill (`sdlc-stack-*`, `sdlc-devops-guide`,
  `sdlc-architecture-patterns` — change the guideline or pattern it is built from) cannot be replaced:
  setup refuses it.
- `review_until` — when the review expires; after it, setup moves the skill out (above) until it is
  re-reviewed and the date extended.
- A project skill of your own (no `sdlc-` prefix) is registered the same way, with its folder as
  `source` — it can live in place, in `.claude/skills/<name>/` (source = that folder). Edit it there;
  on the next run setup shows the change, asks the Dev Lead to re-approve it and records the new
  checksum (it is not moved out). Commit the edit with the updated row.

### §12.17 Framework feedback

How this project's KPIs reach the framework team (v1.42.0). Monthly, the Dev Lead forwards the
**framework feedback pack** — the adoption scorecard, the productivity change, the field session
metrics and the framework names your lessons' `Framework impact:` lines cite. Counts, rates and
framework names only: no names, emails, prompts, code, paths, work items, tags or the repo / org /
project / team. The builder refuses to write a pack in which any string looks private.

- **Current value: `feedback_address: <framework feedback address>`** — set by the framework team
  (a Teams channel, a shared folder or an email address); until then, ask them.
- **Current value: `feedback_cadence: monthly`**
- **How:**
  1. Optional, anyone: `python framework/scripts/feedback_pack.py sessions` — counts of your own
     Claude Code sessions of the month (which framework skills loaded, and at their moment), written
     to `.sdlc/feedback/` (git-ignored). Give the file to the Dev Lead.
  2. The Dev Lead: download the `framework-feedback` artifact of the latest metrics pipeline run, or
     build it locally: `python framework/scripts/feedback_pack.py build --adoption
     docs/metrics/adoption-<date>.json --current docs/metrics/productivity-<date>.json --baseline
     docs/metrics/baseline.json --sessions <the team's files>`. Read it, then send it to
     `feedback_address`.
- `framework/feedback-id` is a random id (setup creates it; commit it): it lets the framework team
  follow one project's trend without knowing which project it is.
