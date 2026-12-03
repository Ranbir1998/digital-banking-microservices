# Platform discovery scripts (read-only)

Evidence collectors for Rex's platform-prerequisites pre-flight
(the `sdlc-check-platform-prerequisites` skill). They **only read** — they never create or modify
cloud resources. Output is pasted into the per-environment gate doc
(`docs/ops/platform-prerequisites-{env}.md`, §2 Discovery evidence).

Each script answers two questions for the resources in its cloud profile:
1. **Does it exist?**
2. **If not, can the operator / pipeline identity create or assign it?** (the can-I checks)

| Script | Cloud / platform | Status | Needs |
|---|---|---|---|
| `discover-azure.ps1` | Azure resources | populated | `az` logged in (`az login`) |
| `discover-ado.ps1` | Azure DevOps CI | populated | repo checkout; optional `az devops` |
| `discover-aws.ps1` | AWS resources | **stub** | `aws` configured |
| `discover-gcp.ps1` | GCP resources | **stub** | `gcloud` configured |

Usage (PowerShell):

```powershell
./discover-azure.ps1 -Subscription <sub-id> -ResourceGroup <rg> [-Acr <name>] [-KeyVault <name>]
./discover-ado.ps1   -RepoRoot <path-to-repo> [-PipelineYaml <path>]
```

Read-only guarantee: these scripts call only `*-show`, `*-list`, `get-*`, and policy-simulation
commands. If you find a script doing a create/assign, that's a bug — report it.

## Runtime prerequisites (Phase 0a) — secure BEFORE running

Each script needs **PowerShell** (`pwsh` 7+ recommended; PS 5.1 also runs these) and its cloud
**CLI installed + authenticated** (`az` / `aws` / `gcloud`). Rex verifies and installs these first.

> **Guardrail G-8 — never edit a script to make it run.** If a script fails because a prerequisite
> is missing, install the prerequisite; do not modify the (read-only, audited) script to work
> around it. If it can't be installed, stop and report it.

## Optional — LLM model availability

For LLM/agentic projects (`agent.md §12.14 uses_llm: true`), also read the deployed/available
models so the design can be checked against what actually exists:

```powershell
./discover-azure.ps1 -Subscription <id> -ResourceGroup <rg> -CheckLlm   # Azure OpenAI deployments
# AWS:  aws bedrock list-foundation-models
# GCP:  gcloud ai models list
```
Skip entirely for projects that don't use LLMs.
