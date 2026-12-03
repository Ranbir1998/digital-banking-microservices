# Pipelines — CI/CD templates + scanner configs

> Drop-in templates for the three CI gates (G1, G2, G3) plus the canonical scanner configs they
> reference. Adopted by each project's root `azure-pipelines.yml` via stage-template import.

---

## Inventory

| File | Stage / Tool | Purpose |
|---|---|---|
| `azure-pipelines.root.yml` | Root orchestrator (reference) | Copy to your repo root as `azure-pipelines.yml`. Imports **G1 + G2 + G3-Static** (`runG3: true` — G3-Static is checkout-only and runs on PRs so it can block a merge). The **G3-Deploy** tier is off (`runG3Deploy: false`) until the platform gate is `go`; run it per environment or from `azure-pipelines.release.yml`. Uses your §12.1 default branch, no project-specific build steps. **A committed YAML does nothing until you create the ADO pipeline object from it and add a branch policy** — see "How to adopt". |
| `azure-pipelines.g1.yml` | G1 — Unit, integration & contract tests | Pytest, Jest/Vitest, JUnit (Maven/Gradle + JaCoCo), `dotnet test` (xUnit/NUnit/MSTest + coverlet) — each run when its stack is detected (the pack's own `framework/` is not); changed-lines coverage gate; **AC-coverage gate** (`ac-coverage-check.py` — every AC/edge case mapped in `test_preview`; for a brownfield lite spec, every AC in its `test_mapping`); flake detection. Schemathesis contract job is included but commented out — opt in per `agent.md §12.5`. E2E and load/perf are NOT here — they need a deployed environment (see G3). |
| `azure-pipelines.g2.yml` | G2 — lint, types & spec alignment (no LLM in CI) | Ruff · ESLint · mypy/tsc (the FP-01/02/03/04/08/09 enforcers); Checkstyle FP rules + Spotless (Java); `dotnet format --verify-no-changes` (.NET); `spec-alignment.py` (every PR commit); `framework/scripts/knowledge_skills.py --check` (fails when a guideline or pattern changed without the knowledge-skill rebuild); `fp-check.py` (advisory FP-06/07/09). Spectral OpenAPI-lint job is commented out — opt in per §12.5. The semantic four-reviewer pass is **buddy-side** (the `sdlc-review-code` skill), not CI. |
| `azure-pipelines.g3-static.yml` | **G3 static tier** — stage `G3_Static` | **Needs nothing but a checkout** — no registry, no staging, no platform gate. Runs on the PR by default. SAST (**Opengrep**) · OSS deps + licences + source SBOM (**osv-scanner**, four-class SPDX policy) · spec traceability · THIRD-PARTY-NOTICES · release note · **PR summary comment**. Secret scanning is **not here — it is in G1**. Bandit/Trivy/Dependency-Check optional per §12.5. Brownfield **baseline** blocks only new findings; **waivers** enforced by `waiver-check.py`. SonarQube optional per `agent.md §12.5`. |
| `azure-pipelines.g3-deploy.yml` | **G3 deploy tier** — stage `G3_Deploy` | **Requires the platform-prerequisites gate to be `go`** (container registry + deployed staging + `$(stagingUrl)`). Phase B: Docker build + **container health check + smoke test**. Phase C: **E2E (Playwright)** · **load/perf (JMeter)** · OWASP ZAP. `dependsOn: G3_Static`. |
| `azure-pipelines.g3.yml` | G3 composer (**backward compatibility**) | Thin file that imports both tiers with the *same parameter names* the single G3 stage had, so existing callers keep working. `runDeployTier: false` gives the static tier only. **The stage id `G3` no longer exists** — anything that said `dependsOn: G3` now says `dependsOn: G3_Deploy` (or `G3_Static`). |
| `azure-pipelines.release.yml` | **Release pipeline (root file)** — RECOMMENDED way to run G3 | Preflight → `G3_Static` → optional `G3_Deploy`. `trigger: none` + `pr: none`, so **no branch push and no PR can ever start it**; run it manually, on a tag, or on a commented-out cron. Create it as a *second* ADO pipeline object alongside the CI one. |
| `zap-baseline.conf` | OWASP ZAP | Rule ruleset for the DAST scan, mapped to OWASP Top 10 |
| `framework/spectral.yaml` (one level up) | **OPTIONAL** Spectral | OpenAPI lint rules for teams that opt in. No AI lint runs in CI; the buddy-side review covers the `CODE-CHECK.md` "OpenAPI Lint" items. |

> **Removed from the canonical stack (as of this revision):**
> - `sonarqube-quality-gate.json` — SonarQube is optional; G2's deterministic checks + the buddy-side
>   review cover per-PR quality. Opt in via `agent.md §12.5` with your own `sonar-project.properties`.
> - **Secret scanning is a mandatory capability with a choice of tool** (§8), and it runs in **G1** on
>   every PR: the free **`gitleaks`** is the default (`secretScanner: gitleaks`); **ADO Advanced
>   Security** (Secret Protection + Push Protection) is the optional licensed alternative. Record the
>   choice in `§12`. Both adapters ship.

## How to adopt in a project — the CI baseline (4 mandatory steps)

Adopting the gates is **not** "commit the YAML." It's four steps, and skipping any one leaves you with
gates that look present but don't run or don't block:

1. **Copy the root pipeline.** Copy `framework/pipelines/azure-pipelines.root.yml` to your repo root as
   `azure-pipelines.yml`. It imports G1 + G2 + G3-Static (G3-Static runs on PRs by default; the
   G3-Deploy tier is off until the platform gate is `go`) and contains no project-specific build steps.
   The template paths start with `/` (`- template: /framework/pipelines/azure-pipelines.g1.yml`): a
   bare `azure-pipelines.g1.yml` would resolve at the repository root, where it doesn't exist. A root
   copy made earlier with bare names is repaired by the Dev Lead's setup update; otherwise
   `setup --doctor` warns about it.
2. **Set the default branch.** Replace `main` in the `trigger:`/`pr:` blocks with your project's
   `agent.md §12.1` default branch. Do **not** leave an example value that doesn't match your repo
   (that's how pipelines end up pointed at a branch nobody uses).
3. **Create the ADO pipeline object + confirm one run.** A committed YAML does nothing until a pipeline
   definition in Azure DevOps points at it:
   ```bash
   az pipelines create --name "<project> CI (G1/G2)" \
     --repository <repo> --branch <default-branch> \
     --yml-path azure-pipelines.yml --skip-run false
   ```
   (or ADO UI → Pipelines → New pipeline → Existing YAML). Watch the first run complete.
4. **Make the gates required (branch policy).** "Runs on PR" ≠ "blocks a bad PR". Add a **build
   validation** branch policy on the target branch, or PRs merge even when a gate fails:
   Project Settings → Repos → Branch policies → `<branch>` → Build Validation → this pipeline,
   **Required** (or `az repos policy build create ...`).

> **Gate scripts:** importing the templates is not enough — they call scripts in `scripts/`. **G2 and
> the G1/G3 gate adapters ship runnable**; set the `adoPat` secret (no AI key — no LLM runs in CI) and
> run `preflight.py`.
> **Only `smoke-test.py` is project-owned** (it needs the app's routes — keep it outside `framework/`).
> `preflight.py` fails the run up front on a missing script, an unset required variable, a platform gate
> that isn't `go`, or a malformed §12.11 / §12.10 registry. See `scripts/README.md`.

Rex can do steps 3–4 for you (create the pipeline object, set the branch policy) as enabler Tasks —
and will not report the gates "wired" until the object exists and a run is green.

Then fill in `agent.md §12.9`:
- Pipeline path (this file)
- Environment matrix + approvers
- Rollback strategy (blue-green / canary / redeploy-previous)

## Before your first run — keys the gates need

The default stack is lean. `oss_deps` runs **osv-scanner**, which is lockfile-native — **no NVD API
key and no database download**. CI runs **no LLM** — **no AI key**. The one broadly-needed secret is:

- **`adoPat`** — an ADO PAT (Work Items: Read & Write) so G2/G3 can post their summary comment to the PR.

An **NVD API key** (`nvdApiKey`) is needed **only** if you opt into the optional OWASP Dependency-Check
(JVM/.NET, §12.5) — it is free (<https://nvd.nist.gov/developers/request-an-api-key>). The default
osv-scanner never asks for it.

## What's project-specific vs shared

> **You should never need to edit a shared template to scope a gate.** Everything project-specific
> is a parameter you pass from your own root pipeline. If you find yourself wanting to edit one of
> the files on the left, that is a missing parameter — raise it rather than forking the file, or the
> next framework update will overwrite your change.
>
> Until v1.37.1 this was not true of the G3 stage condition: `agent.md §12.9` option 2 required an
> edit to a file this table says not to edit. `g3StageCondition` closed that.

| Shared (don't edit in projects) | Project-specific (in `agent.md §12.9` or alongside) |
|---|---|
| `azure-pipelines.g1.yml`, `g2.yml`, `g3-static.yml`, `g3-deploy.yml` (stage shape) | Deploy stages, env matrix, approvers · **when** each tier runs (`g3StageCondition`) · registry credential (`dockerRegistryServiceConnection`) |
| `zap-baseline.conf` (OWASP Top 10 ruleset) | Per-project rule additions / IGNOREs (document in `§12.10`) |
| `framework/spectral.yaml` (optional ruleset) | If opted in (`§12.5`): per-project `spectral.local.yaml` extensions |
| ADO Advanced Security configuration | Per-project enablement at Project Settings → Advanced Security; custom secret patterns added in ADO UI |

## Scripts referenced by the pipelines

The G1 / G2 / G3 YAMLs invoke small Python scripts under `framework/pipelines/scripts/` — the bridge
between the canonical AI workflows (the `sdlc-*` skills) and the CI runner. **Not all are shipped**, and the
templates fail loudly (not silently) on a missing one — so know which is which before you wire a gate
in. Full detail + a local smoke-test recipe: [`scripts/README.md`](scripts/README.md).

**Shipped as reference implementations (G2 + the G1/G3 gate adapters run today):**

| Script | Gate | Needs | Purpose |
|---|---|---|---|
| `scripts/spec-alignment.py` · `fp-check.py` | G2 | git only | Deterministic spec-alignment gate; advisory FP-06/07 heuristic and FP-09 reason check. Lint/types (Ruff/ESLint/mypy/tsc) run directly in the template. No AI key — no LLM in CI. |
| `scripts/preflight.py` | root | — | Fails the run up front if a referenced script is missing, a required variable is unset, the target env's **platform gate** isn't `go`, or a **markdown registry** (§12.11 waivers / §12.10 deferred tests) is malformed. |
| `scripts/flake-check.py` | G1 | ledger / JUnit | Flake-quarantine age gate (§6). |
| `scripts/coverage-floor.py` | G1 | JaCoCo / Cobertura XML | Whole-repo coverage floor for the Java and .NET jobs (`coverageScope: all`). |
| `scripts/ac-coverage-check.py` | G1 | git / specs | Deterministic AC-coverage gate: fails if any acceptance criterion or edge case in the active spec has no row in its `test_preview` — a lite spec (`specs/US-####-lite.md`): its `test_mapping` (presence/mapping only; quality is the AI judge in the `sdlc-write-tests` skill). |
| `scripts/baseline-metrics.py` | — (reporting) | `az login` / `ADO_PAT`, or `--local` | Captures the **adoption baseline** (window+filter+method pinned into `baseline.json`) and, with `--compare`, the **measured productivity gain**. Portable: WIQL, done-date bucketing, `ClosedDate → ChangedDate` fallback. Refuses to compare runs measured differently. |
| `scripts/adoption-report.py` | — (reporting) | none (repo-only); `--org/--project` for enforcement | The **adoption scorecard**, computed — including whether G1/G2 is *required* in branch policy (enforcement), not merely present. RAG per area + overall %. |
| `azure-pipelines.metrics.yml` | — (scheduled) | pipeline vars | Runs both report scripts on a **cron**, publishes the artifact and (optionally) commits the markdown to `docs/metrics/`. This is what stops the KPI cadence dying. |
| `scripts/sast-gate.py` (Opengrep) · `osv-gate.py` (SCA + SPDX licences) · `zap-gate.py` · `container-gate.py` (grype) | G3 | scanner JSON | Normalise + gate on new findings ≥ severity (`_gatelib.py`). |
| `scripts/spec-trace.py` · `release-note.py` · `third-party-notices.py` · `g3-post-comments.py` | G3 | git / SBOM / `ADO_PAT` | Traceability; release note; THIRD-PARTY-NOTICES from the SBOM; PR security summary. |
| `scripts/seed-baseline.py` · `waiver-check.py` | G3 | — | Security-baseline shrink-only; §12.11 waiver enforcement. |
| `scripts/gitleaks-gate.py` · `ado-advanced-security-check.py` | **G1** | gitleaks JSON / `ADO_PAT` | Secret detection on every PR (gitleaks default; ADS optional, §8). |

These are **reference** implementations. `_gatelib.py`, `flake-check.py`, the scanner adapters, and
release-note.py are stdlib-only; the ADO-posting / AI paths need `requirements-g{2,3}.txt`.

**The one script still project-owned — `smoke-test.py`** (it needs the app's own routes). Keep it
**outside** `framework/` at the `smokeTestScript` path (default `pipelines/smoke-test.py`); Rex
scaffolds it from the I/O contract in the G3 YAML as an enabler Task (`agent.md §2`). `preflight.py`
does not require it, but the container-validation job fails on a missing file **by design** until it
exists — the "not wired yet" signal, not a broken gate.

## Secrets

These pipelines read several secrets, all of which **must** come from your pipeline's secret
store (Azure Key Vault via service connection, ADO library variable group marked Secret, etc.).
Never embed them in YAML.

**You don't edit any YAML for this.** Both shipped pipelines (`azure-pipelines.root.yml` and
`azure-pipelines.release.yml`) already link the library variable group `sdlc-pipeline-secrets`.
Rex creates the group, adds `adoPat` as a Secret and authorizes the two pipelines; you only create
the PAT and paste its value (see `rex-devops-buddy.md` → "Pipeline secrets").

| Secret | Used by | Scope |
|---|---|---|
| `adoPat` | G1/G2/G3 (post PR comment summaries), G3 (spec traceability, optional ADS check) | ADO PAT — Work Items: Read & Write (+ Advanced Security: Read only if ADS is enabled) |
| `nvdApiKey` | **optional** — only if OWASP Dependency-Check is opted in (JVM/.NET, §12.5) | Free NVD key; the default osv-scanner needs none |
| `testApiUrl`, `stagingUrl` | G1 (contract — when Schemathesis opted in), G3-Deploy (ZAP) | Environment URLs (configured here) |

> No `aiApiKey` — **no LLM call runs in CI** (the semantic review is buddy-side).

### G3-Deploy job switches (pipeline variables)

When the G3-Deploy tier is active, each of its three test jobs runs only if its switch says so. Set
every switch explicitly — `true` runs the job, `false` records that it does not apply. **Preflight
fails with `UNSET GATE TOGGLE` if any is left unset**, because an unset switch would let the stage
pass with nothing behind it. Rex sets them with you when he wires G3-Deploy.

| Variable | Job it runs | Needs |
|---|---|---|
| `HasUI` | `e2e_tests` — Playwright against `stagingUrl` | E2E tests in the project (`nodeWorkingDirectory` if not at the root) |
| `HasPerfSLO` | `perf_tests` — JMeter load / perf | At least one `perf/*.jmx` plan (the job fails without one) |
| `HasRunningApp` | `dast_zap` — OWASP ZAP baseline scan | A reachable `stagingUrl` |

PAT lifecycle: 90-day rotation; revoke on offboarding; one PAT per developer named after them.
For the adoption runbook (the four-step CI baseline: root pipeline → §12.1 branch → pipeline object +
one green run → Required branch policy) see the `sdlc-check-platform-prerequisites` skill, "CI
baseline (Phase 3) — the four mandatory steps".

## Network reachability — `staticEgressPool` (deny-by-default tenants)

Several gate jobs make **outbound** calls. On a Microsoft-hosted agent the egress IP rotates and
cannot be allowlisted in practice, so in a deny-by-default tenant those calls 403 or time out. The
root pipeline exposes one parameter — `staticEgressPool` — naming a **fixed-egress agent pool**
(self-hosted, or a Managed DevOps Pool behind a NAT gateway) whose IP you allowlist. Empty = hosted
(fine only where the endpoints are reachable from hosted agents). See `agent.md §8` (G-9),
the `sdlc-check-platform-prerequisites` skill (reachability pillar), and record the choice in `agent.md §12.14`.

| Parameter | Default | Effect |
|---|---|---|
| `staticEgressPool` | `''` (hosted) | When set, the outbound-calling jobs run on `pool: { name: <value> }` instead of `vmImage: ubuntu-latest`. |

Jobs it routes to the fixed-egress pool: the **G3-Static** scanner jobs (they pull tools / query the
advisory DB) and **G3-Deploy** `e2e_tests`, `perf_tests`, `dast_zap` (all reach `$(stagingUrl)`). `container_validation` stays hosted on purpose —
its smoke test hits `localhost` inside the job, so it needs no outbound path. Set it once at the root —
`azure-pipelines.yml` is a **copy** of `azure-pipelines.root.yml` (the root has its own `trigger:` / `pr:` /
`variables:`, so it cannot be included as a template), and the value is that parameter's `default:`.
Rex sets it for you from `docs/ops/gate-config.md`:

```yaml
# azure-pipelines.yml (your copy of azure-pipelines.root.yml)
parameters:
  - name: staticEgressPool
    type: string
    default: 'my-fixed-egress-pool'             # '' = stay on Microsoft-hosted agents
```
