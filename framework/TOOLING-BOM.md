# Code quality and security tooling — bill of materials

Canonical lint, type-check and scanner set for the G1/G2/G3 gates: what each tool is for, why it was selected, how it is
licensed, and what you need to know to run it. [§1b](#1b-tooling-across-the-sdlc-lifecycle) widens the lens to the **whole
toolchain a project touches** across the SDLC — not just the gates — with the provenance (framework-pinned, project-provided,
external service, AI client) of each.

`last_verified: 2026-09-29` — see [§8 Maintenance](#8-maintenance). Gate assignments reflect the shipped v1.39.0 pipelines (SAST/SCA run in G3-Static, secrets in G1).

---

## 1. Recap — the full set

| Tool | Covers | Level — runs when | Gate | Engine licence | Content licence | Telemetry |
|---|---|---|:-:|---|---|---|
| **gitleaks** | Secret detection | **D** — always | G1 | MIT | MIT | none |
| **Ruff** | Lint + style, Python | **D** — always (Python present) | G2 | MIT | built-in | none |
| **ESLint** | Lint + style, JS/TS | **D** — always (Node present) | G2 | MIT | project config | none |
| **mypy / tsc** | Type checking | **D** — always (per stack) | G2 | MIT / Apache-2.0 | n/a | none |
| **Checkstyle** | FP lint, Java (`checkstyle-fp.xml`: FP-01/02/09 only) | **D** — always (Java present) | G2 | LGPL-2.1 | own FP config | none |
| **Spotless** | Formatting, Java | **D** — when the build declares it (project's own config) | G2 | Apache-2.0 | project config | none |
| **dotnet format** | Format / style / analyzers, .NET (`--verify-no-changes`) | **D** — always (.NET present) | G2 | MIT | project `.editorconfig` | none — the SDK's default telemetry is opted out in the jobs (`DOTNET_CLI_TELEMETRY_OPTOUT`) |
| **JaCoCo** | Coverage, Java (feeds the changed-lines gate) | **D** — always (Java present) | G1 | EPL-2.0 | n/a | none |
| **coverlet** | Coverage, .NET (feeds the changed-lines gate) | **D** — always (.NET present; the test project's package) | G1 | MIT | n/a | none |
| **Opengrep** | SAST, multi-language | **D** — always | G3 Static | LGPL-2.1 | Own FP rules + MIT | none |
| **osv-scanner** | SCA · OSS licences · source SBOM | **D** — always | G3 Static | Apache-2.0 | OSV database | none |
| **grype** | Container image vulnerabilities | **O** — the project ships a container | G3 Deploy | Apache-2.0 | Anchore feed | none |
| **Trivy `config`** | IaC misconfiguration | **O** — IaC in the repo | G3 Static | Apache-2.0 | Apache-2.0 | none |
| **Trivy `image`** | Container vulns · image SBOM · signing | **O** — alt. to grype | G3 Deploy | Apache-2.0 | Apache-2.0 | none |
| **OWASP ZAP** | DAST (passive baseline / active full) | **O** — a deployed environment exists | G3 Deploy | Apache-2.0 | Apache-2.0 | none |
| **Bandit** | SAST, Python depth | **O** — Python-heavy repo | G3 Static | Apache-2.0 | built-in | none |
| **OWASP Dependency-Check** | SCA for JVM / .NET | **O** — JVM or .NET stack | G3 Static | Apache-2.0 | NVD (US public domain) | none |
| **ADS Code Security** | CodeQL SAST + dependency scanning | **O** — if licensed | G3 Static | commercial | commercial | vendor |
| **ADS Secret Protection** | Secret scanning + push protection | **O** — if licensed | G1 | commercial | commercial | vendor |
| **Schemathesis** | API contract property testing | **O** — large/regulated API surface | G1 | MIT | n/a | none |
| **Spectral** | Deterministic OpenAPI lint | **O** — when AI lint isn't deterministic enough | G2 | Apache-2.0 | project ruleset | none |
| **SonarQube Community Build** | Long-horizon quality trend | **O** — quality trend wanted | — | LGPL-3.0 | **SSALv1** | server |

**Six tools are the mandatory baseline**, on from the first build — three quality (Ruff, ESLint,
type checker, applied to whichever stacks are present, in G2) and three security (gitleaks in G1,
Opengrep and osv-scanner in G3-Static). Java and .NET repos get the same quality layer from their own
stack — Checkstyle's FP rules (+ Spotless where the build declares it) and `dotnet format` in G2,
JaCoCo and coverlet coverage in G1 (v1.39.4). The remaining tools are per-project decisions recorded in
`agent.md §12.5` and enabled at setup (`setup-project.py` prompts for them).

> **Image scanning: grype is the shipped default.** The pipeline scans the built container with
> **grype** (build → scan → push, `containerScanMode`); **Trivy `image`** is a documented, equivalent
> Apache-2.0 alternative (it additionally emits an image SBOM and does cosign/Rekor signing). Pick one
> per project — do not run both. **Trivy `config`** (IaC misconfiguration) is complementary, not an
> alternative, and belongs in the static tier.

**Why the gate column matters — see [§1a Gate structure](#1a-gate-structure).** A tool's gate is not
cosmetic: it decides *when* the check runs and therefore *whether it can block a merge*.

**Why two licence columns.** A scanner has an *engine* licence and a *content* licence — its rules,
signature database or vulnerability feed. They are owned separately and change separately, and the
content licence is where restrictions appear. Two vendors in this table changed their content
licence in late 2024 while their engine licence stayed open source. A single licence column would
not show that.

---

## 1a. Gate structure

The pack runs four gate tiers. Which tier a tool lives in decides *when* it runs and therefore
*whether it can block a merge* — a post-merge check can only report, never prevent. The templates are
`framework/pipelines/azure-pipelines.{g1,g2,g3-static,g3-deploy}.yml`, composed by `root.yml`.

| Gate | Runs | Needs | Tools | Can it block a PR? |
|---|---|---|---|---|
| **G1** | every PR + push | a checkout | unit/integration/contract tests · coverage · **gitleaks secret scan** (+ ADS Secret Protection, Schemathesis) | **yes** |
| **G2** | every PR | a checkout | **Ruff · ESLint · mypy/tsc** (the lint/type FP enforcers) · spec-alignment · knowledge skills match the guidelines and patterns (`knowledge_skills.py --check`) · FP-06/07 advisory · Spectral | **yes** |
| **G3-Static** | every PR + push *(default)* | a checkout | **Opengrep SAST · osv-scanner SCA + licences + source SBOM** · spec traceability · SBOM (+ Bandit, Dependency-Check, Trivy `config`, ADS Code Security) | **yes** |
| **G3-Deploy** | per environment, on merge/tag | a registry + a deployed env | container build → **grype** image scan → push · smoke/E2E/perf · **ZAP** DAST | post-deploy (not a PR gate) |

Three design rules follow from this table and are load-bearing:

1. **Secret detection is in G1**, not G3 — so a committed credential is caught on the pull request,
   before any review transmits the diff and before merge. (It used to sit in G3, guarded off PR builds.)
2. **The static security tier (G3-Static) runs on every PR by default** (`runG3: true`,
   `g3StageCondition: succeeded()`). It is checkout-only, so it costs minutes, not infrastructure, and
   it is the only posture in which SAST/SCA can *block* a merge rather than merely report post-merge.
3. **G3-Deploy stays per-environment** (`runG3Deploy: false` until the platform-prerequisites gate is
   `go`). It needs a registry and a deployed environment, which most PRs do not have.

**No LLM call runs in any gate.** The semantic code review is buddy-side (Cody/Rex, the
`sdlc-review-code` skill); CI is entirely deterministic. See `agent.md §7`–`§8`.

---

## 1b. Tooling across the SDLC lifecycle

Sections 3–4 below detail the **quality and security gate** tools — the pack's own, version-pinned
set. But those gates are one phase of the lifecycle. This section maps the **whole toolchain a
project touches**, phase by phase, so the BoM answers "what are we using, and who owns it?" and not
only "what runs in CI?". Each tool falls into one of four **provenance** classes, which is what
decides licence exposure and egress:

- **Framework-pinned** — shipped and version-pinned by the pack (`framework/pipelines/scanner-pins.json`).
  These are the gate scanners; detailed in §3–§4.
- **Project-provided** — the pack *invokes* the project's own toolchain; the version comes from the
  project's dependencies, not the pack (test runners, language frameworks). The pack pins none of these.
- **External service** — a hosted endpoint a buddy or pipeline connects to; an account and network
  egress apply (see `agent.md §8`/G-9 reachability).
- **AI client** — the developer's assistant (Cursor / Claude Code / GitHub Copilot); one per person.

| SDLC step | Tools & libraries | Provenance | Licence / egress note |
|---|---|---|---|
| **Requirements (Phase 1)** | Azure DevOps MCP (`@azure-devops/mcp`), spec templates (`framework/specs/`) | External service · Framework | MIT client; connects to your ADO org via `az login` (no secret stored). Templates ship with the pack. |
| **UX / Design (Phase 1–2)** | Figma MCP (`mcp.figma.com`), Mermaid | External service · Framework | Figma needs a paid plan + browser sign-in; used only if the project has UI work. Mermaid diagrams render in the docs/site. |
| **Architecture (Phase 2)** | Mermaid (C4 / sequence / ER), Office export (`architecture-deliverables` skill) | Framework | Diagrams are text-in-repo. Word/Office export uses the skill's documented path; no external call. |
| **Coding (Phase 3)** | AI client (Cursor / Claude Code / Copilot); language stack per `agent.md §12.2` — FastAPI/Flask (Python), Spring Boot (Java), ASP.NET Core (.NET), Angular/React (TS frontend), Node/NestJS (TS backend); LangGraph + LangFuse for agentic AI | AI client · Project-provided · External service (LangFuse, optional) | The pack ships *guidelines*, not the language libraries — those are the project's own pinned deps. LangFuse (LLM prompt/trace store) is opt-in and external; see `guidelines/agentic-ai.md`. |
| **Quality & security gates (G1–G3, cross-phase)** | gitleaks · Ruff · ESLint · mypy/tsc · Opengrep · osv-scanner (+ the optional set) | **Framework-pinned** | The pack's own set — fully detailed in §1a, §3, §4. Version-pinned and egress-free by default. |
| **Testing (Phase 4)** | pytest (Python), Jest / Vitest (JS/TS), `coverage` + `diff-cover` (changed-line gate), Playwright (E2E), JMeter (load/perf), Schemathesis (API contract, optional) | Project-provided · Framework invokes | The pack runs the project's test runner and reads its coverage report; it pins none of them. `diff-cover` runs isolated (pipx). Playwright/JMeter run in **G3-Deploy** (need a deployed env); Schemathesis is a Level-O G1 job. |
| **Deployment (Phase 5)** | Docker build, **grype** (image scan, pinned), Azure DevOps Pipelines, IaC — Bicep / Terraform (`guidelines/devops.md`); optional Trivy (`image`/`config`), OWASP ZAP (DAST) | Framework-pinned (grype) · Project-provided (IaC) · External (registry) | Image is scanned **before** push (build → scan → push). The container registry + service connection are per-environment pipeline **variables**, not pack-shipped. IaC tooling is the project's choice. |
| **Metrics & Scrum (cross-phase)** | `baseline-metrics.py`, `adoption-report.py` (ADO Analytics / WIQL via `az` CLI); optional scheduled `azure-pipelines.metrics.yml` | Framework · External service (ADO) | Ship with the pack; read-only ADO queries via `az login`. No secret stored; no data leaves your ADO org. |
| **Buddy runtime (cross-phase)** | AI client + its MCP servers (ADO, Figma); shipped doctrine / skills / guidelines | AI client · External service · Framework | The semantic review and buddy reasoning run in the developer's client — **no LLM call in CI**. MCP egress is to your ADO/Figma only. |

**Reading the table for a client vs internal engagement.** Framework-pinned and project-provided
tools are all OSS/permissive or the project's own (see §9 for the licence detail that matters on
delivery). The lines that need a deliberate decision are the **external services** — ADO (always),
Figma (only with UI work), LangFuse (only for agentic AI) — because each is an account + an egress
path a locked-down or client tenant may restrict. §9.2 covers where a licence actually bites;
G-9 (`rex-devops-buddy.md`) covers reachability in a deny-by-default tenant.

---

## 2. The two levels

| Level | Meaning | Decided by | To not run it |
|---|---|---|---|
| **D — Default** | Runs on every project, from the first build. | Not a decision — it is the baseline. | §12.11 waiver: owner, expiry, ADR |
| **O — Optional** | A per-project decision, made at setup. | Architect / Rex | Simply don't enable it |

### D — Default

Six tools: **gitleaks · Ruff · ESLint · mypy/tsc · Opengrep · osv-scanner**.

The line is drawn where the G3 tier split already draws it — **needs nothing but a checkout**. No
container registry, no deployed environment, no external service. All six run in seconds on a bare
hosted agent. The lint and type-check tools are stack-selected: Ruff and mypy where Python is
present, ESLint and `tsc` where Node is, Checkstyle (FP rules) and Spotless where Java is, `dotnet
format` where .NET is — using the `HasPython` / `HasNode` / `HasJava` / `HasDotnet` flags G1's
`detect_stack` job sets (the pack's own `framework/` is excluded from detection).

That matters for adoption: a team gets the whole mandatory baseline on their first run, before any
platform work exists. It also matters for correctness — each D tool implements an enforcement
mechanism the pack already **claims**: `§8` names secret detection, SAST and the OSS dependency +
licence check as mandatory, and the Forbidden-Patterns table names `lint` as the enforcer for
FP-01, FP-02, FP-03, FP-04 and FP-09 (citing `ruff B006` by name for FP-03). Until Ruff and ESLint
are wired, that lint layer is declared but absent.

Because they are the baseline, switching one off is a §12.11 waiver with an owner, an expiry and an
ADR — the same treatment as suspending any other non-negotiable.

### O — Optional

Ten tools, in four groups. Each is a decision made once at project setup and recorded in
`agent.md §12.5`, with the `When to enable` column in §4 as the guide:

- **Platform-dependent** — Trivy `image`, ZAP. Only meaningful once the project builds a container
  or has a deployed environment. Enable them as that infrastructure lands; they are the natural
  companions to turning on the G3 deploy tier.
- **Repo-dependent** — Trivy `config`. Enable where the repository contains IaC.
- **Stack-specific depth** — Bandit, Dependency-Check. Useful where the stack warrants it, wrong as
  a global default.
- **Licensed or situational** — ADS Code Security, ADS Secret Protection, Schemathesis, Spectral,
  SonarQube Community Build. Enable where the licence is already paid for, or where the project's
  API surface, regulatory position or size justifies the extra gate.

No waiver is needed to leave an optional tool off. That is the difference from Default: declining an
option is normal; suspending the baseline is an exception that must be owned and must expire.

> **Review these at each platform milestone.** Optional means *not enabled*, not *not needed* — a
> project that gains a staging environment and never revisits this list has a DAST gap nobody
> recorded. Rex re-checks the optional set whenever the platform-prerequisites gate changes state.

---

## 3. Level D — default, in detail

### 3.1 gitleaks — secret detection

| | |
|---|---|
| **Level / gate** | D · **G1** |
| **Engine licence** | MIT |
| **Content licence** | MIT (bundled rules) |
| **Egress / telemetry** | None. Fully local. |

**Purpose.** Detects credentials, tokens, keys and connection strings in the diff. `agent.md §8`
makes the secret-detection *capability* mandatory; this is the free implementation of it.

**Why selected.** Purpose-built, with a mature rule set and entropy analysis that is materially
better than the general-purpose secret scanning bundled into Trivy or Opengrep. Secrets is the one
check where a miss is unrecoverable — the credential is already in history and must be rotated — so
it warrants a dedicated tool rather than a bundled pass.

**Usage notes.**
- Runs in **G1**, not G3. It must complete before any later stage transmits the diff outside the
  tenant (G2's AI review). A secret scan that runs after the diff has left is not a control.
- Use the **CLI or container image**. The official **`gitleaks-action` is commercially licensed from
  v2.0.0** for organisation-owned repositories — do not adopt it. The CLI remains MIT and free for
  commercial use.
- Pin the container image **by digest**, and use the current `gitleaks/gitleaks` namespace
  (`zricethezav/` is the legacy one).
- **Two modes.** Per PR, scan the **diff**. Once at onboarding, scan the **full git history** — a
  credential committed two years ago is still live, and a working-tree scan will never see it.
- Do **not** publish the raw `gitleaks.json` as a build artefact — it contains the matched secret
  values. Publish only the normalised findings file (rule id + location, no value).
- A detected secret always blocks, regardless of the brownfield baseline (`_gatelib` always-block).

---

### 3.2 Ruff — lint and style, Python

| | |
|---|---|
| **Level / gate** | D · **G2** (where `HasPython`) |
| **Engine licence** | MIT |
| **Content licence** | built-in rules |
| **Egress / telemetry** | None. Single Rust binary, fully local. |

**Purpose.** Implements the `lint` enforcement the Forbidden-Patterns table already names but which
no pipeline provides.

**Why selected.** 900+ rules re-implementing Flake8, bugbear, bandit-lite, isort and Black in one
binary, orders of magnitude faster than the tools it replaces. MIT, no telemetry, no plugin
management. Critically, these are **quality and style** checks — writing them as SAST rules would be
the wrong tool; Ruff is purpose-built for exactly this class.

**Forbidden Patterns owned.**

| FP | Rule |
|---|---|
| **FP-01** empty `try/except` | `S110` (try-except-pass), `E722` (bare except) |
| **FP-02** `print` in production paths | `T201` |
| **FP-03** mutable default argument | `B006` — *named explicitly in the pack* |
| **FP-08** sync I/O on async hot paths | `ASYNC210` (blocking HTTP), `ASYNC220/221/222` (blocking subprocess), `ASYNC230` (blocking `open`), `ASYNC251` (`time.sleep`) — all stable and enabled by default |
| **FP-09** suppression without a reason | blanket-`noqa` / blanket type-ignore rules |

**FP-09's reason clause is not a Ruff rule.** `PGH004` catches a *blanket* `# noqa`; a coded one with no
explanation (`# noqa: S110`) passes it. `fp-check.py` reports those — and `# type: ignore[X]`,
`eslint-disable…` without `-- <why>`, `@ts-ignore` — as **advisory** FP-09 findings in G2 (F45); promote
to blocking with `--fail` (§12.10 ladder) once the existing suppressions have their reasons.

FP-08 was historically assigned to the (now removed) G2 AI review; it is fully deterministic, so it is
enforced by **Ruff's `ASYNC2xx` rules** in G2 — six stable rules cover it exactly.

**Usage notes.** Pin the version; Ruff's rule set moves quickly. Run `ruff check` as the gate and
`ruff format --check` only if the project has adopted the formatter.

---

### 3.3 ESLint — lint and style, JavaScript / TypeScript

| | |
|---|---|
| **Level / gate** | D · **G2** (where `HasNode`) |
| **Engine licence** | MIT |
| **Content licence** | Project configuration + plugin licences (verify per plugin) |
| **Egress / telemetry** | None. |

**Purpose.** The JS/TS half of the lint layer.

**Why selected.** The ecosystem standard, and the only practical route to the TypeScript-specific
Forbidden Patterns. `@typescript-eslint` provides the type-aware rules the pack's FP table assumes.

**Forbidden Patterns owned.**

| FP | Rule |
|---|---|
| **FP-02** `console.log` in production paths | `no-console` |
| **FP-04** `any` without a `// reason:` | `@typescript-eslint/no-explicit-any` |
| **FP-09** suppression without a reason | `eslint-comments/require-description` — **only if the project's config enables it** (G2 runs the project's ESLint config); `fp-check.py` reports a missing `-- <why>` either way (advisory, F45) |

**Usage notes.** Pin ESLint and every plugin. Plugin licences vary — record any plugin added beyond
the defaults in this BoM, since a plugin is *content* in the sense used here.

---

### 3.4 mypy / tsc — type checking

| | |
|---|---|
| **Level / gate** | D · **G2** (per stack) |
| **Engine licence** | MIT (mypy) · Apache-2.0 (TypeScript) |
| **Content licence** | n/a |
| **Egress / telemetry** | None. |

**Purpose.** Type enforcement. Distinct from lint: ESLint's `no-explicit-any` flags the
*declaration*, while the type checker is what actually proves the code is type-correct.

**Why selected.** FP-09 forbids "disabling lint **or type errors** without a `// reason:` comment" —
that clause has no enforcement without a type checker in the pipeline. `tsc --noEmit` and
`mypy` are the reference implementations for their languages and carry no licence question.

**Usage notes.** On a brownfield repo, adopt incrementally — mypy's `--follow-imports=skip` or a
per-module `strict` ladder — rather than gating the whole tree on day one. Same principle as the
changed-lines coverage gate: never fail a brownfield repo on pre-existing state.

---

### 3.5 Opengrep — SAST, multi-language

| | |
|---|---|
| **Level / gate** | D · **G3 Static** |
| **Engine licence** | **LGPL-2.1** |
| **Content licence** | Composite — see below |
| **Egress / telemetry** | None. Telemetry was removed in the fork; rules are local. |

**Purpose.** Static analysis of application source across the project's languages — injection,
unsafe deserialisation, weak crypto, hard-coded secrets in code, and the org's own Forbidden
Patterns.

**Why selected.**
- **LGPL-2.1 with no commercial tier** and **no telemetry**. Nothing about the codebase or the CI
  environment leaves the tenant.
- **Inter-procedural taint analysis** in the free tier. Cross-function taint tracking is what
  separates real SAST from pattern matching; the upstream project reserves it for its paid edition.
- Self-contained binary with no Python dependency, and **cosign-signed releases**.
- Backed by a consortium of AppSec vendors (Aikido, Amplify, Endor Labs, Kodem, Orca Security)
  rather than a single maintainer.

**Licence detail.** LGPL-2.1 restricts *distribution*, not use — §0: *"Activities other than copying,
distribution and modification are not covered by this License… the act of running a program using the
Library is not restricted."* Running the CLI in CI creates no obligation. If the binary is ever
vendored into a client deliverable, include the LICENSE file, preserve copyright notices, and point
to the public source repository. Nothing is linked into any product, so the LGPL linking clauses do
not engage.

**Rules — three sources.**

| Source | Licence | Role |
|---|---|---|
| **Own FP ruleset** | Accenture IP | **Primary.** `CODE-CHECK.md` FP-01…FP-11 authored as Opengrep rules |
| `AikidoSec/opengrep-rules` | **MIT** | General security coverage |
| `opengrep/opengrep-rules` | Commons Clause + LGPL-2.1 | **Archived 28 Nov 2025**, labelled "for research, testing & benchmarking". Usable only as a one-time curated import, subject to legal review — never as a live dependency |

**Scope the own-rules set correctly.** Only the **security** Forbidden Patterns belong here:
**FP-05** (hard-coded URLs, ports, environment names — gitleaks owns the secrets half) and
**FP-10** (inline SQL string concatenation). FP-01, FP-02, FP-03, FP-04, FP-08 and FP-09 are
quality and style checks owned by **Ruff and ESLint**, which implement them already — writing them
as SAST rules would duplicate purpose-built tooling with worse results.

**Usage notes.**
- Always pass an explicit local `--config <path>`. Never fetch rules live at scan time: an unpinned
  ruleset makes the gate non-reproducible and executes third-party logic against client source.
- Findings emit SARIF, so they can be ingested by ADS Code Security where that is licensed.

---

### 3.6 osv-scanner — SCA, OSS licences, source SBOM

| | |
|---|---|
| **Level / gate** | D · **G3 Static** |
| **Engine licence** | Apache-2.0 |
| **Content licence** | OSV database |
| **Egress / telemetry** | Queries osv.dev; **offline mode available** with a local database. No telemetry. |

**Purpose.** Three jobs in one tool: known vulnerabilities in dependencies, OSS licence policy
enforcement, and the source-tree SBOM.

**Why selected.**
- **Lockfile-native.** Reads `requirements.txt`, `poetry.lock`, `package-lock.json`, `go.mod`,
  `pom.xml` and 19+ other manifests directly. No `pip install`, no `npm ci`, no dependency
  resolution step — so the scan cannot silently return an empty result.
- **Broader vulnerability coverage.** OSV aggregates GHSA, PyPA, npm, RustSec and NVD. NVD-only
  scanners miss the large share of Python and JavaScript advisories that never receive an NVD entry.
- **Native licence gating.** Reads licence data from deps.dev and filters against an **SPDX
  allowlist** — structured identifiers with proper `AND`/`OR` expression handling, rather than
  pattern-matching free-text licence evidence.
- **Offline database mode**, which makes it viable in a deny-by-default tenant.
- No API key, no multi-hundred-megabyte database build, no JVM.

**Coverage.** C/C++, Dart, Elixir, Go, Java, JavaScript, PHP, Python, R, Ruby, Rust; plus container
images (Alpine, Debian, Ubuntu packages and their bundled Go/Java/Node/Python dependencies).

**Usage notes.**
- Licence policy is expressed as an SPDX allowlist derived from `agent.md §8`. Tier the licence classes
  rather than using one copyleft bucket:

  | Class | Examples | Treatment |
  |---|---|---|
  | Network copyleft | AGPL, SSPL | Block |
  | Strong copyleft | GPL-2.0/3.0, EUPL | Block, legal review |
  | Weak / file-level | LGPL, **MPL-2.0**, CDDL, EPL | Allow with a notice obligation |
  | Permissive | MIT, Apache-2.0, BSD-*, ISC, MIT-0, CC0-1.0, Artistic-2.0, PSF-2.0, BlueOak-1.0.0 | Allow |
  | Unknown / absent / proprietary | — | **Block** — an unlicensed dependency is all-rights-reserved and carries more risk than a known copyleft one |

  `certifi` (MPL-2.0) is a transitive dependency of `requests` and therefore present in almost every
  Python project. A single copyleft bucket blocks it on day one.
- SBOM output: `--format cyclonedx` (1.4/1.5) or `--format spdx` (2.3), with `--all-packages`. These
  outputs are inventory only and carry no vulnerability data — which is correct for an attestation
  SBOM.
- Emits SARIF.

---

## 4. Level O — optional, in detail

### 4.1 Trivy — IaC, container image, image SBOM, signing

| | |
|---|---|
| **Level / gate** | O · `config` in **G3 Static**, `image` in **G3 Deploy** (alt. to grype) |
| **Engine licence** | Apache-2.0 (relicensed from AGPL) |
| **Content licence** | Apache-2.0 |
| **Egress / telemetry** | Database pull, mirrorable for restricted tenants. No telemetry. |
| **When to enable** | `config`: the repo contains IaC — root parameter **`enableIacScan: true`** (shipped job `iac_scan`, **advisory in v1.39.3: never blocks**) · `image`: the project builds a container |

**Purpose.** Two distinct roles:
- **`trivy config`** — misconfiguration scanning of Terraform, Bicep, CloudFormation, Kubernetes
  manifests, Helm charts and Dockerfiles. This is the security rung missing from the
  `guidelines/devops.md §1.2` IaC ladder, which currently runs syntax → lint → parameter validate →
  what-if with no security check at all.
- **`trivy image`** — vulnerability scanning of the built container image (application dependencies
  *and* base OS layers), the image SBOM, and cosign/Rekor attestation.

**Why selected.** Apache-2.0 across both engine and content, single Go binary, no telemetry, and it
covers four otherwise-unowned checks in one tool. Its cosign and Rekor integration provides artefact
signing and provenance, which the `sdlc-review-security` skill's A08 (CWE-494, "unsigned updates/CI
artifacts") requires and which nothing else in the set provides.

**Usage notes.**
- **`config` ships as the `iac_scan` job** (G3-Static, `enableIacScan`), pinned (`trivyVersion` +
  `trivyChecksum`, scanner-pins.json). Trivy does not read **Bicep**: the job compiles each `.bicep` to
  ARM (`az bicep build`) and scans that, reporting the `.bicep` path. Advisory for now — findings and
  scan failures end the job yellow; a blocking mode with baseline and waivers comes later.
- **Disable the `vuln` and `license` scanners on the filesystem target.** osv-scanner owns those; two
  gates answering the same question from different databases will eventually disagree.
- **Secret scanner: off on `fs`, on for `image`.** gitleaks owns repository secrets. But a secret
  baked into an image layer at build time is not in the repository, so gitleaks structurally cannot
  see it — that surface is Trivy's, and enabling it on the image target is genuinely additive rather
  than duplicative.
- The **image** SBOM is the one that matters for a deliverable — it includes base OS layers, which a
  source-tree SBOM does not. Emit CycloneDX 1.6 or SPDX 2.3; make the image SBOM the canonical one.
- **Scan and validate the image before pushing it to the registry.** Scanning after the push means a
  vulnerable image is already published regardless of the result.
- Mirror the vulnerability database internally in a deny-by-default tenant.

---

### 4.2 OWASP ZAP — DAST

| | |
|---|---|
| **Level / gate** | O · **G3 Deploy** |
| **Engine licence** | Apache-2.0 |
| **Content licence** | Apache-2.0 |
| **Egress / telemetry** | Reaches the staging environment. No telemetry. |
| **When to enable** | Once `stagingUrl` is set and the platform-prerequisites gate records `gate_status: go` |

**Purpose.** Dynamic testing of the running application.

**When to enable.** DAST needs a running application, so it is not applicable until a deployed
environment exists — and it is the first thing to turn on once one does. Enable it in the same
change that flips the platform-prerequisites gate to `go`, so the gap does not outlive the
infrastructure that closed it.

**Usage notes — baseline vs full scan.**

| | `zap-baseline.py` | `zap-full-scan.py` |
|---|---|---|
| Mode | **Passive only** | Passive **+ active** |
| Finds | Missing security headers, cookie flags, information disclosure, insecure form posts | Adds injected-payload testing: SQL injection, reflected/stored XSS, command injection, path traversal, SSTI |
| Runtime | Minutes | Substantially longer |
| Safe against | Production | Requires a disposable environment |

A baseline scan does **not** constitute an OWASP Top 10 vulnerability scan. Use `zap-full-scan.py`
in the release pipeline against a disposable staging environment. If the baseline scan is retained
instead, `agent.md §8` must describe it as
a passive security-header and configuration check.

- Pin the image by digest. The current official images are `zaproxy/zap-stable` (Docker Hub) and
  `ghcr.io/zaproxy/zaproxy:stable`; `owasp/zap2docker-stable` was deprecated in 2023.
- Run on a fixed-egress agent pool in a deny-by-default tenant — it connects into staging.

---

### 4.3 The remaining optional tools

| Tool | Purpose | Engine licence | Content licence | When to enable |
|---|---|---|---|---|
| **Bandit** | SAST, Python depth | Apache-2.0 | built-in | Python-heavy repo wanting a second Python-specific lens. Overlaps Opengrep; noisy on `assert`, `subprocess`, `random`. Local, no telemetry. |
| **OWASP Dependency-Check** | SCA for **JVM / .NET** | Apache-2.0 | NVD (US public domain) | JVM or .NET projects — its Jar/POM/nuspec/assembly analyzers are mature and default-on. **Not suitable for Python or JavaScript**: the Pip and Python analyzers are experimental and require `--enableExperimental`, and CPE-based matching produces high false-positive and false-negative rates. Requires `--nvdApiKey` and a cached or centralised database, otherwise the NVD build is rate-limited to hours. Current release line is 13.x; the canonical repository is `dependency-check/DependencyCheck`. |
| **ADS Code Security** | CodeQL SAST + dependency scanning | Commercial | Commercial | Where licensed. Deepest available SAST; supersedes Opengrep. Ingests third-party SARIF, so the rest of the set reports into the same dashboard. |
| **ADS Secret Protection** | Secret scanning + **push protection** | Commercial | Commercial | Where licensed. Push protection — blocking the secret before it reaches the server — has no free server-side equivalent. |
| **Schemathesis** | API contract property testing | MIT | n/a | Large external API surface, high API churn, or a regulated workload requiring a deterministic contract gate. G1. |
| **Spectral** | Deterministic OpenAPI lint | Apache-2.0 | project ruleset | When AI-driven OpenAPI lint is not deterministic enough. G2. Pin the version. |
| **SonarQube Community Build** | Long-horizon quality trend | LGPL-3.0 | **Sonar Source-Available Licence v1.0** | Coverage and duplication trend across the codebase. Note the split: the core is LGPLv3, but the **bundled analyzers moved to SSALv1 on 29 Nov 2024** and are not open source. |

#### Advanced Security is two SKUs

ADS is two separately-billed products, approximately **$49 per active committer per month each**:

- **GitHub Secret Protection** — secret scanning + push protection
- **GitHub Code Security** — CodeQL scanning + dependency alerts + third-party SARIF ingestion

A project may hold one and not the other, so `§12` must record them independently rather than as a
single `advanced-security` flag.

---

## 5. Coverage

Three views of the same set: by tool, by check, and by OWASP category. No check has two owners —
two gates answering the same question from different databases will eventually disagree, which is
worse than a single answer.

### 5.1 By tool — what each one delivers

| Owner | Level · Gate | Scans | Forbidden Patterns owned | OWASP owned |
|---|---|---|---|---|
| **gitleaks** | D · G1 | Credentials — PR diff per-PR, full history at onboarding | FP-05 *(secrets half)* | supports A04 · LLM02 |
| **Ruff** | D · G2 *(Python)* | Lint + style | **FP-01** `S110`/`E722` · **FP-02** `T201` · **FP-03** `B006` · **FP-08** `ASYNC210/220/221/222/230/251` · **FP-09** | — *(quality, not security)* |
| **ESLint** | D · G2 *(JS/TS)* | Lint + style | **FP-02** `no-console` · **FP-04** `no-explicit-any` · **FP-09** `require-description` | — |
| **mypy / tsc** | D · G2 | Type checking | **FP-04** *(enforcement)* · **FP-09** *(type-error half)* | — |
| **Checkstyle** | D · G2 *(Java)* | FP lint | **FP-01** `EmptyCatchBlock`/`IllegalCatch` · **FP-02** `System.out`/`printStackTrace` · **FP-09** `@SuppressWarnings` without reason | — |
| **dotnet format** | D · G2 *(.NET)* | Format / style / analyzers | at the project's `.editorconfig` severities | — |
| **Opengrep** | D · G3-Static | SAST — application source | **FP-05** *(URLs, ports, env names)* · **FP-10** | **A04 · A05 · A08** · partial A01 *(SSRF, taint)*, A07, LLM05 |
| **osv-scanner** | D · G3-Static | Dependency CVEs · OSS licences · source SBOM | — | **A03** |
| **Trivy `config`** | O · G3-Static | IaC misconfiguration | — | **A02** *(infrastructure)* |
| **Trivy `image`** | O · G3 | Container vulns · image SBOM · secrets in layers · signing | — | **A03 · A08** |
| **ZAP full-scan** | O · G3 | DAST — running application | — | **A02 · A05** *(active)* · partial A07 |
| **G1 coverage** | D · G1 | `diff-cover` + `ac-coverage-check` | **FP-11** | — |
| **AST / threshold check** | D · G2 | Structural, advisory | **FP-07a** *(exact)* · **FP-07b/c**, **FP-06** *(proxy)* | — |
| **Cody `security-reviewer`** | buddy | Semantic review, full repo context | **FP-06** *(judgement)* · **FP-07d** | **A01 · A06 · A09 · A10 · API01 · LLM01–10 · ASI01–10** |
| **Bandit** | O · G3-Static | Python SAST depth | overlaps Opengrep | overlaps A04 / A05 |
| **Dependency-Check** | O · G3-Static | SCA for JVM / .NET | — | A03 *(alternative)* |
| **ADS Code Security** | O · G3-Static | CodeQL SAST + dependency scanning | — | supersedes the Opengrep rows |
| **ADS Secret Protection** | O · G1 | Secrets + push protection | FP-05 | — |

Every Forbidden Pattern now has a named owner. FP-01, 02, 03, 04, 08 and 09 were previously claimed
by a `lint` layer that did not exist; FP-06 and FP-07 split three ways by decidability rather than
all landing on the AI review.

### 5.2 By check — one owner each

| Check | Owner | Level | Gate |
|---|---|:-:|---|
| Secrets — repository | gitleaks | **D** | G1 |
| Secrets — image layers | Trivy `image` | O | G3 |
| Lint / style — Python | Ruff | **D** | G2 |
| Lint / style — JS/TS | ESLint | **D** | G2 |
| Lint (FP rules) — Java | Checkstyle (+ Spotless when declared) | **D** | G2 |
| Lint / style — .NET | dotnet format | **D** | G2 |
| Unit coverage — Java / .NET | JaCoCo / coverlet → diff-cover | **D** | G1 |
| Type checking | mypy / tsc | **D** | G2 |
| SAST — multi-language | Opengrep | **D** | G3-Static |
| SCA — dependency vulnerabilities | osv-scanner | **D** | G3-Static |
| OSS licences | osv-scanner | **D** | G3-Static |
| Source SBOM | osv-scanner | **D** | G3-Static |
| IaC misconfiguration | Trivy `config` | O | G3-Static |
| Container image vulnerabilities | Trivy `image` | O | G3 |
| Image SBOM | Trivy `image` | O | G3 |
| Artefact signing / provenance | Trivy → cosign / Rekor | O | G3 |
| DAST | ZAP full-scan | O | G3 |
| Semantic security review | Cody `security-reviewer` | buddy | — |
| SAST — Python depth | Bandit | O | G3-Static |
| SCA — JVM / .NET | Dependency-Check | O | G3-Static |

### 5.3 By OWASP category

OWASP Top 10 **2025** numbering (2021's A06 Vulnerable Components is now A03 Software Supply Chain
Failures, SSRF moved into A01, and A10 is Mishandling of Exceptional Conditions). Stated explicitly because a tool list implies coverage it does not have. Three categories are not
reachable by any scanner at any configuration.

| Category | Opengrep | ZAP | Other tool | Verdict |
|---|:-:|:-:|---|---|
| **A01** Broken Access Control *(incl. SSRF)* | partial *(SSRF taint only)* | only with configured users/roles | — | **judgement** |
| **A02** Security Misconfiguration | partial | **✓** | Trivy `config` (IaC) | covered |
| **A03** Software Supply Chain Failures | — | — | **osv-scanner · grype / Trivy `image`** · scanner pins | strongest coverage |
| **A04** Cryptographic Failures | ✓ | partial (TLS) | — | covered |
| **A05** Injection | ✓ | ✓ *(full-scan only)* | — | covered both sides |
| **A06** Insecure Design | ✗ | ✗ | ✗ | **judgement only** |
| **A07** Authentication Failures | partial | partial | — | partial |
| **A08** Software or Data Integrity Failures | ✓ | — | cosign / Rekor | covered |
| **A09** Security Logging & Alerting Failures | partial | ✗ | — | **judgement-led** |
| **A10** Mishandling of Exceptional Conditions | ✗ | partial *(error leakage)* | Ruff `S110`/`E722` · Checkstyle FP-01 *(swallowed errors)* | partial — failing open is **judgement** |
| **API01 · LLM01–LLM10 · ASI01–ASI10** | partial (LLM05 only) | ✗ | — | **judgement** |

A01 and A06 are the residue. A missing ownership check is syntactically ordinary code, and insecure
design is not a code pattern at all — neither is reachable by static or dynamic analysis. They are
owned by the buddy `security-reviewer`, which has whole-repository context; a CI diff with three
lines of surrounding code structurally cannot answer them.

ZAP's real contribution is **A02** and **A05 by active testing** — the latter only with
`zap-full-scan.py`, not the passive baseline.

---

## 6. Not yet owned

| Gap | Detail |
|---|---|
| ~~`THIRD-PARTY-NOTICES`~~ | **Closed (v1.39.0).** Generated from the SBOM by `third-party-notices.py` in the G3-Static `sbom` job and published with the SBOM artefact — so a deliverable carries the notices Apache-2.0 §4(d) and the BSD variants require. |
| ~~gitleaks pre-commit hook~~ | **Closed (v1.39.0, C6).** Ships as `framework/hooks/pre-commit` (`agent.md §8`); install with `cp framework/hooks/pre-commit .git/hooks/pre-commit`. Opt-in per developer — a local hook can always be skipped, so G1's `secret_scanning` job stays the enforcing control. |
| **A06 Insecure Design** | No tool, at any configuration. Worth stating plainly rather than implying coverage. |

---

## 7. Not selected

Recorded so the decisions are not re-litigated, and so a future licence change is noticed.

| Tool | Reason |
|---|---|
| **Semgrep** | The engine is LGPL-2.1, but the Semgrep Registry rules moved to the **Semgrep Rules Licence v1.0** in December 2024: *"You may use the rules only for your own internal business purposes"* and *"this license does not allow you to distribute the rules, or to make them available to others as a service."* Unlike LGPL, this restricts **use**, not only distribution, so a client engagement is not clearly covered. In addition, `--config=auto` loads from the registry, which forces metrics on — hashed project URL, IP address, CI provider, per-language file and byte counts — and the ruleset is fetched live, making the gate non-reproducible. Superseded by Opengrep, which is LGPL-2.1, sends no telemetry, and provides inter-procedural taint analysis. |
| **OWASP Dependency-Check as the default SCA** | Retained as a Level O option for JVM/.NET, where it is strong. Not suitable as the default for a Python/TypeScript stack: experimental Python analyzers, CPE-based matching, NVD-only coverage, and a mandatory NVD API key plus database caching strategy. |
| **syft** | Apache-2.0 and the broadest cataloger coverage of the available generators, but both osv-scanner and Trivy emit SBOMs as a by-product of jobs that already run, and Trivy additionally produces the **image** SBOM — the artefact that actually ships. Retaining syft would mean a third tool, job and version pin to produce the less useful of the two. **Reconsider if a client contract specifies NTIA minimum elements or EU CRA conformity**; verify the chosen tool's output satisfies the clause before relying on it. |

---

## 8. Maintenance

`last_verified: 2026-09-29`

Re-verify every entry annually — engine licence, content licence, telemetry behaviour, and whether
the project is still maintained. `preflight.py` warns at 11 months and fails the build at 13, using the
same date-enforcement pattern already applied to `advisory_until` and §12.11 waiver expiry. `preflight.py`
takes no flags: every run reads the `last_verified` above, alongside the `scanner-pins.json` review dates.

Two vendors changed their **content** licence within a month of each other in late 2024 while their
engine licences stayed unchanged. A bill of materials that is not re-read on a schedule will not
catch the next one.

---

## 9. Licensing and IP — internal use vs client delivery

This section is generic and applies to any adopting project. It covers two separate things: the
**Framework's own IP** and the **third-party tools** it runs. For the exact notices and SOW wording,
see the repository `README.md` → *Licensing & Intellectual Property*, [`LICENSE.md`](../LICENSE.md)
(internal) and [`NOTICE.md`](NOTICE.md) (ships into the adopting repo).

### 9.1 The Framework itself

The Framework — methodology, standards, templates, configuration, scripts, skills, documentation and
workflows — is **Accenture Background IP**. It is not a product and is not open source.

| | Internal use | Client delivery |
|---|---|---|
| **Governed by** | the internal `LICENSE.md` (proprietary, internal-use) | the **SOW / client agreement** — a separate licence is **not** required |
| **Ownership** | Accenture retains all right, title and interest | Accenture **retains** Background IP; the client gets a **right to use**, not ownership |
| **What goes in the repo** | `LICENSE.md` + `NOTICE.md` | **`NOTICE.md` only** (Background-IP notice) — the internal `LICENSE.md` is **not** placed in a client repo |
| **What to formalise** | authorised-use per Accenture policy | the Background-IP position in the **SOW** (model wording in `README.md`) |

Distinguish the **generic, reusable Framework** (Accenture Background IP) from **client-specific
adaptations and deliverables** (governed by the client agreement in the usual way). Framework-derived
materials placed in a client repository carry the short Background-IP notice in `NOTICE.md`, which does
not alter the contractual position.

### 9.2 Third-party tools — where the licence actually bites

**Running a tool in CI is not distribution.** For every default tool here (MIT, Apache-2.0, LGPL-2.1),
executing the CLI in a pipeline creates **no** licence obligation — internal or client. LGPL-2.1 §0 is
explicit: *"the act of running a program using the Library is not restricted."* The obligations appear
only when a tool's **binary, rules, or output** are **shipped** — bundled into a deliverable, vendored
into a client repo, or redistributed.

| Tool / class | Licence | Internal use (run in CI) | Client-deliverable impact |
|---|---|---|---|
| gitleaks, Ruff, ESLint, mypy | MIT | none | none from running; if a **binary is vendored**, include the MIT notice |
| Opengrep (engine) | LGPL-2.1 | none | none from running; if the **binary is vendored**, ship the LICENSE, keep notices, link to source. Nothing is linked into a product, so the LGPL linking clauses do not engage |
| Opengrep own FP rules | Accenture IP | Accenture Background IP | governed by the SOW like the rest of the Framework |
| osv-scanner, Trivy, grype, ZAP, Bandit, Dependency-Check | Apache-2.0 | none | if the **binary or its output is redistributed**, Apache-2.0 §4 requires preserving notices and a NOTICE file — the pipeline generates `THIRD-PARTY-NOTICES` from the SBOM for exactly this |
| tsc | Apache-2.0 | none | project-owned toolchain; standard Apache notice if vendored |
| **Semgrep registry rules** | **SRL v1.0** | restricts **use**, not just distribution → **not used** (superseded by Opengrep) | would be a problem on a client engagement even without redistribution — this is *why* Opengrep is the default |
| **SonarQube analyzers** | **SSALv1** | source-available, not open source — **optional only**, enable deliberately | review before use on a client engagement |
| ADS Code Security / Secret Protection | commercial (~$49/committer/mo each) | requires an Accenture or client licence | licensing is per the applicable agreement; two separately-billed SKUs (§4.3) |

**The generated artefacts also carry licences.** An SBOM and any `THIRD-PARTY-NOTICES` file describe
third-party components; when a deliverable ships, Apache-2.0 §4(d) and the BSD variants require the
notices to travel with it — the G3-Static `sbom` job generates `THIRD-PARTY-NOTICES` from the SBOM (`third-party-notices.py`) and publishes it with the SBOM artefact.

**Content-licence drift is the recurring risk.** Two vendors changed their *content* licence in a month
in late 2024 while the engine licence stayed open. That is why the default set avoids use-restricted
content (Opengrep over Semgrep) and why §8 ages this BoM. Re-check before relying on any tool on a new
client engagement.

### 9.3 AI-assisted development

The Framework supports AI-assisted development; **AI-generated outputs require human review, testing and
validation before use or delivery**, and using the Framework does not reduce the delivery team's
responsibility for the security, quality, compliance and licensing of the result. The full AI-Assisted
Development Notice is in [`NOTICE.md`](NOTICE.md) and ships into every adopting repo.
