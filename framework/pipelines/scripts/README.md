# Pipeline gate scripts

> The gate stage templates (`../azure-pipelines.g{1,2,3-static,3-deploy}.yml`) invoke small scripts to
> do the mechanical work — enforce a scanner's severity gate, resolve the spec, post a PR summary, build
> the release note. **No LLM/AI call runs in CI (v1.39.0):** the semantic code review is buddy-side
> (Cody/Rex, the `sdlc-review-code` skill). Every script here ships as a **reference implementation**;
> the **one** exception — `smoke-test.py` — is project-owned (it needs the app's routes).
>
> Each gate adapter is pure JSON → normalise → subtract baseline/waivers → fail on what's left, and
> writes `<gate>-gate-findings.json` (one schema) which `g3-post-comments.py` and `release-note.py`
> read. **Ship them, don't fork them** — move all variation to `§12` or a template parameter.

## G1 — tests + secret detection (runs on every PR)

| Script | Gate job | Needs | Notes |
|---|---|---|---|
| `flake-check.py` | G1 · flake age | ledger or JUnit | Fails if a test has been flake-quarantined > 24h (§6). |
| `coverage-floor.py` | G1 · Java / .NET coverage (`coverageScope: all`) | JaCoCo or Cobertura XML | Whole-repo line-coverage floor, summed across modules / test projects. The default changed-lines gate is diff-cover, which reads JaCoCo and coverlet output directly. |
| `ac-coverage-check.py` | G1 · AC coverage | git + `specs/` | Fails if any AC/edge case in the active spec has no `test_preview` row — for a brownfield lite spec (`specs/<id>-lite.md`), if any AC has no existing test in its `test_mapping` table. Honours the §9.1 exemption via `_speclib.py`. |
| `deferred-tests-check.py` | G1 · deferred tests | git + registry | Enforces the §12.10 CI-deferred registry **shrink-only**; malformed table exits 2. |
| `gitleaks-gate.py` | G1 · secret scan | gitleaks JSON | **Secret detection moved to G1 (every PR).** A detected secret always blocks. The raw report (matched secret values) is never published — only the findings file. |
| `ado-advanced-security-check.py` | G1 · secret scan (optional) | `ADO_PAT` | The licensed alternative (ADS Secret Protection, adds push protection). 3 modes: `enforce` / `warn` / `not-applicable`. |

`preflight.py` requires **one** secret adapter to exist. The default is `gitleaks` (free); a
`gitleaks` pre-commit hook ships at `../../hooks/pre-commit`.

## G2 — deterministic checks (runs on the PR; no LLM)

| Script | Gate job | Needs | Notes |
|---|---|---|---|
| `spec-alignment.py` | G2 · spec alignment | git only | Deterministic, per commit (v1.39.4 — the same rule as `spec-trace.py`, from `_speclib.py`): every PR commit cites a spec id; every cited spec exists and is approved; behaviour changes carry a spec update / `spec_sync_log`. A commit with no Conventional Commits prefix is a warning (`--require-conventional-prefix` fails it). Does not check ACs (G1's `ac-coverage-check.py` does). Honours the §9.1 exemption; degrades (checks the branch's spec presence/status) when the base ref is unreachable. |
| `fp-check.py` | G2 · FP-06/07/09 advisory | git only | Heuristic checks for FP-06 (inline prompts) and FP-07 (God State / monolithic graph / untyped Utility), and FP-09's reason clause (`# noqa: X` / `# type: ignore[X]` / `eslint-disable…` / `@ts-ignore` with no reason — F45). **Advisory** — reports at `suggest`, exits 0; `--fail` promotes it to blocking once thresholds are tuned (§12.10). |

Lint + types (**Ruff · ESLint · mypy · tsc**; **Checkstyle** FP rules + Spotless for Java; `dotnet format`
for .NET) are run directly by the G2 template (no adapter script); they enforce FP-01/02/03/04/08/09.

The spec-alignment job also runs `framework/scripts/knowledge_skills.py --check`: it fails when a
guideline or pattern changed and the knowledge skills in `.claude/skills/` were not rebuilt
(`python framework/scripts/knowledge_skills.py`, committed with the change) — otherwise the buddies keep
reading the old text.

## G3-Static — security scanning (checkout-only; runs on the PR by default)

| Script | Gate job | Needs | Notes |
|---|---|---|---|
| `sast-gate.py` | G3-Static · SAST | Opengrep JSON | Normalises + gates NEW findings ≥ severity. Opengrep's JSON is Semgrep-schema-compatible, so this parses it unchanged. `--baseline`/`--waivers` optional. |
| `osv-gate.py` | G3-Static · SCA + licences | osv-scanner JSON | Vulnerabilities **and** the four-class SPDX licence policy (network/strong copyleft + unknown block; weak/permissive allow). Replaced Dependency-Check + the old `license-gate.py`. |
| `spec-trace.py` | G3-Static · traceability | git (ADO optional) | Every commit references a spec id (§9.1); `--check-ado-linkage` degrades to warn-only if ADO is unreachable. |
| `third-party-notices.py` | G3-Static · notices | SBOM JSON | Generates `THIRD-PARTY-NOTICES` from the SBOM (Apache-2.0 §4(d) / BSD attribution). |
| `release-note.py` | G3-Static · release note | git | Builds the note from merged spec ids; `--include-scan-results` fills the gate-findings table. |
| `g3-post-comments.py` | G3-Static · PR comment | `ADO_PAT` (or `--dry-run`) | One PR summary — new findings first, baseline collapsed to a count. |
| `seed-baseline.py` | G3-Static · baseline | gate-findings | Seeds / verifies the brownfield baseline; `--adopt-gate` adds one gate's current findings (used on the v1.39 scanner-swap migration). |

Bandit (optional Python-depth SAST) also feeds `sast-gate.py` when `enableBandit: true`.

`iac-scan-report.py` (G3-Static, `enableIacScan: true`) reads Trivy `config` JSON — Terraform, ARM,
Bicep (compiled to ARM by the job), CloudFormation, Kubernetes, Helm, Dockerfiles — and lists the failed
checks. **Advisory in v1.39.3:** it always exits 0; findings or a scan that could not run make the job
yellow ("succeeded with issues"), never red.

## G3-Deploy — deploy-dependent (per environment)

| Script | Gate job | Needs | Notes |
|---|---|---|---|
| `container-gate.py` | G3-Deploy · image scan | grype JSON | Gates the built image before push (grype; Trivy is an equivalent alternative). Refuses an unrecognised schema rather than reporting zero. |
| `zap-gate.py` | G3-Deploy · DAST | ZAP JSON | Gates ZAP riskcode ≥ severity. `zapScanMode: baseline` (passive, default) or `full` (active). |

## Shared / assessment (not gates)

| Script | Notes |
|---|---|
| `_gatelib.py` | Shared normalise / baseline / scoped-waiver helper for every adapter. No external deps. |
| `_speclib.py` | One spec-id resolver + the §9.1 enablement exemption, shared by the spec scripts. |
| `preflight.py` | Fails fast on a missing script, an unset required variable, a platform gate that isn't `go`, a malformed §12.10/§12.11 registry, a stale scanner pin, or a stale `TOOLING-BOM.md`. |
| `waiver-check.py` | Enforces the §12.11 registry (expiry / third-renewal), exports active ids, and `--report-unused` flags waivers that match nothing (likely stale after a scanner swap). |
| `baseline-metrics.py` / `adoption-report.py` / `rule-parity.py` | Adoption baseline + productivity delta · adoption scorecard (gate ENFORCEMENT, not presence) · proof a context edit removed no rule. |

## Smoke test locally (no ADO, no AI key)

```bash
# spec-alignment against an offline scenario:
echo '{"spec_id":"US-1234","spec_status":"draft","code_changed":true}' > pr.json
python framework/pipelines/scripts/spec-alignment.py --local pr.json     # fails: status not approved

# FP-06/07 advisory scan over the repo (reports; never fails unless --fail):
python framework/pipelines/scripts/fp-check.py --root .

# any gate adapter over a scanner's JSON fixture:
python framework/pipelines/scripts/osv-gate.py --report osv.json --findings-out out.json
```

> **Full verification needs a real pipeline.** The local checks prove the scripts parse and gate
> correctly — not that the ADO wiring is right for your org. Treat the first pipeline run as the
> acceptance test.

## Secrets

Never hard-code keys or PATs (that's `FP-05`, and it fails the G1 secret scan). Supply them from the
pipeline's secret store as env vars. The default stack needs **only** `ADO_PAT` (PR comments; Work
Items: Read & Write). It needs **no AI key** (no LLM in CI) and **no NVD key** (the default SCA is
osv-scanner, which is lockfile-native). An NVD key is required only if you opt into the optional OWASP
Dependency-Check (JVM/.NET). See `../README.md` § Secrets and `../../TOOLING-BOM.md §9`.

## Still project-owned (Rex scaffolds this per project)

- **`smoke-test.py`** (G3-Deploy) — hits the app's own critical endpoints. `preflight.py` intentionally
  does **not** require it, since `smokeTestScript` is a project-provided path. Tracked as an enabler
  Task, not a product User Story (`agent.md §2`).
