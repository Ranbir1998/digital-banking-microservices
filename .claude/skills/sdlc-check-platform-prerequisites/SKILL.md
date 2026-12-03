---
name: sdlc-check-platform-prerequisites
description: >-
  Platform pre-flight and go/no-go gate: discovery, gap matrix, gate doc, CI baseline. Use before
  writing IaC or pipeline files, provisioning, deploying or switching G3-Deploy on, or when the team
  is ready to deploy.
license: Proprietary — see framework/NOTICE.md
metadata:
  type: task
  buddies: "rex"
  phase: "05"
  source: sdlc-pack
  version: "1.40.0"
---

# sdlc-check-platform-prerequisites — Platform pre-flight and go/no-go gate

> Rex's **pre-flight** workflow: before generating IaC / pipeline files or running any
> provisioning or deploy, confirm that the resources, identities and permissions the deployment
> needs are actually in place — or known to be missing — and **gate** on the result.
>
> Cloud-agnostic skeleton. The cloud-specific resources, IAM model, procurement axis and discovery
> commands live in a **profile**: [references/azure.md](references/azure.md),
> [references/aws.md](references/aws.md), [references/gcp.md](references/gcp.md). Rex reads only the
> profile named in `agent.md §12.14` (Platform prerequisites → Cloud provider).
>
> Origin: generalised from the `feature/framework-platform-prerequisites` work (US-19197).

## Rules that always apply

- Read `deploy_readiness` (`agent.md §12.14`) first. `not_ready` / `not_applicable` → CI track only: no cloud discovery, no cloud gate doc, never `blocked` for unprovisioned resources; `ready` only when the team says so.
- Never write deploy IaC, provision, deploy or switch G3-Deploy on without `docs/ops/platform-prerequisites-<env>.md` at `gate_status: go` — and never claim "pre-flight passed" without it.
- Discovery is read-only. Never edit a discovery script to make it run: fix the environment, or stop and say what is missing.
- Validate permissions and reachability, not just existence; a 403 / timeout is "could not run", never a pass.
- Never report the CI baseline done until the pipeline object exists, a run is green and a Build Validation branch policy makes the gates required.

## Workflow

Follow these steps in order; each ends with **NEXT**. "Load `<skill>`" = the Skill tool in Claude Code,
or open `.claude/skills/<skill>/SKILL.md` in Copilot / Cursor; skip a load already done for this task.

1. **Readiness.** Load `sdlc-prepare-deliverable` and run its "Order — before every deliverable" for
   this pre-flight (its Rex enablement row, an existing gate doc for the environment, the effort
   estimate, a 2–4 line confirmation). `deploy_readiness` not `ready` ("Scope"): a route, not a blocker.
   **NEXT:** step 2.
2. **DevOps guide.** Load `sdlc-devops-guide` — read its index, then only the topics the pre-flight
   touches (least-privilege IAM, secret management; for Phase 1, the cloud's section and IaC gate).
   **NEXT:** step 3 (CI track only: step 6).
3. **Discover (cloud track).** Read only the cloud profile ("Reading path / artefacts"). Then
   "Runtime prerequisites — secure them BEFORE discovery (Phase 0a)", then the read-only discovery
   per "Validate permissions, not just existence — and reachability" (LLM: "LLM model availability").
   **NEXT:** step 4.
4. **Gate doc (cloud track).** Classify each item ("Gap matrix & gate doc"; "The three principals")
   and write `docs/ops/platform-prerequisites-<env>.md` — see "Greenfield vs brownfield" and, for a
   higher environment, "Environments as deltas".
   **NEXT:** step 5.
5. **Scaffold and provision (cloud track).** "The pattern" Phases 1–2 at `gate_status: go`; at
   `blocked`, only the progress "Rex operating rules" allows, plus the scoped request. IaC you write
   or review: read `references/iac-prerequisites.md` now.
   **NEXT:** step 6.
6. **CI baseline (both tracks).** "CI baseline (Phase 3) — the four mandatory steps", all four.
   **NEXT:** step 7 (CI track only, or not at `go`: step 8).
7. **G3-Deploy (cloud track at `go`).** "The guard and switching G3-Deploy on": read
   `references/g3-deploy.md` and do its steps before `runG3Deploy: true`.
   **NEXT:** step 8.
8. **Hand over.** Report the gap matrix, the `gate_status` and the four CI-baseline steps. After the
   user approves: load `sdlc-sync-artifacts` and follow it (commit + push); sub-agent: return the file
   path and the open questions instead.
   **NEXT:** done — end with a next-step suggestion to the user.

## Why this exists

Deploys fail at the most expensive moment — mid-deployment — on things that should have been known
first: a service-connection name that doesn't match, missing workload identities, RBAC the pipeline
identity isn't allowed to create, greenfield-vs-brownfield confusion, env/CORS drift. Rex must not
jump straight to provisioning scripts and the deploy pipeline assuming permissions and inventory
already exist.

**The rule: discover → document → go/no-go → then execute. Never deploy on hope.**

## Scope — three paths, set by `agent.md §12.14 deploy_readiness`

The pre-flight has two tracks. The **CI track** (ADO: `discover-ado.ps1`, the CI baseline in Phase 3,
service connections, branch policy) always runs — every project needs gates that actually run and
block. The **cloud track** (Phase 0a cloud CLI, 0b cloud discovery, 0b.6 reachability of deploy
endpoints, 0c gate doc) runs **only when there is something to deploy to**:

| `deploy_readiness` | Who | Setup did | Rex's pre-flight |
|---|---|---|---|
| `ready` | Brownfield: already deployed (CD or manual), or resources already provided | Asked the §12.14 platform fields; G3-Deploy **on** | **Cloud + CI**, in Rex's first session — on brownfield **after** the assessment, not part of it — **verifying** setup's answers by discovery. |
| `not_ready` | Every greenfield; brownfield that is not ready yet | Nothing — fields `<unset>`, G3-Deploy off | **CI track only.** No cloud discovery, no gate doc yet. When the team says it is ready: ask the §12.14 fields, set `deploy_readiness: ready`, then run the cloud track and offer G3-Deploy. |
| `not_applicable` | Brownfield that does not deploy through the framework | Nothing — fields `<unset>`, G3-Deploy off | **CI track only — permanently.** No cloud checks in the assessment or later, and Rex does not keep offering G3-Deploy; only the team changing the value reopens it. |

"Not ready yet" and "not deploying through this pipeline" are different states on purpose: the first
is an open item Rex revisits, the second is a decision Rex respects. Without the distinction Rex either
nags a team that has opted out, or silently drops the deploy tier for one that will need it.

## The pattern (cloud-agnostic)

```
Phase 0   Intake      Read the §12.14 platform config + cloud profile. Confirm the axes
                      (cloud, model, procurement/permission channel, ownership, CI identity,
                      environment). Unknown → assume the strictest safe path.
Phase 0a  Runtime     SECURE THE RUNTIME BEFORE running any discovery/automation script:
          prereqs     verify PowerShell (pwsh 7+ recommended) + the cloud CLI (az/aws/gcloud)
                      installed AND authenticated. Install/guide install if missing.
                      NEVER edit a discovery script to make it run — fix the environment. (G-8)
Phase 0b  Discovery   Run the read-only discovery script for the cloud + CI platform. Validate
                      PERMISSIONS, not just existence (see below). Paste evidence into the doc.
                      OPTIONAL (LLM/agentic projects only): also read available model deployments
                      (Azure OpenAI / AWS Bedrock / GCP Vertex) — see "LLM model availability".
Phase 0b.5 CI match   The pipeline's CI identity / service-connection name must match what the
                      CI platform actually has. Mismatch = blocker.
Phase 0b.6 Reachability  Validate the CI agent can REACH each deny-by-default endpoint it must call
                      (secret store, staging ingress, package/registry mirrors, scanner sources). A
                      hosted agent in a deny-by-default tenant is Unreachable (G-9). Unreachable = blocker.
Phase 0c  Go/no-go    Build the gap matrix (Found / Missing / Wrong-scope / Blocked / Unreachable) and
                      set gate_status: go | blocked. Write docs/ops/platform-prerequisites-{env}.md.
─────────── gate ───────────  (a guard refuses the steps below unless gate_status: go)
Phase 1   Scaffold    Generate/confirm IaC + pipeline files for this profile + ingress shape.
Phase 2   Provision   Run the project's provisioning tasks (operator) for any Missing-but-creatable.
Phase 3   CI baseline Copy the reference root pipeline; wire G1+G2+G3; CREATE the ADO pipeline
                      object from the YAML + confirm one run; set the branch policy so gates are
                      REQUIRED. See "CI baseline — the four mandatory steps" below. Not optional,
                      not deferrable — a committed YAML with no pipeline object runs nothing.
Phase 4   Deploy      The deploy pipeline runs (e.g. G3 on merge).
Phase 5   Follow-up   Real secrets, FQDNs, health checks, spec sync.
```

Per environment: repeat Phases 0–0c. See "Environments as deltas" below.

## CI baseline (Phase 3) — the four mandatory steps

The most common brownfield failure is believing the gates are on when they aren't. Committing a
pipeline YAML, or importing the stage templates, does **not** make anything run or block. Rex confirms
all four of these before reporting the CI baseline done — and never marks it done while any is open:

1. **Root pipeline in place.** Copy `framework/pipelines/azure-pipelines.root.yml` → repo root
   `azure-pipelines.yml`; confirm it imports G1 → G2 → G3 and has no project-specific build steps.
   **Apply `docs/ops/gate-config.md`** to it (each active value becomes that parameter's `default:`;
   its pipeline variables go on the ADO pipeline) — see Rex's rules → "Applying gate-config.md" (`framework/agents/rex-devops-buddy.md`; every installed Rex carries them).
   Rex does this; the team never edits the YAML. With `gate_onboarding_mode: true` and no
   `advisory_until` date in `agent.md §12.10`, set the date first (default: today + 60 days — ask the
   Dev Lead to confirm): preflight fails the run without it. Then **record the pipeline path** in
   `agent.md §12.9` (`- Pipeline:` — `azure-pipelines.yml`, or the brownfield repo's own pipeline file).
   Rex fills that line himself: a placeholder there never stops the baseline.
2. **Target branch = the project's default branch** (`agent.md §12.1`), in the `trigger:`/`pr:` blocks.
   Never leave an example value (`development`, etc.) that doesn't match the repo.
3. **ADO pipeline object created + one green run.** `az pipelines create --name "<Project> CI (G1/G2/G3)"
   --repository <repo> --branch <default-branch> --yml-path azure-pipelines.yml --skip-run false`
   (or ADO UI → New pipeline → Existing YAML). **A YAML file alone does nothing until this object exists.**
4. **Branch policy makes the gates required.** "Runs on PR" ≠ "blocks a bad PR". Add a Build Validation
   branch policy on the target branch (Project Settings → Repos → Branch policies → Build Validation →
   this pipeline, Required; or `az repos policy build create`). Without it, PRs merge on red gates.

Gate trigger mechanism (the exact ADO wiring behind `agent.md §2`): **G1 and G2** run on the PR via the
**build-validation branch policy** (step 4) — that is what enforces them, not the `pr:` trigger alone.
**G3** runs on **merge to the protected branch** (and/or an ADO **Environment approval check** before
deploy). ADO has no native "on PR approval" trigger — do not rely on one.

Gate scripts: G2 **and the G1/G3 gate adapters ship runnable** (`pipelines/scripts/`) — run
`preflight.py`. Only `smoke-test.py` is project-owned (needs the app's routes). A missing script fails
that job on "file not found" by design.

## Validate permissions, not just existence — and reachability

For every resource the config says should exist, discovery answers **three** questions (the third is
the reachability pillar — an endpoint can exist, be permitted, and still be unreachable from CI):

1. **Does it exist?**
2. **If not, is the operator / pipeline identity allowed to create or assign it?**
3. **Can the CI agent actually reach it on the network?**

A *missing-but-creatable* resource and a *missing-and-you-can't-create-it* resource are different
gap classes — only the second blocks the gate. Examples (Azure phrasing; see profile for each cloud):
the resource group exists **or** the operator has `resourceGroups/write` on the subscription; the
pipeline identity will be **able to assign** the workload RBAC it needs (if the subscription blocks
role-assignment writes, flag `blocked` now, not at deploy).

**Reachability (the fourth pillar).** Existence + permission + identity say nothing about whether the
agent can open a connection. In a deny-by-default tenant, a **hosted agent has rotating egress IPs that
can't be allowlisted**, so G3's staging/ZAP/scanner traffic gets a 403 or times out —
with no diagnosis if it's treated as a normal job failure. Flag such endpoints **Unreachable** during
setup (a blocking gap), not later as an obscure red build. The fix is topological (Rex guardrail
**G-9**): a fixed-egress agent (self-hosted or a Managed DevOps Pool behind a NAT gateway) that you
allowlist, a private endpoint, or a job that runs inside the network; mirror scanner rulesets
internally and pin `opengrep --config` to a local copy. Record the choice in `agent.md §12`. Always
distinguish **"could not run" (a 403/timeout) from "failed"** — a reachability error is neither a pass
nor a finding, and must never be swallowed into a green gate.

This applies to **greenfield too**, once it is `deploy_readiness: ready` — an empty environment still
produces a real gap matrix and `gate_status`. "Greenfield" means resources don't exist yet, not "skip
discovery"; what defers the cloud track is `not_ready`, not the project type.

## Runtime prerequisites — secure them BEFORE discovery (Phase 0a)

The discovery scripts only work if their runtime is in place. Before running any of them, Rex
verifies — and installs/guides install where missing:

- **PowerShell** — `pwsh` 7+ recommended (the scripts are `.ps1`). Check `$PSVersionTable`.
  Install if absent (`winget install Microsoft.PowerShell` / `brew install powershell` /
  distro package). Windows PowerShell 5.1 runs the shipped scripts but pwsh 7 is the target.
- **Cloud CLI + auth** — `az` / `aws` / `gcloud` installed **and** logged in (`az account show`,
  `aws sts get-caller-identity`, `gcloud auth list`).

> **HARD RULE (guardrail G-8): never modify a discovery/automation script to make it run.**
> If a script fails because a prerequisite is missing, **fix the environment — install the
> prerequisite — not the script.** Editing the script to work around a missing runtime corrupts a
> read-only, audited artifact and produces unreliable evidence. If you cannot install the
> prerequisite, STOP and tell the user what's missing; do not improvise.

## LLM model availability (optional — LLM / agentic projects only)

When the project uses LLMs (`agent.md §12.14 uses_llm: true`), Rex additionally reads the
**available / deployed models** in the target environment. This is **optional** — skip it entirely
for projects that don't use LLMs. It gives Rex real context for deployment and for sanity-checking
the agentic architecture (does the model the design assumes actually exist / is it deployed here?).

- **Azure** → Azure OpenAI: `az cognitiveservices account list` then
  `az cognitiveservices account deployment list -n <account> -g <rg>` (deployed model + version + capacity).
- **AWS** → Bedrock: `aws bedrock list-foundation-models` (+ `list-inference-profiles`).
- **GCP** → Vertex AI: `gcloud ai models list` / Model Garden availability.

Read-only. Record the models in the gate doc so design/Cody can verify the architecture targets a
model that's actually available in this environment (a common late-stage surprise).

## The three principals (never mix them up)

- **Operator** — interactive login; runs one-time provisioning.
- **Pipeline identity** — the CI service connection / OIDC role; builds, pushes, deploys.
- **Workload identity** — the runtime managed identity / role; pulls images, reads secrets.

Most G3 `403 / role-assignment` failures come from confusing these, or from expecting the pipeline
identity to assign workload RBAC it isn't permitted to assign.

## Gap matrix & gate doc

Discovery output is classified per item:

| Class | Meaning | Effect on gate |
|---|---|---|
| **Found** | Exists and correctly scoped | ok |
| **Missing** | Doesn't exist, but the operator/pipeline identity can create it | ok (provision in Phase 2) |
| **Wrong scope** | Exists but on the wrong resource / wrong scope | needs retarget or IaC fix |
| **Blocked** | Missing AND the identity cannot create/assign it | **blocks** — route to platform/ticket |
| **Unreachable** | Exists and permitted, but the CI **agent cannot reach it** on the network — a deny-by-default endpoint + a hosted agent with rotating egress IPs has no stable IP to allowlist (Rex guardrail **G-9**) | **blocks** — fix the topology (fixed-egress agent / private endpoint / in-network job); record the choice in `§12` |

The filled doc (`docs/ops/platform-prerequisites-{env}.md`, from
`framework/templates/platform-prerequisites.md`) carries an explicit **`gate_status: go | blocked`**.

## Greenfield vs brownfield

Both apply to the **cloud track**, i.e. once `deploy_readiness` is `ready` (see Scope above).

- **Greenfield** — the `§12.14` config (asked by Rex when the team became ready) is the **source of
  truth** for *what* to build. Rex generates the foundation IaC + pipeline and guides the operator through provisioning
  and permission setup. Discovery validates **permissions to create** (above) — it does not assume
  resources pre-exist.
- **Brownfield** — resources/permissions already exist, often in a shared platform RG/account with
  other owners. With `deploy_readiness: ready` Rex runs this in his first session after the brownfield assessment
  (it is not part of the assessment — see the `sdlc-assess-brownfield` skill, Rex's audit). Discovery **proves or overrides** the `§12.14` declarations: record existing IDs,
  **skip foundation creation** (never run greenfield provisioning against a shared platform RG),
  classify gaps, route missing RBAC to **scoped** platform/ticket requests (resource-level, never
  "give us subscription Owner").

## Environments as deltas

Configure **dev first** — it's the **baseline**. Do not require the Dev Lead to define test/prod up
front; early on they rarely know those permissions. When the team stands up a higher environment,
**Rex takes the dev gate doc as the baseline and works the delta**: stricter approvals, different
identities/scopes, separate secrets, prod-only RBAC. It's a **reviewed delta, not a blind copy** —
dev IAM, connections and variable groups are never inherited wholesale. Each environment still gets
its own discovery, gap matrix and `gate_status: go`.

## The guard and switching G3-Deploy on

The guard is **shipped and enforced** — `framework/pipelines/scripts/preflight.py` refuses the
gates/provisioning/deploy unless the environment's gate doc exists, is `go`, and the CI identity matches
(Phase 0b.5); there is no project-side guard to write. What it checks, and the five steps Rex does
**before** setting `runG3Deploy: true` (in order), are in [references/g3-deploy.md](references/g3-deploy.md).
Read it before switching G3-Deploy on, or when preflight fails the build on the gate doc.

## Rex operating rules

- Run this **before** generating IaC/pipeline files and before any provisioning/deploy. It's
  guardrail **G-7** in Rex's built-in operational guardrails (`framework/agents/rex-devops-buddy.md`).
- **Read `deploy_readiness` first** (`agent.md §12.14`; missing — a project set up before v1.39.2 — → `ready` if §12.14 already declares a `cloud_provider` or a `docs/ops/platform-prerequisites-*.md` exists, otherwise `not_ready`; write the inferred value back so the next session doesn't re-infer). `ready` → both
  tracks. `not_ready` / `not_applicable` → the **CI track only**: never run cloud discovery, never
  write a cloud gate doc, never mark the project `blocked` for missing cloud resources.
- Moving `not_ready` → `ready` happens **only when the team says so**: ask the §12.14 platform fields
  (the same intake questions setup asks a ready brownfield) — at most 3 questions at a time, and never
  about what you already found in the repo (a missing Dockerfile is a finding to state, not a
  question) — write them, set `deploy_readiness: ready`,
  then run the cloud track and offer G3-Deploy. Never infer readiness from the repo on your own.
- Load the cloud profile named in `agent.md §12.14`. If the provider is unset while `ready` → ask; if a
  procurement/permission channel is "unknown" → assume the strictest (no self-assign of RBAC).
- Once the cloud track runs, produce the gap matrix and `gate_status` even when everything is missing
  (greenfield).
- On `blocked`: write the doc and produce the scoped platform/ticket request from the template.
  You may still make **allowed** progress while blocked — provision the **Missing-but-creatable**
  items and delegate the rest — but **deploy stays refused and the Phase 1/2 gate does not pass**
  until `gate_status: go`. This is not permission to pass the gate; it only avoids stalling work you
  are cleared to do. `Blocked` and `Unreachable` items must be resolved (or waived) before `go`.
- Every cloud has a **fixed-egress equivalent** for reachability — equivalent in *purpose* (a stable,
  allowlistable egress for CI), though the sub-resources don't map one-to-one across clouds; see each
  profile's reachability section (`references/{azure,aws,gcp}.md`).
- Discovery is **read-only**. Never create or modify resources during discovery.

## Reading path / artefacts

- [references/azure.md](references/azure.md) · [references/aws.md](references/aws.md) · [references/gcp.md](references/gcp.md) — cloud specifics (resources, IAM, procurement, CLI); read only the profile for the `§12.14` cloud provider
- `framework/templates/platform-prerequisites.md` — the per-environment gate doc to fill
- [references/g3-deploy.md](references/g3-deploy.md) — the shipped preflight guard and the steps before switching G3-Deploy on
- [references/iac-prerequisites.md](references/iac-prerequisites.md) — the prerequisites section every IaC change carries
- `framework/scripts/platform/` — read-only discovery scripts per cloud + CI platform
- `agent.md §12.14` — the Dev-Lead-declared platform config (the intake defaults)
