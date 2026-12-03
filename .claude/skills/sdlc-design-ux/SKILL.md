---
name: sdlc-design-ux
description: >-
  Figma MCP design work: screens, interaction states, design tokens, a spec's ux block, drift and
  visual checks. Use when a work item has UI scope, for screens, flows, tokens or a UX
  spec, or when UI code meets Figma.
license: Proprietary — see framework/NOTICE.md
metadata:
  type: task
  buddies: "faye, ada, tess, cody"
  phase: "01-04"
  source: sdlc-pack
  version: "1.40.0"
---

# sdlc-design-ux — UX spec and Figma handoff

> Workflow for AI when producing UX specs and Figma handoffs as part of a `specs/US-####.md`.
> Loaded automatically when the work item has UI scope.

## Rules that always apply

- Use the design system only: never a custom component when a library one exists, never a hard-coded hex value (tokens).
- Cover every interaction state (default, hover, focus, error, loading, empty, disabled); one that doesn't apply is `n/a — <reason>`.
- A reference file gives layout, never content: generate the copy from the active work item.
- Read back the plan and wait for the designer's yes before generating frames (unless they say "just go").
- The `ux:` block is Faye's, written after the designer approves the frames; Ada fills it from a linked Figma frame only when there is no Faye work.
- Figma changed since `figma_snapshot_ref`: stop the UI code for those ACs; the Tech Lead decides.

## Workflow

Follow these steps in order; each ends with **NEXT**. "Load `<skill>`" = the Skill tool in Claude Code,
or open `.claude/skills/<skill>/SKILL.md` in Copilot / Cursor; skip a load already done for this task.

1. **Readiness.** Load `sdlc-prepare-deliverable` and run its "Order — before every deliverable" for
   this design work (inputs, the existing frames and `ux:` block, the effort estimate, a 2–4 line
   confirmation). Ready here = a story or work item with UI scope. No Figma MCP, no write seat or no ADO
   connection is a route (step 2), never a readiness stop.
   **NEXT:** step 2.
2. **Route.** Faye with the Remote MCP and a paid seat: step 3. No write access (Desktop MCP, free seat)
   or no Figma MCP is a route, not a blocker: audit-only ("Figma MCP write flows", intro) — offer the
   set-up; no frame to read yet: *propose* `figma: pending` for the AC in your reply ("Figma Linking") —
   the spec's `ux:` block, `figma: pending` included, is written only after the designer's yes. Ada, Cody, Tess: step 5.
   **NEXT:** step 3 (audit-only, Ada, Cody or Tess: step 5).
3. **Design.** "Rules for every frame Faye creates" (read first), the Designer Review Mode read-back and
   the designer's yes, then Flow W1 (W2–W5 when their trigger fits).
   **NEXT:** step 4.
4. **Audit, then the `ux:` block.** "Design audit"; once the designer approves the frames, "Populating
   the spec's `ux:` block (Faye)" — the "UX Spec Template", "Accessibility", "Handoff Checklist".
   **NEXT:** step 6.
5. **Read flows.** Your flow in "Figma MCP read flows": R1 (Ada), R2 (Cody, before UI code), R3 (Tess),
   R4 (drift), R5 (tokens to code); audit-only: the "Design audit" on the existing frames.
   **NEXT:** step 6.
6. **Hand over.** Check the "Anti-Patterns". After the user approves: load `sdlc-sync-artifacts` and
   follow it ("Artifact sync after UX work"; sub-agent: return the file path and the open questions
   instead). Phase complete or a status is to change: load `sdlc-hand-off`. Faye's handoff to Ada: read
   `references/ux-handoff.md` now — its checks first, then the block.
   **NEXT:** done — end with a next-step suggestion to the user.

## Goal
Produce a UX spec section that engineers can implement against without re-reading Figma frames,
and that QA can verify against without asking the designer.

The AI uses the **Figma MCP server** for both reading and writing to Figma.
Configuration is at `agent.md §12.1` (remote `https://mcp.figma.com/mcp` by default).

The **Remote MCP server** supports full read + write: creating frames, components, variants,
variables, and converting live browser UI back into Figma layers. The **Desktop MCP server**
is read-only. Faye (UX Designer buddy) requires the Remote server for design creation;
other buddies (Ada, Cody, Tess) work with either.

## Figma MCP write flows (Faye — UX Designer buddy, Remote MCP only)

These flows use the Figma Remote MCP server's write tools to create and modify designs.
They are invoked by Faye and require the Remote MCP server (not Desktop). Only Desktop MCP or a free
seat → **audit-only mode**: say so clearly, and never attempt a write (tell the user to configure the
Remote MCP and a paid seat).

**Rules for every frame Faye creates:**
- **Read first:** the ADO work item (via the ADO MCP), `product-context.md` (personas, glossary), the
  design-system library (`get_design_libraries`) and — when the designer supplied a reference file or
  existing screens — analyse those **first** for layout, navigation, patterns and reusable components.
- **Components:** query `get_code_connect_map`; always reuse a library component. Never create a custom
  one when a library equivalent exists — flag it and ask the designer whether they really want a new
  one (with a justification).
- **Tokens:** load the token set with `get_variable_defs`; every color, spacing and typography value is
  a token. Never a hard-coded hex value.
- **States:** every screen gets all declared interaction states (default, hover, focus, error, loading,
  empty, disabled) as variants / property toggles; a state that doesn't apply is marked
  `n/a — <reason>`, never skipped.
- **Names:** `<feature-slug>/<screen-name>/<state>` (e.g. `identity/login/default`,
  `identity/login/error`).
- **Responsive:** frames at every breakpoint the spec or `product-context.md` declares (typically mobile
  375px, tablet 768px, desktop 1440px).
- **Brownfield / existing product** (`agent.md §12.10 brownfield_mode: true`, or an enhancement): its
  current screens and patterns are canonical — consistency over novelty.

### Flow W1 — Create screens from requirements
*Invoked by:* Faye (UX Designer buddy) before or during Phase 01.
*Trigger:* A new ADO work item has UI scope and needs Figma frames.
*AI action:* Read the ADO work item + product-context.md personas. Query
`get_design_libraries` for the project's design system. **Designer Review Mode (default):
first post a short read-back — active use case, user journey, information architecture /
screen hierarchy, navigation, components to reuse, AI-assistant behaviour — and wait for a
yes (the designer can say "just go" to skip).** Then use `use_figma` to create frames for
each screen, using design-system components and tokens. Generate all interaction states
(default, hover, focus, error, loading, empty, disabled) as variants. **If the project is
brownfield / an existing product, prioritise consistency with the current screens.**
*Output:* Figma frames ready for designer review. The designer adjusts, then Faye
populates the `ux:` block in Ada's draft spec (no spec yet → Ada drafts it first).

### Flow W2 — Code to Canvas (reverse engineering)
*Invoked by:* Faye on demand.
*Trigger:* The user provides a live browser URL to convert into Figma layers.
*AI action:* Use `generate_figma_design` to capture the live UI and convert it into Figma
layers. Run the design-system compliance audit ("Design audit" below) on the result.
*Output:* Figma layers that mirror the live implementation — useful for auditing existing
UIs, creating baselines before redesign, or validating that Cody's output matches intent.

### Flow W3 — FigJam diagram generation
*Invoked by:* Faye on demand.
*Trigger:* The user needs a user flow, wireframe, or journey map.
*AI action:* Use `generate_diagram` to create a FigJam diagram from natural language or
Mermaid syntax. Label each step with the corresponding AC or Story reference.
*Output:* A structured FigJam diagram the team can collaborate on.

### Flow W4 — Design token management
*Invoked by:* Faye during design system maintenance.
*Trigger:* New tokens needed (colors, spacing, typography) or existing tokens need updates.
*AI action:* Use `use_figma` to create or update Figma variables aligned with the project's
token system. Cross-reference with `get_variable_defs` to avoid duplicates.
*Output:* Updated Figma variables ready for use in design-system components.

### Flow W5 — Reuse a reference file's layout (often from a different use case)
*Invoked by:* Faye when the designer supplies a reference Figma file to match its look and structure.
*Trigger:* "Match the layout / styling of `<reference>`, but for `<this>` use case."
*AI action:* Read the reference for **layout, component arrangement, interaction states, and tokens
ONLY**. **Generate all content — copy, labels, data, use-case specifics — from the *active* ADO work
item; never copy the reference's content.** Lock the active use case (per `framework/agents/core/working-rules.md` (core §2)
"Reference material is a pattern to reuse, not content to copy"). Run Designer Review Mode first, as
in W1.
*Output:* Frames that match the reference's design but carry the active use case's content. Faye's
pre-handoff QA (content-consistency check) verifies no reference content leaked in. If a section's
content still matches the reference's use case, it is wrong: regenerate it.

### Design audit (Faye — read tools; also after Flow W2)
- **Completeness:** count the interaction states in the frame against the checklist (default / hover /
  focus / error / loading / empty / disabled). A mismatch is a finding.
- **Design-system compliance:** `get_design_libraries` + `get_code_connect_map`; flag any component not
  from the library that has no justification.
- **Accessibility:** contrast (WCAG AA: 4.5:1 for text, 3:1 for large text and UI components), touch
  targets ≥ 44×44px, focus indicators present, alt-text annotations on images.
- **Tokens:** `get_variable_defs`; flag any hard-coded value that should be a token.
- **Responsive:** a frame exists for every declared breakpoint.

### Populating the spec's `ux:` block (Faye)
The `ux:` block has **one author: Faye**. Only **after the designer approves the frames** does she fill
it — in the Story spec Ada drafted (`specs/US-####.md`, its `ux` section; no spec yet → Ada drafts it
first, the block is never written before a spec exists) — following the UX Spec Template below — `figma` (file, primary_frame, `figma_snapshot_ref`,
states_covered), `components` (with their Code Connect mappings), `interactions`, `copy` (string IDs),
`accessibility`, `responsive` — and pin `figma_snapshot_ref` to the frame's last-modified timestamp (the
drift baseline). The designer reviews the block; Ada (spec), Aldo (design approval), Cody (code) and
Tess (visual regression) consume it. Then offer to sync the spec link and a `UX: Ready` tag to the ADO
work item (ADO MCP) and to commit + push (the `sdlc-sync-artifacts` skill).

---

## Figma MCP read flows (all buddies, both Remote and Desktop)

The Figma MCP turns four manual steps into AI-assisted ones. Each flow specifies who invokes
it, what the AI does, and what gets written back to the spec.

### Flow R1 — Phase 01: populate the UX section from a Figma frame
*Invoked by:* Ada (Requirements buddy) at spec-drafting time — **only when there is no Faye work on
the item** (no frames from Faye, no `ux:` block yet). When Faye designs the screens, the `ux:` block is
hers ("Populating the spec's `ux:` block" above): she writes it into Ada's draft, and Ada keeps it as
it is.
*Trigger:* The BA / PO provides a Figma frame URL or node ID in the ADO description.
*AI action:* **Before drafting the UX section**, query the Figma MCP for the frame: components used,
layout, copy strings, interaction states, a11y annotations. Populate the `ux:` block of the Story spec
with the extracted content, and pin the frame's last-modified timestamp in
`ux.figma.figma_snapshot_ref` (the version the spec is approved against; Flow R4 compares with it).
**Flag, don't silently fix,** any state from the checklist (default / hover / focus / error / loading /
empty / disabled) missing from the frame. For each component, query its Code Connect mapping: a
design-system match → set `components[i].reuses` to it; no match → flag it for the Designer to bind
one or justify a new component.
*Output:* A pre-populated UX section the Designer reviews and corrects (5 min) rather than
authoring from scratch.

### Flow R2 — Phase 03: read the frame before generating UI code
*Invoked by:* Cody (Coding buddy) when implementing an AC with UI scope.
*Trigger:* The active spec has a `ux:` block referencing a Figma node ID.
*AI action:* **Before generating any UI code**, query the Figma MCP for the frame in
`ux.figma.primary_frame`: its component tree, design tokens (colors, spacing, typography), and Code
Connect mappings. Generate code that uses the project's design-system components (per Code Connect and
the `agent.md §12.8` cross-project registry — never invent a UI primitive the system already has) and
the design tokens (never hard-coded hex values). Cover every state in `ux.figma.states_covered`; if you
can implement only some, flag the missing ones — never placeholder code for an unspecified state.
**If the frame's last-modified timestamp differs from `ux.figma.figma_snapshot_ref`, stop:** the design
drifted since the spec was approved (Flow R4) — the user confirms whether to proceed against the current
Figma state or wait for the spec's re-approval.
*Output:* UI code that visually matches the Figma frame on the first PR pass — reducing the
"AI-generated UI looks plausible but doesn't match Figma" failure mode.

### Flow R3 — Phase 04: visual regression baseline review
*Invoked by:* Tess (QA buddy) when reviewing Playwright snapshot diffs.
*Trigger:* A Playwright visual-regression test fails; the QA needs to decide "is this a code
regression or a Figma-side design update we missed?"
*AI action:* Query the Figma MCP for the current frame state. Compare against the failing
Playwright snapshot. Surface a verdict: *"Figma updated — the design changed on
2026-05-12 by <designer>; the code is correct relative to the new design; update the
baseline"* OR *"Figma unchanged since spec approval — the code regressed."*
*Output:* QA's snapshot-review decision becomes evidence-backed in 30 seconds instead of a
"ask the designer" cycle.

### Flow R4 — Figma-side change detection (the mid-sprint drift catcher)
*Invoked by:* Ada or Cody, on a periodic basis (e.g. nightly or before standup) or on demand.
*Trigger:* Any Story spec in `design_approved`, `implemented`, or `merged` status whose
`ux:` block references a Figma frame.
*AI action:* Query the Figma MCP for each referenced frame's last-modified timestamp and
diff vs the frame snapshot the spec was approved against. For any non-trivial change,
append a Figma-side entry to the Story spec's `spec_sync_log`:

```
2026-05-12  figma-drift  US-1234  Figma node abc123 modified by alice@accenture.com.
            Change summary: error state border color updated from #B00020 to #C62828;
            new "retry" CTA added below error message.
            Reviewer action: TL to assess whether this is a Phase 02 re-review trigger.
```

The Tech Lead then decides:

- **Trivial** (color tweak, copy fix, no new state): Update the spec UX section in place,
  refresh Playwright snapshots, ship in the next PR.
- **Non-trivial** (new state, removed CTA, contract-breaking visual change): Re-trigger
  Phase 02 Design approval for the affected sections. Pause downstream Phase 03 work on the
  affected ACs.

This is the framework's defence against "design drifted away from approved spec and code
silently kept the old version." It mirrors the dev-side spec_sync flow — same vocabulary,
different trigger origin.

### Flow R5 — Design→Code handoff (Figma variables → code design tokens → component scaffolding)
*Invoked by:* Cody (Coding buddy), with Faye supplying the token source, when a spec with UI
scope moves into implementation.
*Trigger:* The design system's tokens live as Figma variables/styles and need to reach code so
generated components consume the same values the designer approved.
*This is the read-side pair of Flow W4 — Design token management.* W4 creates and maintains the
tokens **in Figma**; R5 brings those same tokens **into code** so design and implementation stay
on one source of truth.
*AI action:*

- Query the Figma MCP (`get_variable_defs`) for the frame's variables/styles — colors, spacing,
  typography, radii — and export them to a platform-neutral tokens source.
- Bridge Figma variables/styles → code design tokens with **Style Dictionary** (open-source):
  transform the platform-neutral source into the project's target format — CSS custom
  properties, SCSS, or TS — so one token definition feeds every build.
- Hand off to Cody to scaffold components/screens against the tokens, reusing the project's
  **own existing design system / component library** (framework-agnostic — whatever the project
  already uses). If the project has no component library, Cody builds primitives directly from
  the exported tokens.
- Front-end unit-test handoff: generated components get unit tests via the project's runner
  (**Vitest or Jest**) per the `sdlc-stack-typescript-frontend` skill — read only the topic files the
  change touches; if `stack` doesn't list typescript-frontend, the core's "Mandatory triggers", stack row applies (read
  `framework/guidelines/typescript-frontend.md` directly) — and hand the test scoping to Tess (the
  `sdlc-write-tests` skill).

*Output:* Scaffolded components whose colors, spacing, typography, and radii resolve from the
approved Figma tokens — not hand-copied values — with unit tests scoped for the project runner.

## Figma Linking
- Every UX requirement references a **Figma node ID**, not a screenshot. Format:
  `figma://file/<file-key>/<page>?node-id=<node>`
- Never embed PNGs as the source of truth. PNGs are for slides only.
- If Figma isn't ready, propose `figma: pending` for the AC; on the designer's yes write it in the `ux:`
  block and block the spec at review.
- For each linked frame, capture: viewport size assumed, breakpoint (mobile / tablet / desktop), and interaction state (default, hover, focus, error, loading, empty, disabled).
- The AI uses the Figma MCP to *read* the linked frame; the spec stores the node ID, not the
  frame contents. Frame contents may change; the spec captures the version pin via the
  `figma_snapshot_ref` field below.

## UX Spec Template (subsection inside `specs/US-####.md`)

```yaml
ux:
  figma:
    file: <key>
    primary_frame: <node-id>
    figma_snapshot_ref: <last-modified-timestamp-at-spec-approval>   # pinned by Figma MCP
    states_covered: [default, hover, focus, error, loading, empty]
  components:
    - name: OrderConfirmDialog
      reuses: <design-system component or "new">
      props: [orderId, total, customerName]
  interactions:
    - trigger: click "Confirm order"
      response: optimistic UI → spinner → success toast OR inline error
  copy:
    - id: confirm.title
      en: "Confirm your order"
    - id: confirm.error.declined
      en: "Payment declined. Try a different card."
  accessibility:
    - WCAG 2.2 AA target
    - keyboard: full flow operable without mouse
    - screen-reader: aria-live for spinner, aria-describedby on error
    - color contrast: ≥ 4.5:1 for body, ≥ 3:1 for large text
    - focus: visible focus ring on every interactive element
  responsive:
    breakpoints: [320, 768, 1024, 1440]
    behavior: stacked < 768; side-by-side ≥ 768
```

## Accessibility
Every UX spec asserts at minimum:
- WCAG target level (default **2.2 AA**).
- Keyboard operability (no mouse-only flows).
- Screen reader behavior for dynamic regions (`aria-live`, `aria-busy`, `aria-describedby`).
- Color contrast ratios.
- Visible focus indicators.
- Reduced-motion alternative for any non-essential animation.

a11y violations discovered in QA become spec gaps, not afterthoughts.

## Handoff Checklist
Before the spec leaves Requirements:

- [ ] Figma frame linked by node ID, not screenshot.
- [ ] All interaction states covered (default/hover/focus/error/loading/empty/disabled).
- [ ] Copy strings have IDs (so i18n can wire them up).
- [ ] Component identified as **reused** (existing design-system) or **new** (justify).
- [ ] Typography, icons, and CTA labels match the design system and the active requirement.
- [ ] Content consistency: every copy string / label / value is for the **active** use case —
      nothing carried over from a reference or a different use case.
- [ ] Accessibility section filled in.
- [ ] Responsive behavior described per breakpoint.
- [ ] Visual regression baseline planned (Playwright snapshot or equivalent).

## Anti-Patterns
- "See Figma" with no node ID.
- Only the happy-path frame linked; error / empty / loading missing.
- Accessibility section skipped.
- Component invented when an equivalent already exists in the design system.
- Copy embedded in prose instead of as IDed strings.
- Content copied from a reference / a different use case instead of generated from the active item.
- Generating screens before confirming understanding (skipping Designer Review Mode).
- Hard-coded hex / rgb values instead of design tokens.
- Skipping interaction states ("we'll add error states later").
- Populating the spec's `ux:` block before the designer has reviewed the frames.
- Attempting write operations on the Desktop MCP (switch to the Remote MCP, or stay audit-only).

## Artifact sync after UX work

After generating or updating UX specs and the user approves, offer to commit and push:

- `specs/US-####.md` — the spec with the populated `ux:` block
- `framework/agents/memory/_lessons/*.md` — UX or design-system lessons

Follow the `sdlc-sync-artifacts` skill (Artifact sync). Engineers and QA need the UX spec to
implement and validate — push before handoff.
