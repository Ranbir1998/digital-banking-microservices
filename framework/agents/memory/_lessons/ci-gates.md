# Lessons — CI quality gates (G1 / G2 / G3)

_Last meaningful update: 2026-09-29_

> **STARTER LESSON — shipped with the framework, not learned on this project.** It exists so the
> memory layer is useful on day one and so the file shape is obvious. Entries are generic and drawn
> from the framework's own rules. **Edit freely, and delete any line that stops being true here** —
> real project lessons should replace these over time. Remove the whole file if it adds no value.
>
> Provisioning/IaC lessons live in `infrastructure.md`; this file is about the gates themselves.
> See `memory/_lessons/README.md` for the writing contract.

## Decisions in force

- 2026-09-29 — **Three gates, different triggers (v1.39.0).** G1 on commit/PR (tests · coverage ·
  AC-coverage · flake check · **gitleaks secret scan**) · G2 on PR (**deterministic lint/types +
  spec alignment — no LLM runs in CI**; the semantic four-reviewer code review is buddy-side,
  Cody/Rex) · G3 in **two tiers**: **G3-Static** (SAST Opengrep · SCA + licence + source SBOM
  osv-scanner · spec-trace) runs **on PRs by default and can block a merge**; **G3-Deploy**
  (container build + grype image scan · E2E · perf · OWASP ZAP) runs **per environment** (on merge
  to the protected branch / Environment approval check). Secret scanning is in **G1**, not G3.
- 2026-09-07 — **A gate that cannot run must fail, not skip.** `preflight.py` runs first and fails the
  build when a referenced script is missing, a required variable is unset, the platform gate is
  blocked, or a registry is malformed.

## Vendor quirks

- 2026-09-07 — **Hosted CI egress is the usual cause of a "mysterious" gate failure.** Existence and
  permission are not reachability: a job can be fully authorised and still be unable to open the
  connection (deny-by-default allowlist, or a private-only endpoint). Record the verdict per
  endpoint · pool · identity, and re-measure when any of those change.
- 2026-09-07 — **A `git fetch` of the base branch needs credentials.** Checkouts that later diff
  against the target branch must set `persistCredentials: true`; a swallowed fetch failure silently
  disables the checks that depend on it.

## Patterns to reuse

- 2026-09-07 — **Deterministic gate + AI judge, not one or the other.** Presence/mapping is enforced
  mechanically (e.g. every AC and edge case has a `test_preview` row); *quality* (does the test really
  exercise happy AND negative paths) is the AI judge's job. Cheap check first, expensive check second.
- 2026-09-07 — **Brownfield gates on *changed lines*,** with a shrink-only baseline and a time-boxed
  waiver registry — so an inherited codebase can adopt the gates without a big-bang cleanup.

## Anti-patterns observed

- 2026-09-07 — **Treating "could not run" as a pass.** An unreadable registry, an unfetched base
  branch, or a scanner report that cannot be parsed must fail the gate. Every one of these has, at some point, been
  the reason a pipeline was green while protecting nothing.
- 2026-09-07 — **Making a gate "required" before its scripts and variables exist.** The gate then fails
  on plumbing rather than on quality, and the team learns to ignore it.

## Open questions

- _no entries yet_

## Operational guardrails

- 2026-09-07 — BEFORE marking a gate as required in branch policy: CHECK `preflight.py` passes (all
  referenced scripts present, required variables set).
  Affects: Rex, Dev Lead.
- 2026-09-07 — BEFORE editing a waiver (§12.11) or CI-deferred registry: CHECK the table keeps its
  header columns and one cell per column. These are markdown tables parsed by shape — a renamed column
  or a short row is now a hard build failure rather than a silently shrunken registry.
  Affects: Architect (waivers), Tess (deferred tests), Rex.
