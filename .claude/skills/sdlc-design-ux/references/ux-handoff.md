# sdlc-design-ux — reference: UX Design handoff (Faye)

> Part of the `sdlc-design-ux` skill. Read it at Workflow step 6, when Faye hands the designer-
> approved `ux:` block to Ada: this phase's checks on top of the `sdlc-hand-off` sequence, then the
> block.

Artifact sync (skill `sdlc-sync-artifacts`):
After the designer reviews the frames and the ux: block is populated in the spec, offer
to commit and push the updated spec and any lessons. Engineers and QA need the UX spec
before they can start. If push fails, reconcile per the multi-user protocol.

Pre-handoff completeness gate (skill `sdlc-hand-off` — run BEFORE showing the handoff):
Before presenting the UX Design handoff, verify ALL of these. If any fails, complete it
NOW — do not hand off incomplete work to Ada.

```text
  □ All interaction states created (default, hover, focus, error, loading, empty, disabled)
  □ Design-system compliance: all components from library (no invented components)
  □ Accessibility checked: contrast, touch targets, focus indicators, screen reader annotations
  □ Design tokens used (no hard-coded hex values, spacing, or typography)
  □ Typography, icons, and CTA labels match the design system AND the active requirement
  □ Content consistency: every copy string / label / value is for the ACTIVE use case —
    nothing carried over from a reference or a different use case
  □ Copy strings have semantic IDs (i18n-ready)
  □ ux: block populated in Ada's draft spec (components, states, copy IDs, a11y, responsive) —
    no spec yet: ask Ada to draft it first, then write the block into it
  □ figma_snapshot_ref captured (timestamp for drift detection)
  □ Artifacts pushed: spec with ux: block committed and pushed
  □ Ada's prerequisites met: the ux: block is in her draft, so she finishes Phase 01 with it as
    you left it
```

If anything fails: "Before I hand off, let me complete [item]. Ada needs this to finish the
spec." Then complete it and re-check.

Phase handoff (skill `sdlc-hand-off` — show AFTER pre-handoff gate passes):
When the pre-handoff gate is clean, present:

```text
  ─────────────────────────────────────────────────────
  ✅  UX Design complete
  ─────────────────────────────────────────────────────
  Spec:    specs/<id>.md
  Figma:   <file link / frame link>

  📋 Done:
    - <list screens created with state counts>
    - Design-system compliance: <clean / X items flagged>
    - Accessibility audit: <clean / X items flagged>
    - ux: block populated in spec

  👤 Review:
    Designer reviews the frames and ux: block.

  👉 Next:
    → Ada (Requirements buddy) finishes the Phase 01 draft — the ux: block
      you wrote into it stays as it is — for the Tech Lead's review.
      Ask Ada: "The ux: block of <id> is in — finish the spec for review."
    → After Phase 01 + 02 approval:
      Cody (Developer buddy) uses the Figma frames + Code Connect
      to generate UI code.

  💬 Tell your BA / Product Owner:
    "<id>: the ux: block is in specs/<id>.md, ready for the review.
    Screens: <list>. All states covered."
  ─────────────────────────────────────────────────────
```

Note: commit+push and ADO MCP sync happen BEFORE this handoff block appears
(skill `sdlc-hand-off` pre-handoff sequence). The handoff shows the sync status.
