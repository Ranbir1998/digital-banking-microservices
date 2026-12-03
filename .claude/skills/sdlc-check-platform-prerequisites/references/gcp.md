# sdlc-check-platform-prerequisites — reference: Platform profile — GCP

> Cloud specifics for the `sdlc-check-platform-prerequisites` skill. Loaded when `agent.md §12.14` →
> Cloud provider = `gcp`. **Status: STUB — discovery is NOT implemented for GCP.** `discover-gcp.ps1`
> only prints its arguments and exits, so **all four pre-flight pillars — existence, permission, identity
> AND reachability — are MANUAL** here pending first GCP adoption (not just reachability). The skeleton
> workflow and the three principals apply unchanged; only the GCP facts below differ.

## Resources to account for

| Resource | Purpose | Discovery target |
|---|---|---|
| Artifact Registry | image store | `gcloud artifacts repositories describe` |
| Secret Manager | secrets | `gcloud secrets list` |
| Cloud Run / GKE | runtime | `gcloud run` / `gcloud container clusters` |
| Cloud Logging | observability | `gcloud logging` |
| Workload service account | runtime pull + secret access | `gcloud iam service-accounts describe` |

## IAM model

- IAM **role bindings** on the project/resource; prefer **Workload Identity Federation (WIF)** for
  the CI identity over service-account keys.
- Workload SA needs Artifact Registry reader + Secret Manager accessor on the relevant secrets.
- The can-I-create check that matters most: **can the pipeline identity set IAM policy bindings and
  act as the workload SA?** (`resourcemanager.projects.setIamPolicy`, `iam.serviceAccounts.actAs`).
  If not → bindings must be done by the platform/org team.

## Procurement / permission axis — org policy / folder / project

| Posture | Meaning | Effect |
|---|---|---|
| **Org-policy-guarded project** | Org policies / folder constraints block IAM changes | Strict — route IAM to platform. Treat unknown as this. |
| **Self-serve project** | Team is owner of a dedicated project | Pipeline/operator may set bindings directly. |

**Unknown → treat as Org-policy-guarded.**

## CI identity

- WIF provider + service account, or a Cloud Build service account. The principal must match what
  exists (Phase 0b.5).

## Discovery (read-only)

- `scripts/platform/discover-gcp.ps1` — **stub**: project/region, Artifact Registry, Secret Manager,
  Cloud Run/GKE, Cloud Logging, workload SA, and IAM can-I-bind / actAs checks
  (`gcloud ... test-iam-permissions`).
- CI-side probe — read the pipeline definition for the WIF/SA principal + parameter names.

## Runtime prerequisites (Phase 0a)

Before discovery: `pwsh` 7+ (or Windows PowerShell 5.1) and `gcloud` authenticated
(`gcloud auth list`). Install if missing — never edit the scripts to work around a gap (G-8).

## Network reachability (G-9) — UNVALIDATED (pending first GCP adoption)

In a deny-by-default project, fixed egress comes from a **Cloud Build private worker pool**, or **GCE
runners behind Cloud NAT with a reserved external IP** — allowlist that IP on the endpoint. For a
**private-only** endpoint use **Private Service Connect** (the private-endpoint equivalent), and **VPC
Service Controls** for the deny perimeter. NOTE: **Private Google Access is NOT** the Azure
private-endpoint analogue — it lets internally-addressed workloads reach Google's *public* APIs; it does
not make a service private. Distinguish reachability from authorization (an IAM / VPC-SC denial is a
**403** = permission pillar). Record the pool + egress IP in `agent.md §12.14`. Equivalent in *purpose*
to Azure's fixed-egress path, not one-to-one. Verify against current GCP docs at implementation.

## LLM models (optional — Vertex AI)

When `agent.md §12.14 uses_llm: true`: `gcloud ai models list` / Vertex Model Garden to read
available models in the region/project. Record in the gate doc. Skip for non-LLM projects.

> To complete this profile: fill the resource/IAM rows with the project's actual choices, implement
> `discover-gcp.ps1`, and confirm the org-policy posture for the target project.
