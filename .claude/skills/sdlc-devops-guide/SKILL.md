---
name: sdlc-devops-guide
description: >-
  DevOps and IaC guidelines: the V1–V4 IaC validation gate, cloud modules and naming, containers.
  Use when writing, reviewing or deploying IaC, pipelines or environments.
license: Proprietary — see framework/NOTICE.md
metadata:
  type: knowledge
  buddies: "rex, lex, aldo"
  phase: "any"
  source: sdlc-pack
  version: "1.42.0"
  generated-from: "framework/guidelines/devops.md"
  source-digest: "dede83c989e9bcd0"
---

# sdlc-devops-guide — DevOps & infrastructure guidelines

> Generated from `framework/guidelines/devops.md` — do not edit here. To change it: edit the source, list it in `.framework-customized`, run `python framework/scripts/knowledge_skills.py` and commit both.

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

## How to use this skill

1. Read this index — not the topic files — to find what the change needs (the *Covers* column lists the sections inside each topic).
2. Open **only** the topic files the change touches (an IaC change: the validation gate and the cloud section it touches — not the whole guide).
3. Follow the recipe's structure; don't invent a new pattern where one exists here.

## Topics

| Topic | Covers | File | Size |
|---|---|---|---|
| 1. Cloud-Agnostic Principles | 1.1 IaC-first; 1.2 Validation gates; 1.3 Environment parity; 1.4 Secret management; 1.5 Tagging & naming conventions; 1.6 Least-privilege IAM; 1.7 Observability baseline | [references/01-cloud-agnostic-principles.md](references/01-cloud-agnostic-principles.md) | 6 KB |
| 2. Azure › Overview |  | [references/02-azure-overview.md](references/02-azure-overview.md) | 1 KB |
| 2. Azure › 2.1 Bicep standards | Module structure; Naming & style rules; Linter configuration (bicepconfig.json) | [references/03-2-1-bicep-standards.md](references/03-2-1-bicep-standards.md) | 3 KB |
| 2. Azure › 2.2 Bicep validation gate | V1 — Syntax check (local, every IaC change); V2 — Lint (local or CI); V3 — Parameter validate (before deployment, user reviews output); V4 — What-if preview (before deployment, user approves); Validation flow summary | [references/04-2-2-bicep-validation-gate.md](references/04-2-2-bicep-validation-gate.md) | 3 KB |
| 2. Azure › 2.3 Container Apps / AKS / Functions patterns |  | [references/05-2-3-container-apps-aks.md](references/05-2-3-container-apps-aks.md) | 1 KB |
| 2. Azure › 2.4 Where the ladder runs — with the change and the apply, not in the CI gates |  | [references/06-2-4-where-the-ladder-runs.md](references/06-2-4-where-the-ladder-runs.md) | 3 KB |
| 2. Azure › 2.5 Project vs framework boundary |  | [references/07-2-5-project-vs-framework.md](references/07-2-5-project-vs-framework.md) | 3 KB |
| 3. AWS (Future) | 3.1 CloudFormation / CDK standards; 3.2 CloudFormation validation gate; 3.3 ECS / EKS / Lambda patterns | [references/08-aws-future.md](references/08-aws-future.md) | 1 KB |
| 4. GCP (Future) | 4.1 Terraform / Deployment Manager standards; 4.2 Terraform validation gate; 4.3 Cloud Run / GKE / Cloud Functions patterns | [references/09-gcp-future.md](references/09-gcp-future.md) | 1 KB |
| 5. Docker & Container Standards | 5.1 Dockerfile conventions; 5.2 Container security; 5.3 Registry conventions | [references/10-docker-container-standards.md](references/10-docker-container-standards.md) | 2 KB |
| 6. Project Extensions |  | [references/11-project-extensions.md](references/11-project-extensions.md) | 1 KB |
| Quick reference — Bicep validation commands |  | [references/12-quick-reference-bicep.md](references/12-quick-reference-bicep.md) | 1 KB |
