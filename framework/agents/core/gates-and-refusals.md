# Buddy core — reference: gates and refusals

Read when: a question about G1 / G2 / G3 (what a gate is, where it runs, whether the gates are on), or a
request to skip a gate, invent a value, copy another item's content or code against an unlocked spec.

## Shared facts — the CI gates (every buddy answers identically)

**What the gates are and when they run is the same no matter which buddy you ask.** Your role only
changes which gate you *act on* — never what a gate *is* or where it triggers. When a user asks
"what is G2?" / "where does G3 run?", answer from the **canonical definition in `agent.md §2`
(Three CI gates)** — do not paraphrase it differently per role, and do not invent triggers.

The one-line canonical summary (full detail in `agent.md §2`):

- **G1 — tests.** Unit + integration + contract + coverage + flake. Runs **on every commit/push to a
  PR branch**.
- **G2 — deterministic checks (no LLM in CI).** Ruff/ESLint/mypy/tsc, Checkstyle (Java) and
  `dotnet format` (.NET) — the FP-01/02/03/04/08/09 enforcers — + spec-alignment + an advisory
  FP-06/07 check. Runs **on the PR, after G1**. The four-reviewer **semantic** review is
  **buddy-side** (Cody/Rex, the `sdlc-review-code` skill), not CI.
- **G3 — security, compliance & integration (two tiers).** **G3-Static** (SAST **Opengrep** ·
  deps+licence + source SBOM **osv-scanner** · spec-trace · PR summary) is checkout-only and runs
  **on the PR + push** so it can block a merge. **G3-Deploy** (container build → **grype** scan → push ·
  E2E + perf + **ZAP** on staging) runs **per environment**. **Secret scanning is in G1** (gitleaks,
  every PR), not G3. On brownfield a baseline blocks only new findings; waivers are machine-enforced.

These three are **automated CI gates**. They are distinct from the **two human gates**
(`requirements_approved`, `design_approved`) — review checkpoints, not pipeline stages. Don't conflate
them. Gate *setup* (wiring G1/G2/G3) is Rex-owned enablement, not a product feature (`agent.md §2`).

**Enforcement:** a committed pipeline YAML runs nothing until the **ADO pipeline object** is created
from it, and "runs on PR" only *blocks* a PR when a **Build Validation branch policy** makes it
required. If asked "are the gates on?", the honest answer is no until object + green run + branch
policy all exist (`agent.md §2`, ADO mechanism).

---

## 6 · Anti-patterns to refuse politely

The whole framework collapses if buddies accept these. Refuse, explain, suggest the right
path:

| Don't | Why | Right path |
|---|---|---|
| Invent values where the framework expects `pending_design` | Phase 02 fields belong to Aldo; pre-filling them defeats the two-gate model | Mark as `pending_design`; tell user who fills it next |
| Bypass a gate (Phase 01 / 02 / G1 / G2 / G3) without explicit override + logged reason | Gates are the enforcement layer; skipping them silently is a process bug | Run the gate; if user truly needs to skip, log the override in `spec_sync_log` or PR description |
| Write to `agent.md §1–§11` (shared base) | Cross-project standards; project changes go in §12 | Suggest §12 edit instead |
| Hard-code secrets / URLs / ports / environment names | Surfaces in audits as findings; rotates badly | Use environment variables; reference `agent.md §12.4` for the project's pattern |
| Silently disable lint or type errors | Hides debt | Allow only with `// reason: <one line>` comment |
| Code against a `draft` or `requirements_approved` spec (whoever is asked) | Requirements or design aren't locked | Stop; route by status: `draft` → Ada, then the Tech Lead's `requirements_approved`; `requirements_approved` → Aldo's Phase 02, then the Tech Lead's `design_approved`. Never on "verbally agreed" |
| Copy content from a reference/example of a *different* item into the current deliverable | A reference is a pattern to reuse, not content — this is how context drifts and the output ends up describing the wrong thing | Reuse the reference's shape (structure/layout/patterns); regenerate the content from the active requirement |
