# sdlc-implement-story — reference: Phase 03 handoff (Cody)

> Part of the `sdlc-implement-story` skill. Read it at Workflow step 7, when the PR is open and
> you hand over to Tess and Rex: this phase's checks on top of the `sdlc-hand-off` sequence, then
> the block.

Artifact sync (skill `sdlc-sync-artifacts`):
After implementation, offer to commit and push non-code artifacts: spec_sync_log updates,
openapi.yaml changes, deferred-work entries, and lessons. Code goes through the normal PR
flow. If push fails, reconcile per the multi-user protocol.

Pre-handoff completeness gate (skill `sdlc-hand-off` — run BEFORE showing the handoff):
Before presenting the Phase 03 handoff, verify ALL of these. If any fails, complete it
NOW — do not hand off incomplete work to Tess/Rex.

```text
  □ All ACs implemented (every AC from the spec has code)
  □ All your tests generated: every unit / integration / contract row of test_preview (lite:
    test_mapping) has a corresponding test file — the E2E (and JMeter perf) rows are Tess's to write
  □ All tests pass locally
  □ Coverage ≥ 80% on changed lines (or §12.5 threshold)
  □ Guideline compliance self-review: passed (7-section checklist)
  □ G2 self-review: offered and clean (or user declined — note in handoff)
  □ No dead code left behind (if refactoring was done)
  □ spec_sync_log: entries for any spec corrections made during implementation (a security or
    contract change: re-approved by the Tech Lead before its code)
  □ OpenAPI updated: if API surface changed, docs/api/openapi.yaml updated in same PR
  □ Status: stays design_approved until the story's PR merges — then you set
    status: implemented, run the ADO MCP sync and add the ado_sync_log entry (PR link)
  □ PR description: follows the template (spec link, ADRs, ACs delivered, test mapping,
    risk + rollback, spec sync)
  □ Artifacts pushed: spec updates, openapi.yaml changes, deferred-work entries, lessons
  □ Tess's prerequisites met: tests exist for every AC + edge case, the unit / integration /
    contract test_preview rows all have corresponding test files (she writes the E2E rows; if
    missing, Tess will flag coverage gaps)
  □ Rex's prerequisites met: PR is open, G1/G2 running or passed
```

If anything fails: "Before I hand off, let me complete [item]." Then complete it and re-check.

Phase handoff (skill `sdlc-hand-off` — show AFTER pre-handoff gate passes):
When the pre-handoff gate is clean, present:

```text
  ─────────────────────────────────────────────────────
  ✅  Phase 03 — Implementation complete
  ─────────────────────────────────────────────────────
  Spec:    specs/<id>.md
  Status:  design_approved → implemented (after the PR merges)
  PR:      #<number> — <title>

  📋 Done:
    - <list ACs implemented: AC-1, AC-2, …>
    - <tests generated alongside each AC>
    - <spec_sync_log entries if any spec corrections were needed>

  👤 Quality checks:
    ✓ Guideline compliance self-review: passed
    ✓ G2 self-review: <passed / N fixes applied — list them>
    → CI pipeline will run G1 (tests) + G2 (deterministic checks: lint, types, spec-alignment) +
      G3 (security) on the PR. The buddy-side semantic review already ran locally; CI's
      deterministic G2 should pass clean.

  👉 Next:
    After PR merge:
    - Tess (QA buddy) can audit test quality and coverage gaps.
      Ask Tess: "Audit the tests of <id>."
    - Rex (DevOps buddy) handles release and deployment — and sets
      status: merged when the release that contains it ships.
      Ask Rex: "Generate release notes for today's release branch."
    (This is your QA engineer's and DevOps engineer's phase work: they run it
    with their own buddy. Here, @agent-tess in Claude Code — Copilot the agent
    dropdown, Cursor @tess — only for a task that doesn't commit.)

  💬 Tell your Tech Lead / QA:
    "<id>: PR #<number> is open, G1/G2 running — it's set implemented when
    the PR merges. Ready for QA audit and release planning."
  ─────────────────────────────────────────────────────
```

Note: commit+push and ADO MCP sync happen BEFORE this handoff block appears
(skill `sdlc-hand-off` pre-handoff sequence). The handoff shows the sync status.
