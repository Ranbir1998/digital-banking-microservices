---
name: sdlc-describe-pr
description: >-
  Drafts the PR description from the spec and branch (spec, ADRs, ACs, test_preview mapping, risk,
  rollback) and checks branch, title and commits. Use when a PR is ready or about to open, or its
  description needs fixing.
license: Proprietary — see framework/NOTICE.md
metadata:
  type: task
  buddies: "cody, rex"
  phase: "03"
  source: sdlc-pack
  version: "1.40.0"
---

# sdlc-describe-pr — Draft the PR description

> Every PR description includes: spec link · ADR links · AC checklist · `test_preview` mapping · risk +
> rollback notes (`AGENTS.md`, Spec-linking rules; `agent.md §9`). One PR description per branch, in the
> ADO PR — it is not a committed file.

## Rules that always apply

- Every commit and the PR title cite the actual spec ID first: `<type>(<scope>): <SPEC-ID> <subject>` — G2 fails a commit without it.
- The description carries: spec link, ADRs, AC checklist, `test_preview` mapping (a lite spec: its `test_mapping`), risk + rollback, spec sync.
- Never put secrets, tokens, connection strings or PII in the description.
- A spec-sync entry touching `data_model`, `api_contract`, `security` or another AC: say the Tech Lead was asked to confirm.
- Show the draft to the user before the PR is created.

## Workflow

Follow these steps in order; each ends with **NEXT**. "Load `<skill>`" = the Skill tool in Claude Code,
or open `.claude/skills/<skill>/SKILL.md` in Copilot / Cursor; skip a load already done for this task.

1. **Readiness.** Load `sdlc-prepare-deliverable` and run its "Order — before every deliverable" for
   this PR description (inputs, an existing description, the effort estimate, a 2–4 line confirmation).
   Ready here = "When to use", first bullet; read the "Inputs to read".
   **NEXT:** step 2.
2. **Check the shape.** "Steps" 1–2: the branch name, and every commit against "Commit message and PR
   title".
   **NEXT:** step 3.
3. **Fill.** "Steps" 3–5: read `assets/pr-description.md` now and fill it from the inputs.
   **NEXT:** step 4.
4. **Gate.** Check "Gate before the PR opens (local)", line by line.
   **NEXT:** step 5.
5. **Hand over.** "Steps" 6: show the draft and apply the user's edits before the PR is created. It
   lives in the ADO PR, not in a committed file (sub-agent: return the draft and the open questions
   instead).
   **NEXT:** done — end with a next-step suggestion to the user.

## When to use

- The implementation is done (all ACs pass locally), the guideline compliance self-review and the G2
  self-review are clean (the `sdlc-implement-story` and `sdlc-review-code` skills), and the user is about
  to open the PR.
- The user asks: "draft the PR description", "the PR is ready", "fix the PR description".
- A reviewer flags the PR shape (title format, branch name, description completeness).

## Inputs to read

1. The linked spec `specs/US-####.md` (or the Task's parent Story) — `status`, `acceptance_criteria`,
   `edge_cases`, `test_preview`, `definition_of_done`, and the `spec_sync_log` entries since
   `requirements_approved`.
2. The ADO work item (for the link) and any ADRs the change references or touches (`docs/adr/`).
3. The branch: `git log <base>..HEAD` (commit subjects) and the diff.
4. The test results and changed-line coverage, and the G2 self-review outcome (including any
   zero-findings flag).

## Steps

1. **Check the branch name** — it uses the Story or Task ID:
   ```
   feature/US-####-<slug>     new functionality on a Story
   feature/TS-####-<slug>     technical sub-work on a Task (parent Story must be design_approved)
   bugfix/US-####-<slug>      defect fix
   hotfix/<slug>              emergency prod fix (still gets a post-hoc Story spec)
   ```
2. **Check every commit** on the branch follows the commit format (below) and cites the actual spec ID.
   One AC per commit when possible. CI G2 (`spec-alignment.py`) checks every commit in the PR range — a
   missing spec ID is a hard fail, so fix it before the PR opens.
3. **Fill the template** — [assets/pr-description.md](assets/pr-description.md); read it every time you
   draft a description. Fill each section from the inputs:
   - **Spec** — link to ADO + link to `specs/US-####.md`; status `design_approved` | `implemented`
     (a brownfield lite spec `specs/US-####-lite.md`: `active`). Cody sets `implemented` after the
     story's PR merges (the `sdlc-implement-story` skill, Done Criteria).
     An enablement PR (Rex — pipeline, IaC) links its Task / enabler item instead — ask for it
     (`agent.md §2`, Product vs enablement work).
   - **ADRs** — every ADR referenced or touched (`0042-<slug>`), or none.
   - **Acceptance criteria delivered** — one checkbox per AC/EC in this PR; a deferred AC stays
     unchecked with its follow-up `US-####` link.
   - **test_preview mapping** — one row per AC/EC: test ID, layer, tool, from the spec's `test_preview`
     (a lite spec: one row per AC from its `test_mapping` table).
   - **Risk + rollback** — one paragraph: blast radius, how to undo (feature flag, revert, redeploy).
   - **Spec sync** — the `spec_sync_log` entries for this change, or `none`. If an entry touches
     `data_model`, `api_contract`, `security` or another AC, say the Tech Lead was asked to confirm.
4. **Add what reviewers need to scope-check:**
   - a local refactor note ("local refactor: extracted X for readability — no behaviour change");
   - after a refactor, the files removed and why ("replaced by `orchestrator/graph.py`; no remaining
     imports");
   - `⚠️ Zero findings from [reviewer-name]. Recommend human spot-check.` for any G2 reviewer that
     reported nothing (the `sdlc-review-code` skill, forced-finding rule).
5. **Never** put secrets, tokens, connection strings or PII in the description.
6. **Show the draft to the user** and apply their edits before the PR is created. A worked example:
   [references/example-pr.md](references/example-pr.md) — read it when unsure of the level of detail.

## Commit message and PR title

```
<type>(<scope>): US-#### <subject>      # use the actual spec ID (US-#### or TS-####)

<body — optional, why not what>

Refs: ADO/US-####, ADR-NNNN
```

`type ∈ {feat, fix, refactor, perf, test, docs, build, ci, chore, spec}` (`agent.md §9` also allows
`style`, `revert`; `spec` is for spec-document commits). **PR title:** the same `<type>(<scope>): <SPEC-ID> <summary>` form — PRs squash on merge by
default (`agent.md §9`), and the ADO merge subject `Merged PR <n>: <type>(<scope>): <SPEC-ID> <subject>`
is validated on the wrapped subject.

## Gate before the PR opens (local)

- All linked tests in `test_preview` pass locally.
- Lint + type-check clean.
- New code coverage ≥ 80% (editorial default — see `framework/agent.md §6`; or §12.5 if the project
  raised it).
- Conventional Commit message references spec ID.
- PR description follows the template.
- `spec_sync_log` updated if behaviour diverged.

Then the PR runs G1 (tests + secret scan, every push) → G2 (deterministic checks — lint, types,
spec-alignment — on the PR) → G3-Static (SAST, dependencies, SBOM, spec-trace — on the PR and push, so
it can block the merge); G3-Deploy runs per environment.
