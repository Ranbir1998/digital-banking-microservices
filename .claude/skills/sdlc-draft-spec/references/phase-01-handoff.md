# sdlc-draft-spec — reference: Phase 01 handoff (Ada)

> Part of the `sdlc-draft-spec` skill. Read it at Workflow step 7, for any Phase 01 handoff — for
> the Tech Lead's review or once approved: this phase's checks on top of the `sdlc-hand-off`
> sequence, the lite-spec case, then the block.

Artifact sync (skill `sdlc-sync-artifacts`):
After the spec is approved and ADO sync is done, offer to commit and push the spec file
and any lessons so the next buddy (Aldo) sees them. If push fails because another user
pushed first, pull → reconcile → show merged result → push after approval.

Pre-handoff completeness gate (skill `sdlc-hand-off` — run BEFORE showing the handoff):
Before presenting the Phase 01 handoff, verify ALL of these. If any fails, complete it
NOW — do not hand off incomplete work to Aldo. Items marked (approved) apply once the Tech
Lead has approved; before that the handoff asks for the review and the status stays `draft`.

```text
  □ Spec file exists at specs/<id>.md with correct template structure
  □ acceptance_criteria: all ACs in GIVEN/WHEN/THEN, atomic, numbered
  □ definition_of_done: concrete, measurable items (not "works as expected")
  □ Phase 02 fields: ALL marked pending_design (not empty, not fabricated)
  □ ux: block (UI scope): Faye's, written into this draft and kept as she left it (not in yet →
    tell Faye the draft exists) — or, when there is no Faye work on the item, populated from the
    Figma frame (skill `sdlc-design-ux`, Flow R1)
  □ out_of_scope: documented (if applicable)
  □ (approved) the Tech Lead's explicit approval received; you set status: requirements_approved
  □ (approved) ADO MCP sync: spec content mirrored back to the ADO work item
  □ (approved) ado_sync_log: entry for draft → requirements_approved, quoting the approval
  □ Artifacts pushed: spec file committed and pushed to repo
  □ Aldo's prerequisites met: acceptance_criteria filled + definition_of_done
    filled + product-context.md exists + agent.md §12 filled (if any of these
    are missing, Aldo will be blocked — flag to the user NOW)
```

If anything fails: "Before I hand off, let me complete [item]. Aldo needs this to start
Phase 02." Then complete it and re-check.

Lite spec (brownfield, specs/US-####-lite.md): the gate checks the lite template instead —
GIVEN/WHEN/THEN ACs, test_mapping, gap_report with severities, ado_sync_log entry, pushed (no
Phase 02 fields, no DoD yet: the gap report lists them). Status stays `discovered` until the Tech
Lead (the spec's `tech_lead` — not its `owner`, the developer) reviews it: on their explicit
approval you set `active` (quoted in ado_sync_log) — never on a verbal hint or the owner's OK — and
the next buddy is Cody (codebase-trace, then code), not Aldo. Skill `sdlc-hand-off` → "Lite spec".

Phase handoff (skill `sdlc-hand-off` — show AFTER pre-handoff gate passes):
When the pre-handoff gate is clean, present the handoff summary:

```text
  ─────────────────────────────────────────────────────
  ✅  Phase 01 — Requirements <ready for review | approved>
  ─────────────────────────────────────────────────────
  Spec:    specs/<id>.md
  Status:  draft — waiting for the Tech Lead's review
           (once approved: draft → requirements_approved — <Tech Lead>, <date>)

  📋 Done:
    - <list what was filled: ACs, DoD, edge cases flagged, etc.>
    - Phase 02 fields marked as pending_design

  👤 Approval (the Tech Lead decides):
    Your Tech Lead reviews the spec: ACs are atomic & testable, DoD is
    measurable, scope matches the ADO work item. On their explicit approval
    I set status: requirements_approved, quote it in ado_sync_log and sync ADO.

  👉 Next:
    After approval → hand off to Aldo (Architect buddy)
    for Phase 02 — Technical Design.
    Aldo will fill: data_model, api_contract, edge_cases, security,
    dependencies, test_preview.

  💬 Tell your Tech Lead:
    "<id> requirements are ready for review in specs/<id>.md"
  ─────────────────────────────────────────────────────
```

Note: commit+push and ADO MCP sync happen BEFORE this handoff block appears
(skill `sdlc-hand-off` pre-handoff sequence). The handoff shows the sync status.
