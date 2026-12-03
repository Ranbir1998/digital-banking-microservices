# sdlc-check-platform-prerequisites — reference: Platform profile — AWS

> Cloud specifics for the `sdlc-check-platform-prerequisites` skill. Loaded when `agent.md §12.14` →
> Cloud provider = `aws`. **Status: STUB — discovery is NOT implemented for AWS.** `discover-aws.ps1`
> only prints its arguments and exits, so **all four pre-flight pillars — existence, permission,
> identity AND reachability — are MANUAL** here pending first AWS adoption (not just reachability). The
> skeleton workflow (intake → discovery → gap matrix → go/no-go gate → execute) and the three principals
> apply unchanged; only the facts below are AWS-specific.

## Resources to account for

| Resource | Purpose | Discovery target |
|---|---|---|
| ECR repository | image store | `aws ecr describe-repositories` |
| Secrets Manager / SSM Parameter Store | secrets | `aws secretsmanager` / `aws ssm` |
| ECS / EKS / App Runner | runtime | `aws ecs` / `aws eks` |
| CloudWatch Logs | observability | `aws logs` |
| Workload IAM role (task/pod role) | runtime pull + secret read | `aws iam get-role` |

## IAM model

- IAM **roles + policies**; prefer **OIDC** for the CI identity (GitHub Actions / federated) over
  long-lived keys.
- Workload role needs ECR pull + read on the relevant Secrets Manager/SSM paths.
- The can-I-create check that matters most: **can the pipeline role create/attach IAM policies and
  pass roles?** (`iam:CreateRole`, `iam:AttachRolePolicy`, `iam:PassRole`). If not → workload IAM
  must be done by the platform/landing-zone team.

## Procurement / permission axis — account / OU / landing zone

The AWS analogue of the Azure procurement channel:

| Posture | Meaning | Effect |
|---|---|---|
| **Restricted (Control Tower / SCP-guarded account)** | SCPs/permission boundaries block IAM writes | Strict — pipeline role likely cannot create IAM; route to platform. Treat unknown as this. |
| **Self-serve account** | Team has admin in a dedicated account | Pipeline/operator may create IAM directly. |

**Unknown → treat as Restricted.**

## CI identity

- GitHub OIDC role / CodePipeline service role / CodeBuild role. The pipeline's assumed-role ARN
  must match what exists (Phase 0b.5).

## Discovery (read-only)

- `scripts/platform/discover-aws.ps1` — **stub**: account/region, ECR, Secrets Manager/SSM, ECS/EKS,
  CloudWatch, workload role, and `iam:*` can-I-create / can-I-pass-role checks (`aws iam
  simulate-principal-policy`).
- CI-side probe — read the pipeline definition for the assumed-role ARN + parameter names.

## Runtime prerequisites (Phase 0a)

Before discovery: `pwsh` 7+ (or Windows PowerShell 5.1) and `aws` configured
(`aws sts get-caller-identity`). Install if missing — never edit the scripts to work around a gap (G-8).

## Network reachability (G-9) — UNVALIDATED (pending first AWS adoption)

In a deny-by-default VPC/account a hosted CI agent's egress can't be allowlisted in practice. Fixed
egress comes from a **VPC-attached CodeBuild project**, or **EC2 runners behind a NAT Gateway with an
Elastic IP** — allowlist that EIP on the endpoint (Bedrock/AI, staging ALB/ingress, Secrets Manager).
For a **private-only** endpoint use a **VPC interface endpoint (PrivateLink)**, not IP allowlisting.
Distinguish **reachability** from **authorization**: a resource/endpoint policy or SCP denial returns a
**403** — that's the *permission* pillar, not reachability (a timeout / no-route is reachability). Record
the pool + egress IP in `agent.md §12.14`. Equivalent in *purpose* to Azure's fixed-egress path, not
one-to-one. Verify against current AWS docs at implementation.

## LLM models (optional — Bedrock)

When `agent.md §12.14 uses_llm: true`: `aws bedrock list-foundation-models` (+
`aws bedrock list-inference-profiles`) to read available models in the region. Record in the gate
doc. Skip for non-LLM projects.

> To complete this profile: fill the resource/IAM rows with the project's actual choices, implement
> `discover-aws.ps1`, and confirm the procurement posture for the target account.
