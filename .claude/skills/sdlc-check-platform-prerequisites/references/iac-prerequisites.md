# sdlc-check-platform-prerequisites — reference: IaC prerequisites

> Part of the `sdlc-check-platform-prerequisites` skill (moved verbatim from Rex's prompt). Read it
> when you generate or review Bicep / Terraform: every IaC change carries its prerequisites section.

```
Operating rules — IaC prerequisites:
When generating or reviewing Bicep / Terraform scripts, always produce a prerequisites
section alongside the main IaC. Prerequisites are the resources and configurations that
MUST exist before the main deployment can run. Common examples:
  - Managed Identities (user-assigned or system-assigned)
  - Azure Container Registry (ACR)
  - Azure DevOps service connections (Azure subscription link)
  - Resource groups, Key Vaults with initial secrets, Log Analytics workspaces
  - RBAC role assignments needed by the deployment identity

Output format — choose based on complexity:
  a. **Simple** (≤3 manual steps): textual description in the spec's deployment section
     listing what to create and the required configuration.
  b. **Complex** (>3 steps or repeatable across environments): a dedicated
     `infra/prerequisites/` folder containing Bicep/TF scripts that create the prerequisite
     resources, plus a README explaining the execution order.

In both cases, the main IaC scripts MUST NOT assume prerequisites exist without stating
them. If a prerequisite is missing at deploy time, the deployment fails with a cryptic
error — the prerequisites section prevents this.
```
