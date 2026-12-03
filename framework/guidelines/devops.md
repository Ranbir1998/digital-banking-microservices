# DevOps & Infrastructure Guidelines

> **When does Rex load this?** Always, for IaC, pipeline and environment work — setup installs it
> as the `sdlc-devops-guide` skill (Rex reads the index, then the topic files the work needs). These
> guidelines are the infrastructure counterpart of the per-language coding recipes. They tell Rex (and
> any team member working on infra) how to structure, validate, and promote
> infrastructure-as-code across environments.
>
> Rex reads this file alongside the `sdlc-write-release-note` skill (release process) and
> `framework/pipelines/README.md` (CI/CD templates). Code guidelines are the per-stack
> `sdlc-stack-<stack>` skills (from `python.md`, `java.md`, …) — this file does NOT cover
> application code.

---

## 1. Cloud-Agnostic Principles

These apply regardless of cloud provider. Every project MUST follow them; the
provider-specific sections below add concrete implementation details.

### 1.1 IaC-first

Every cloud resource is defined in code — no portal/console clicks for
production resources. Manual changes are acceptable only for initial
subscription/account bootstrap and emergency break-glass scenarios (documented
retroactively as an ADR exception in `agent.md §12.10`).

### 1.2 Validation gates

Every IaC change goes through a **four-step validation ladder** before reaching
any environment. The first two run locally whenever IaC changes (pre-commit); the
last two run in the deploy step, right before each apply. None of them runs in the
CI gates — see §2.4 for why and where.

| Step | Purpose | Blocking? | When |
|------|---------|-----------|------|
| **V1 — Syntax check** | Catches parse errors, typos, missing required properties | Hard block | Every save / pre-commit |
| **V2 — Lint** | Best-practice violations, naming conventions, deprecated API versions | Warning (Rex flags) | Pre-commit or PR |
| **V3 — Parameter validate** | Template + parameter compatibility against provider resource schemas | Hard block | Before any deployment |
| **V4 — What-if / Plan** | Shows exactly what will be created, updated, or destroyed | User review | Before any deployment — user MUST read the output |

> **Rex guardrail:** BEFORE applying any IaC change to an environment, Rex MUST
> run at least V1 + V3. If V3 fails, Rex stops and shows the error.
> V4 output is always shown to the user for approval — Rex never auto-applies.

### 1.3 Environment parity

All environments (dev, staging, prod) are deployed from the **same templates**.
Differences between environments live exclusively in parameter files — never in
conditional logic inside the template unless guarded by an explicit parameter
(`enableDiagnostics`, `skuTier`, etc.).

```
infra/
├── <provider>/                          # e.g. azure/, aws/, gcp/
│   ├── <workload>/                      # e.g. aca/, aks/, functions/, ecs/
│   │   ├── main.<ext>                   # Orchestration template
│   │   ├── modules/                     # Reusable building blocks
│   │   │   ├── networking.<ext>
│   │   │   ├── compute.<ext>
│   │   │   ├── storage.<ext>
│   │   │   └── ...
│   │   ├── parameters/
│   │   │   ├── dev.<ext>                # Dev environment params
│   │   │   ├── staging.<ext>            # Staging environment params
│   │   │   └── prod.<ext>              # Prod environment params
│   │   └── <linter-config>              # e.g. bicepconfig.json, .tflint.hcl
│   └── <workload-2>/                    # second compute model if needed
│       └── ...
```

A project with a single compute model can omit the `<provider>/` level
(e.g. `infra/aca/main.bicep` instead of `infra/azure/aca/main.bicep`) — as
long as the pattern is consistent within the repo.

### 1.4 Secret management

- Secrets (connection strings, API keys, certificates) NEVER appear in IaC
  templates, parameter files, or pipeline variables in plain text.
- Use the provider's secret store (Azure Key Vault, AWS Secrets Manager,
  GCP Secret Manager) and reference secrets by URI/ARN.
- Pre-commit hooks or CI scanners MUST detect leaked secrets before they reach
  the remote (see `agent.md §12.9` scanner stack).

### 1.5 Tagging & naming conventions

Every deployed resource MUST carry at least these tags (or equivalent labels):

| Tag | Example | Purpose |
|-----|---------|---------|
| `project` | `genai-poc` | Cost attribution |
| `environment` | `dev` / `staging` / `prod` | Environment identification |
| `managed-by` | `bicep` / `terraform` | IaC tool tracking |
| `owner` | `team-alpha` | Accountability |

Naming convention: `{project}-{environment}-{resource-type}-{suffix}`.
Example: `genai-dev-kv-001` (Key Vault in dev). The project MAY define a
different convention in `agent.md §12.9`; if defined there, it overrides this
default.

### 1.6 Least-privilege IAM

- Deployments use a dedicated service principal / service account with
  **only the permissions required for that environment**.
- No wildcard permissions (`*`) in production.
- Rex audits IAM assignments when onboarding a new environment
  (the platform pre-flight below validates each principal's scopes).
- **Before generating IaC/pipeline files or deploying, Rex runs the platform-prerequisites
  pre-flight** (the `sdlc-check-platform-prerequisites` skill, guardrail G-7): it validates the
  three principals (operator / pipeline identity / workload identity) and **whether the pipeline
  identity can actually assign the workload RBAC it needs** — the main source of mid-deploy `403`
  failures. Deploy is gated on `docs/ops/platform-prerequisites-{env}.md` = `gate_status: go`.

### 1.7 Observability baseline

Every deployed service MUST have:

| Signal | Minimum | Tool |
|--------|---------|------|
| **Logs** | Structured logs shipped to a central store | Provider log service or ELK/Grafana Loki |
| **Metrics** | CPU, memory, request count, error rate, latency p50/p95/p99 | Provider metrics or Prometheus |
| **Alerts** | Error rate > 5%, latency p99 > SLO, health probe failure | Provider alerting or PagerDuty/OpsGenie |
| **Dashboards** | At least one per service | Grafana / provider portal |

Rex verifies the observability baseline exists before approving a prod release.

---

## 2. Azure

> Current primary cloud provider. All Azure-specific patterns live here.

### 2.1 Bicep standards

#### Module structure

```
infra/
├── aca/                                  # or aks/ or functions/ — one per compute model
│   ├── main.bicep                        # Orchestration — calls modules
│   ├── modules/
│   │   ├── container-app.bicep           # Individual ACA app
│   │   ├── container-app-environment.bicep
│   │   ├── container-registry.bicep
│   │   ├── key-vault.bicep
│   │   ├── log-analytics.bicep
│   │   ├── managed-identity.bicep
│   │   ├── networking.bicep              # VNet, subnets, NSGs
│   │   └── monitoring.bicep              # App Insights, alerts
│   ├── parameters/
│   │   ├── dev.bicepparam                # Dev param file
│   │   ├── staging.bicepparam            # Staging param file
│   │   └── prod.bicepparam              # Prod param file
│   └── bicepconfig.json                  # Linter rules (see §2.1.2)
```

#### Naming & style rules

| Rule | Example | Why |
|------|---------|-----|
| Module files = one resource type each | `container-app.bicep`, NOT `resources.bicep` | Reusability, clear blast radius |
| Parameters use `camelCase` | `containerAppName`, `skuTier` | Bicep convention |
| Outputs use `camelCase` | `containerAppFqdn` | Consistency |
| `@description()` decorator on every parameter | `@description('Name of the Container App')` | Self-documenting, shows in portal |
| `@allowed()` for constrained values | `@allowed(['dev', 'staging', 'prod'])` | Fail fast on invalid input |
| `@minLength()` / `@maxLength()` / `@minValue()` / `@maxValue()` for bounds | `@minValue(1) @maxValue(10)` | Prevent misconfiguration |
| No inline resource definitions longer than 20 lines | Extract to a module | Readability |
| Use `existing` keyword for references | `resource kv 'Microsoft.KeyVault/vaults@2023-07-01' existing = { name: kvName }` | No accidental re-creation |

#### Linter configuration (`bicepconfig.json`)

Every project SHOULD include a `bicepconfig.json` at the infra root. Minimum
recommended rules:

```json
{
  "analyzers": {
    "core": {
      "rules": {
        "no-hardcoded-env-urls": { "level": "error" },
        "no-unused-params":      { "level": "error" },
        "no-unused-vars":        { "level": "error" },
        "prefer-interpolation":  { "level": "warning" },
        "secure-parameter-default": { "level": "error" },
        "use-recent-api-versions":  { "level": "warning" },
        "explicit-values-for-loc-params": { "level": "warning" }
      }
    }
  }
}
```

### 2.2 Bicep validation gate

This is the concrete implementation of the cloud-agnostic validation ladder
(§1.2) for Azure Bicep.

#### V1 — Syntax check (local, every IaC change)

```bash
az bicep build --file infra/aca/main.bicep
```

Compiles Bicep to ARM JSON. If syntax is invalid, the command fails and prints
line-level errors. **This MUST pass before any commit touching `.bicep` files.**

Rex guardrail: BEFORE committing any `.bicep` change, run `az bicep build` on
every modified `.bicep` file. If it fails → stop, show the error, help fix it.

#### V2 — Lint (local or CI)

```bash
az bicep lint --file infra/aca/main.bicep
```

Catches style violations and common mistakes beyond syntax. Warnings are
non-blocking but Rex flags them and suggests fixes.

#### V3 — Parameter validate (before deployment, user reviews output)

```bash
az deployment group validate \
  --resource-group <your-rg> \
  --template-file infra/aca/main.bicep \
  --parameters @infra/aca/parameters/dev.bicepparam
```

Validates the template + parameter file against Azure resource-provider schemas.
**Hard block** — deployment cannot proceed if this fails. The user MUST see the
output (success or failure).

> **Rex guardrail:** BEFORE any `az deployment group create` or `what-if`,
> Rex MUST first run `validate`. If validate fails → stop and show the errors.
> Never skip validation, even on "minor" parameter changes.

#### V4 — What-if preview (before deployment, user approves)

```bash
az deployment group what-if \
  --resource-group <your-rg> \
  --template-file infra/aca/main.bicep \
  --parameters @infra/aca/parameters/dev.bicepparam
```

Shows what Azure will create, modify, or destroy — without applying anything.
Rex presents the output to the user and waits for explicit approval before
proceeding to actual deployment.

> **Rex guardrail:** BEFORE any `az deployment group create`, show the `what-if`
> output. The user must explicitly say "proceed" or "deploy". Rex never
> auto-deploys based on a clean what-if.

#### Validation flow summary

```
.bicep file changed
  │
  ├─ V1: az bicep build ──→ FAIL? → fix syntax → retry
  │                          PASS ↓
  ├─ V2: az bicep lint ───→ warnings? → Rex flags, suggests fixes
  │                          clean ↓
  ├─ V3: az deployment group validate ──→ FAIL? → fix params/template → retry
  │                                        PASS ↓
  ├─ V4: az deployment group what-if ──→ show to user
  │                                       user says "proceed" ↓
  └─ az deployment group create ──→ deploy
```

### 2.3 Container Apps / AKS / Functions patterns

| Compute model | When to use | Key Bicep modules |
|---------------|-------------|-------------------|
| **Azure Container Apps (ACA)** | Microservices, APIs, background workers, event-driven | `container-app.bicep`, `container-app-environment.bicep`, `container-registry.bicep` |
| **Azure Kubernetes Service (AKS)** | Complex orchestration, custom networking, multi-tenant workloads | `aks-cluster.bicep`, `node-pool.bicep`, `ingress.bicep` |
| **Azure Functions** | Event-driven, short-lived, serverless-first | `function-app.bicep`, `app-service-plan.bicep`, `storage-account.bicep` |

The project declares its compute model in `agent.md §12.9`. Rex uses this to
load the right module patterns and validation commands.

### 2.4 Where the ladder runs — with the change and the apply, not in the CI gates

IaC changes rarely — a new resource, a scaling or network change, a new environment, an API-version
bump — so the ladder runs **when IaC changes and before it is applied**, not on every pull request. The
shipped gate templates (G1 / G2 / G3) contain **no IaC steps, by design**.

| Step | Where it runs | Who |
|---|---|---|
| **V1** syntax · **V2** lint | Locally, whenever an IaC file changes — before it is committed (Rex guardrail **G-5**) | Rex with the developer |
| **V3** validate · **V4** what-if | In the project's **deploy step**, immediately before every apply — the dev deploy and every promotion (test / staging / prod) | The project's deploy pipeline (project-owned); Rex wires it during the platform pre-flight once `agent.md §12.14 deploy_readiness` is `ready` |

- **V3 hard-blocks the apply** — no `az deployment group create` / `terraform apply` /
  `cloudformation deploy` runs on a template that fails it. It needs cloud credentials and the real
  per-environment parameters, which is why it lives in the deploy step and not in a shared template.
- **V4 is published as a pipeline artefact** (`deploy-what-if-<env>` / `promote-what-if-<env>`) so the
  ADO Environment approver reads the diff — especially any resource **deleted or recreated** — before
  approving. It is never auto-applied.
- **An IaC edit made without Rex** gets no pull-request check: a syntax error then surfaces at V3 in the
  deploy step. That is before anything is applied, so it costs a failed deploy run, never a damaged
  environment.
- **Security is not in V1–V4.** They prove the code deploys, not that it is safe (a public storage
  account or an open SSH rule passes all four). The pack's security step is **Trivy `config`** in
  G3-Static — root parameter `enableIacScan: true`, on every PR. **Advisory in v1.39.3**: it lists
  misconfigurations (Bicep compiled to ARM first) and never blocks. Rex turns it on when the repo has IaC.
- **If IaC changes often in your project** and you want pull-request feedback, add a *project-side*,
  path-filtered job (`paths: include: [ infra/** ]`) that runs V1. Keep it out of the shared gate
  templates.

**Bicep parameter files (`*.bicepparam`) are NOT validated standalone by
`az bicep build-params`** when the template has required
parameters that the bicepparam intentionally omits (e.g. image tags
supplied by `--parameters apiImageTag=$(imageTag)` at deploy time).
That standalone validation is correct to fail (`BCP258`) — it is the
trap-closing behaviour for git-SHA-only image tagging (§5.3).
Validate parameter files in the deploy command, not in isolation.

### 2.5 Project vs framework boundary

Framework files under `framework/**` are governed by the SDLC framework
version (`framework/VERSION`). Projects **MUST NOT** customize them — every
framework upgrade may overwrite local edits.

Project-specific wiring (variable group references, branch restrictions,
parameter overrides, environment-specific stage names) lives under the
project root, typically `pipelines/<gate>.yml`. The project file consumes
the framework template via `- template: framework/pipelines/<gate>.yml`
**only when the framework template's parameter surface is sufficient**.

When the project needs additional wiring (e.g. a stage-scoped `- group:`
declaration, a branch condition, or a stage rename), the project owns
its own overlay and imports framework **scripts**
(`framework/pipelines/scripts/*.py`) directly inside that overlay.

> **Almost every referenced script now ships** as a runnable reference implementation:
> the G2 scripts plus the G1/G3 gate adapters (`preflight.py`, `flake-check.py`,
> `sast-gate.py`, `license-gate.py`, `zap-gate.py`, `spec-trace.py`, `release-note.py`,
> `g3-post-comments.py`, `seed-baseline.py`, `waiver-check.py`, and both secret adapters
> — `ado-advanced-security-check.py` + `gitleaks-gate.py`). **Only `smoke-test.py` stays
> project-owned** (it needs the app's own routes); Rex scaffolds it from its I/O contract
> as an enabler Task (`agent.md §2`). `preflight.py` fails the run up front if any
> referenced script or required variable is missing. See
> `framework/pipelines/scripts/README.md`.

**The framework template's parameter surface IS the contract** between
framework and project. A breaking change to that surface (renaming or
removing a parameter, hardcoding a value that was previously a
parameter) requires:

1. A framework **MAJOR** version bump (`framework/VERSION`).
2. A migration note in the pack's `CHANGELOG.md` and `RELEASE-NOTES.md` (shipped to projects
   as `framework/RELEASE-NOTES.md`) listing the parameter surface diff.
3. The framework upgrade PR running `az pipelines validate --file
   <each consuming pipeline>` against every project that imports the
   changed template, with the validation output attached as a PR
   artefact.

When a project replaces a framework template invocation with a
project-owned overlay (e.g. because the framework surface is regressing
too often), the project records the rationale in the consuming spec's
`spec_sync_log` and adds a structural test that pins the contract
(e.g. "root pipeline must NOT import `framework/pipelines/<gate>.yml`
directly").

**Anti-pattern:** customizing `framework/pipelines/azure-pipelines.g3.yml`
for project-specific wiring. Every framework upgrade overwrites the
customization.

**Pattern:** writing `pipelines/g3-compliance.yml` (project-owned),
invoking `framework/pipelines/scripts/sast-gate.py` etc. inside it.

---

## 3. AWS (Future)

> Placeholder for AWS-specific infrastructure patterns. When a project uses AWS,
> add the concrete implementation here following the same structure as §2.

### 3.1 CloudFormation / CDK standards

_To be defined per project._

### 3.2 CloudFormation validation gate

| Step | Command | Notes |
|------|---------|-------|
| V1 — Syntax | `aws cloudformation validate-template --template-body file://template.yaml` | |
| V2 — Lint | `cfn-lint template.yaml` | Requires cfn-lint installed |
| V3 — Validate | `aws cloudformation deploy --no-execute-changeset ...` | Dry run |
| V4 — What-if | Review the changeset in console or CLI | |

### 3.3 ECS / EKS / Lambda patterns

_To be defined per project._

---

## 4. GCP (Future)

> Placeholder for GCP-specific infrastructure patterns.

### 4.1 Terraform / Deployment Manager standards

_To be defined per project._

### 4.2 Terraform validation gate

| Step | Command | Notes |
|------|---------|-------|
| V1 — Syntax | `terraform validate` | |
| V2 — Lint | `tflint` | Requires tflint installed |
| V3 — Validate | `terraform plan` | Dry run |
| V4 — What-if | Review the plan output | |

### 4.3 Cloud Run / GKE / Cloud Functions patterns

_To be defined per project._

---

## 5. Docker & Container Standards

These apply across all cloud providers.

### 5.1 Dockerfile conventions

| Rule | Why |
|------|-----|
| Multi-stage builds (build stage + runtime stage) | Smaller images, no build tools in prod |
| Pin base image with digest or exact tag (NOT `latest`) | Reproducible builds |
| Non-root user in runtime stage | Security |
| `.dockerignore` excludes `.git/`, `node_modules/`, `__pycache__/`, `*.md`, test files | Smaller context, faster builds |
| `HEALTHCHECK` instruction or orchestrator-level health probe | Readiness/liveness |
| Labels: `org.opencontainers.image.source`, `org.opencontainers.image.version` | Traceability |

### 5.2 Container security

- Scan images with Trivy, Grype, or Azure Defender before pushing to registry. **Implemented** by the G3 deploy tier: Grype runs on the local image between build and push (`container-gate.py`, mode set by `containerScanMode`). Set it to `not-applicable` only if a platform control does this, and record which one in `agent.md §12`.
- No secrets baked into images — use environment variables or mounted secrets.
- Base image update policy: patch monthly, critical CVEs within 48 hours.

### 5.3 Registry conventions

- One registry per environment (or namespace separation).
- Tag strategy: `{service}:{git-sha-short}` for CI, `{service}:{semver}` for
  releases. Never push `latest` to staging or prod.
- Retention policy: keep last 30 tags per repo, auto-delete untagged manifests
  after 7 days.

---

## 6. Project Extensions

Teams can extend these guidelines for their specific needs:

1. **Add a cloud-specific section**: if the project uses a provider not covered
   here, add a new `§N` section following the same structure (standards →
   validation gate → compute patterns → CI integration).

2. **Override defaults**: if a project needs different naming conventions,
   tagging rules, or linter configs, document the override in `agent.md §12.9`
   with a brief rationale. Rex reads §12.9 first and treats project overrides
   as authoritative. This is a case where the base *invites* a project override
   (§12.9); it does not contradict the base — see `agent.md §2` (Precedence &
   inheritance) for the single ordering rule (a lower layer may extend/narrow,
   never weaken a non-negotiable or security rule).

3. **Add custom validation steps**: additional validation commands (e.g.,
   Checkov, Terrascan, OPA policies) can be added to the validation ladder
   between V2 and V3. Document them here with the same table format.

4. **Extend the CI gates**: if the project adds IaC-specific checks to G1/G2/G3
   beyond what's in this guideline, document the additions in
   `framework/pipelines/README.md` and reference them from here.

---

## Quick reference — Bicep validation commands

```bash
# V1: Syntax (every .bicep change)
az bicep build --file infra/aca/main.bicep

# V2: Lint (pre-commit or PR)
az bicep lint --file infra/aca/main.bicep

# V3: Parameter validate (before deploy)
az deployment group validate \
  --resource-group myapp-dev-rg \
  --template-file infra/aca/main.bicep \
  --parameters @infra/aca/parameters/dev.bicepparam

# V4: What-if preview (before deploy, show to user)
az deployment group what-if \
  --resource-group myapp-dev-rg \
  --template-file infra/aca/main.bicep \
  --parameters @infra/aca/parameters/dev.bicepparam
```
