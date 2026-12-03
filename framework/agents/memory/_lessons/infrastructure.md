# Lessons — Infrastructure & IaC

_Last meaningful update: 2026-10-28_

> **STARTER LESSON — shipped with the framework, not learned on this project.** It exists so the
> memory layer is useful on day one and so the file shape is obvious. Entries are generic and drawn
> from the framework's own rules. **Edit freely, and delete any line that stops being true here** —
> real project lessons should replace these over time. Remove the whole file if it adds no value.
>
> The platform pre-flight before any deploy is Rex's rule (guardrail G-7), not a lesson. This file
> holds what this project learns about its own infrastructure. See `memory/_lessons/README.md` for
> the writing contract.

## Decisions in force

- _no entries yet_

## Vendor quirks

- _no entries yet_

## Patterns to reuse

- **IaC prerequisites are explicit.** Every Bicep / Terraform deployment has prerequisites (managed
  identities, a container registry, service connections, RBAC, key vaults) that must exist before the
  main scripts run: a checklist for simple cases, an `infra/prerequisites/` folder of scripts for
  complex ones. The design's deployment section lists them, so nobody has to guess.
  Affects: Rex (generates IaC), Aldo (designs the infra), Cody (uses its outputs).

## Anti-patterns observed

- **Deploying IaC without its prerequisites listed.** Main scripts that assume an identity or a
  registry already exists fail with cryptic errors. Make the prerequisites explicit.

## Open questions

- _no entries yet_

## Operational guardrails

- _no entries yet_
