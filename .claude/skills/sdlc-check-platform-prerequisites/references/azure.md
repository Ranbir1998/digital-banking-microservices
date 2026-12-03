# sdlc-check-platform-prerequisites — reference: Platform profile — Azure (ADO)

> Cloud specifics for the `sdlc-check-platform-prerequisites` skill. Loaded when `agent.md §12.14` →
> Cloud provider = `azure`. The skeleton owns the workflow; this profile owns the Azure/ADO facts.
> Status: **populated** (primary cloud today).

## Resources to account for

| Resource | Purpose | Discovery target |
|---|---|---|
| Resource group(s) | deploy scope | `az group show` |
| Azure Container Registry (ACR) | image store | `az acr show` |
| Key Vault | secrets | `az keyvault show` + secret names |
| Container Apps Environment (CAE) / ACA | runtime | `az containerapp env show` |
| Log Analytics workspace + App Insights | observability | `az monitor` |
| Workload managed identities | runtime ACR pull + KV secret refs | `az identity list` |

## IAM model

- Azure **RBAC role assignments**. Workload MIs need `AcrPull` on the ACR and `Key Vault Secrets
  User` on the KV.
- **Pipeline identity** (ADO service connection's SP): `Contributor` on the deploy RG + `AcrPush`
  on the ACR. **Not** `User Access Administrator` unless the procurement channel allows it.
- The can-I-create check that matters most: **can the pipeline SP assign role assignments?**
  (`Microsoft.Authorization/roleAssignments/write`). If not → workload RBAC must be done by
  platform/CDM or a bootstrap Bicep; app Bicep must **not** contain `roleAssignments`.

## Procurement / permission axis — Global CIO vs Cloud Optimizer

This Accenture-subscription axis drives **who can create role assignments** — the main source of
G3 `403 / roleAssignments/write` failures.

| Channel | Posture | Workload RBAC (AcrPull, KV Secrets User on MIs) | Pipeline SP |
|---|---|---|---|
| **Global CIO** | Strict — assume pipeline SP **cannot** assign roles. Block T-x/G3 if workload RBAC incomplete. | Platform/CDM or a bootstrap Bicep. App Bicep has **no** `roleAssignments`. | Contributor on deploy RG + AcrPush on ACR only. |
| **Cloud Optimizer & M** | More self-serve. May grant operator/pipeline UAA on ACR/KV for one-time RBAC. | Rex / provisioning scripts / app Bicep (if SP has rights). | Often Owner/UAA on RG. |

**Unknown channel → treat as Global CIO** (nothing unsafe assumed).

## CI identity

- ADO **service connection**. The `serviceConnection:` in the pipeline YAML must match the ADO
  connection name exactly (Phase 0b.5). Mismatch = blocker.

## Discovery (read-only)

- `scripts/platform/discover-azure.ps1` — subscription, RG, ACR, KV (+ secret names), CAE, LAW,
  App Insights, workload MIs, RBAC, and the can-I-create / can-I-assign checks.
- `scripts/platform/discover-ado.ps1` — pipeline YAML service-connection + variable-group names;
  optional `az devops` queries.

## Runtime prerequisites (Phase 0a)

Before running `discover-*.ps1`: `pwsh` 7+ (or Windows PowerShell 5.1) **and** `az` logged in
(`az account show`). Install if missing — never edit the scripts to work around a gap (G-8).

## Network reachability (G-9) — fixed-egress pool for locked-down endpoints

When a gate calls a locked-down endpoint (Azure OpenAI, Key Vault, staging ingress), a
Microsoft-hosted agent's egress IP can't be allowlisted in practice. **Two lockdown shapes need
different fixes** (this is the §4b distinction in the gate doc):

- **`ipRules` allowlist** (`publicNetworkAccess: Enabled` + firewall) → allowlist a **stable egress IP**.
- **`publicNetworkAccess: Disabled`** → allowlisting achieves nothing; you need a **private endpoint**
  and a pool with line of sight into the VNet.

**Pool taxonomy:** Microsoft-**hosted** (rotating egress, not allowlistable) vs a **fixed-egress**
option — a **self-hosted** agent, or a **Managed DevOps Pool** whose subnet egresses through a NAT
gateway / firewall with a stable IP. The Managed DevOps Pool is the managed fixed-egress path — set it
as the pipeline's `staticEgressPool`.

**Managed DevOps Pool gotchas (the parts you can't infer — this is why the next team loses days):**
- The pool **must attach to a DevCenter *project*** — it's a child of a DevCenter/project, not free-standing.
- **Register the resource providers first** (`Microsoft.DevOpsInfrastructure`, `Microsoft.DevCenter`); a
  missing registration fails pool creation with an unhelpful error.
- The pool and the target **VNet must be in the same region**.
- The pool's subnet needs **service delegation** to `Microsoft.DevOpsInfrastructure/pools`. Getting it
  wrong yields **`SubnetMissingRequiredDelegation`**; trying to change a subnet already in use yields
  **`InUseSubnetCannotBeUpdatedWithServiceAssociationLinks`** (detach/recreate — you can't edit in place).
- The **`DevOpsInfrastructure`** service principal needs **Reader** + **Network Contributor** on the VNet/subnet.
- These pieces commonly **span multiple resource groups** (pool, DevCenter, VNet) — expect cross-RG RBAC.

**Read-only checks** (verify against current API — Managed DevOps Pools is still evolving):

```
az provider show -n Microsoft.DevOpsInfrastructure --query registrationState -o tsv
az provider show -n Microsoft.DevCenter            --query registrationState -o tsv
# pool listing is advisory — see scripts/platform/discover-ado.ps1 (Agent pool inventory)
```

Keep project-agnostic — **no tenant, subscription, resource, or IP values here**; those live in the
per-environment gate doc (§4b) and `agent.md §12.14`.

## LLM models (optional — Azure OpenAI)

When `agent.md §12.14 uses_llm: true`, also read the available/deployed models:
- `az cognitiveservices account list -o table` — find Azure OpenAI accounts.
- `az cognitiveservices account deployment list -n <account> -g <rg> -o table` — deployed model,
  version, SKU/capacity.
Record them in the gate doc so the agentic design targets a model that actually exists/is deployed
here. Skip entirely for non-LLM projects.

## Greenfield vs brownfield notes (Azure)

- **Greenfield**: expect a project-owned RG; foundation Bicep creates ACR/KV/CAE/LAW/App Insights.
  Validate the operator has `resourceGroups/write` (or the RG already exists).
- **Brownfield shared platform RG**: **skip foundation Bicep** — never run it against a shared RG.
  Record existing ACR/KV/CAE IDs into the gate doc + `*.bicepparam`. Scope CDM requests to the
  resource (ACR name, KV name), not the subscription.

## Project-specifics live in the filled template

Task numbering (T-x), ticket process (CDM), shared-pod resource IDs, and secret-naming conventions
are **project** facts — they belong in `docs/ops/platform-prerequisites-{env}.md`, not here.
