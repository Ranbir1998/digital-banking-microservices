# Platform Prerequisites — `{env}`

> Copy to `docs/ops/platform-prerequisites-{env}.md` and fill one per environment.
> This is the **gate doc**: provisioning/deploy does not run until `gate_status: go`.
> Skeleton: the `sdlc-check-platform-prerequisites` skill · Cloud facts: that skill's matching
> `references/<cloud>.md` (azure / aws / gcp).

```yaml
env: <dev | test | prod>
cloud: <azure | aws | gcp>
baseline_env: <none for dev | dev for higher envs>   # higher envs are a delta from this
gate_status: <go | blocked>          # set at Phase 0c
ci_identity: <service connection / OIDC role / SA name>   # the CI identity discovery VERIFIED (Phase 0b.5)
last_updated: <date> by <handle>

# REQUIRED WHENEVER gate_status IS NOT `go` — a blocked gate must be someone's job, with a date.
blocked_owner: <handle>              # who is clearing it (a person, not a team)
blocked_target_date: <YYYY-MM-DD>    # when it will be resolved
```

> **A blocked gate is a task, not a state.** Left unowned it simply persists — one adoption ran with a
> `blocked` gate for **seven weeks** with no owner and no date, silently holding the whole deploy path.
> `preflight.py` therefore **requires** `blocked_owner` and `blocked_target_date` while the gate is not
> `go`, **warns** once the target date passes, and **fails the build** once it is more than 14 days
> overdue. Move the date deliberately (with a reason in the log below) rather than letting it rot.

> `gate_status` and `ci_identity` are **machine-read** by `preflight.py` (the first pipeline stage): it
> fails the build if this doc is missing for the target env, if `gate_status` is not `go`, or if
> `ci_identity` doesn't match the pipeline's CI identity — so a pipeline can't reach the gates while the
> platform gate is blocked. Keep both accurate.

---

## 1 · Intake (Phase 0 — from agent.md §12.14 + confirmation)

| Axis | Value | Source |
|---|---|---|
| Cloud provider | `<azure/aws/gcp>` | §12.14 |
| Platform model | `<greenfield / brownfield-shared / partial>` | §12.14 |
| Procurement / permission channel | `<e.g. Global CIO / Cloud Optimizer / unknown→strict>` | §12.14 |
| Platform ownership | `<dedicated project RG/account / shared platform>` | §12.14 |
| CI identity / service connection | `<name>` | §12.14 |
| Runtime / ingress | `<e.g. split-host ACA / single-origin / internal>` | confirm |

> Higher environments: record only the **delta** from `baseline_env` (what changes here).

## 2 · Discovery evidence (Phase 0b — read-only)

Paste output from `scripts/platform/discover-<cloud>.ps1` and the CI-side probe.

```
<resource inventory: what exists, IDs/names, scopes>
<permission checks: can the operator create missing resources? can the pipeline identity
 create/assign the workload IAM it needs?>
```

## 3 · CI identity match (Phase 0b.5)

| Pipeline expects | CI platform has | Match? |
|---|---|---|
| `<serviceConnection / role ARN / SA>` | `<actual>` | ✅ / ❌ (blocker) |

## 4 · Gap matrix (Phase 0c)

| # | Item | Found / Missing / Wrong-scope / Blocked / Unreachable | Can the identity create/assign it? | Owner | Action |
|---|---|---|---|---|---|
| 1 | `<resource group / account>` | | | operator / pipeline / platform | |
| 2 | `<image registry>` | | | | |
| 3 | `<secret store + secret names>` | | | | |
| 4 | `<runtime env>` | | | | |
| 5 | `<workload identity + RBAC>` | | | | |
| 6 | `<CI identity scope>` | | | | |

**Any `Blocked` or `Unreachable` row ⇒ `gate_status: blocked`.** Resolve or route (see §6) before re-gating.

## 4b · Reachability (Phase 0b.6 — G-9)

Existence + permission ≠ reachability: a CI job can be authorized and still be unable to open the
connection. **Two dimensions, because they need different fixes** — an IP allowlist fixes a
deny-by-default *allowlist*, and does nothing for a *private-only* endpoint (which needs a private
route / in-network line of sight). Fill one row per outbound endpoint a gate must call.

**A verdict is only meaningful for the exact combination it was measured on.** Each row therefore records
the **endpoint · pool · CI identity · when measured · result** — change any of `pool` / `identity` and the
prior result no longer applies (mark it `unknown` and re-measure). **`unknown` is a distinct result from a
blank/absent row** — blank = never measured; `unknown` = a measurement was attempted but couldn't complete
(a 403/timeout that isn't a clean pass or fail). This is the record `preflight.py` reads and the re-check
loop (v1.35.0) writes.

| Endpoint | Lockdown shape (IP-allowlist / private-only) | Calling job(s) | Pool (hosted / `staticEgressPool`) | CI identity (service connection) | IP allowlisted? | Private route / in-network line of sight? | Verdict (`reachable` / `unreachable` / `unknown`) | Measured (date) | Owner |
|---|---|---|---|---|---|---|---|---|---|
| `<secret store>` | | G1 `secret_scanning` | | | | | | | |
| `<staging ingress>` | | G3 `e2e_tests` · `perf_tests` · `dast_zap` | | | | | | | |

> `container_validation` is **exempt** — its smoke test hits `localhost` inside the job (no outbound path).
> **Any `unreachable` row ⇒ `gate_status: blocked`** (G-9); an `unknown` row also blocks until re-measured
> (a "could not run" is never treated as reachable). Fix the topology (fixed-egress pool + allowlist, a
> private endpoint, or an in-network job), then re-probe and update `Measured`.

## 4c · Keys and accounts the gates need (Phase 0b.7)

Not every prerequisite is a cloud resource. Some gates need an account or an API key that somebody
has to go and request, and a gate whose key is missing does not degrade gracefully — it fails, or
worse, reports nothing. Record each one here **by name, never by value**: the value belongs in the
pipeline's secret store.

| What | Needed by | Free? | Where to get it | Secret variable | Obtained |
|---|---|---|---|---|---|
| ADO PAT | G3 PR comments, ADO Advanced Security | n/a | Azure DevOps → Personal access tokens | `adoPat` | `<yes/no + date>` |
| Container registry service connection | G3 deploy tier only | n/a | Project Settings → Service connections | `dockerRegistryServiceConnection` | `<yes/no + date>` |
| NVD API key | only if the project wires the **optional** OWASP Dependency-Check (JVM/.NET) — the default SCA, osv-scanner, needs no key | yes | <https://nvd.nist.gov/developers/request-an-api-key> | `nvdApiKey` | `<yes/no + date / n/a>` |

No AI key: no LLM call runs in CI.

> **If the project wires Dependency-Check, the NVD key is not optional.** Dependency-Check downloads
> the NVD database before it can analyse anything, and NVD refuses unauthenticated clients. On a
> hosted agent — which starts every run with an empty cache — that is HTTP 403 and an immediate
> failure, every run. It is free, the request form takes a minute, and there is no approval step. Add
> the value as a **secret** pipeline variable named `nvdApiKey` (a variable group shared across the
> org's pipelines is usually simplest).
>
> On a **self-hosted** agent the `--data` cache means the full download happens once rather than
> per run, but the first population still needs the key.

## 5 · Three principals (confirm scopes for THIS env)

| Principal | Identity | Scope it has / needs |
|---|---|---|
| Operator | `<who / how they log in>` | provisioning rights for Missing items |
| Pipeline identity | `<SC / role / SA>` | build, push, deploy on this env |
| Workload identity | `<MI / role / SA>` | runtime image pull + secret read |

## 6 · Blocked items — scoped platform/ticket request

> For each `Blocked` row, request the **minimum** scoped permission — resource-level, never
> subscription/account Owner. For each `Unreachable` row (§4b), the ask is a **network** change
> instead — allowlist the fixed-egress IP on the endpoint, or provision the private route /
> fixed-egress pool. (Project ticket process / format lives with the project.)

```
Environment: {env}
Resource (scope): <exact resource name/ARN/ID>
Permission requested: <e.g. AcrPull for MI <id> on ACR <name>>
Why: <what fails without it>
Requested by / date: <handle / date>
```

## 7 · As-built (post-provision)

Record final IDs, secret names, FQDNs, and the deploy result so the next env/person doesn't
re-discover from scratch.

## 8 · Pre-flight checklist (the gate)

- [ ] Intake axes confirmed (§1)
- [ ] Discovery run, evidence pasted (§2)
- [ ] CI identity matches (§3)
- [ ] Gap matrix complete; no `Blocked` rows (§4)
- [ ] Reachability table complete; no `Unreachable` rows (§4b)
- [ ] Keys and accounts obtained; secret variables set (§4c) — the NVD key only if Dependency-Check is on
- [ ] Three principals' scopes confirmed for this env (§5)
- [ ] `gate_status: go` set

> The shipped guard (`preflight.py`) refuses provisioning/deploy unless this doc exists, `gate_status: go`,
> and the CI identity matches. See the `sdlc-check-platform-prerequisites` skill →
> `references/g3-deploy.md` ("The guard").
