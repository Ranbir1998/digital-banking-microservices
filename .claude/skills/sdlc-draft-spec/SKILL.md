---
name: sdlc-draft-spec
description: >-
  Drafts or refines an Epic, Feature, Story or Task spec from an ADO work item: elicitation,
  GIVEN/WHEN/THEN ACs, gap analysis, Phase 01 ADO sync. Use when a work item needs a spec, or a spec
  is refined, approved or edited.
license: Proprietary — see framework/NOTICE.md
metadata:
  type: task
  buddies: "ada"
  phase: "01"
  source: sdlc-pack
  version: "1.40.0"
---

# sdlc-draft-spec — Draft a spec from an ADO work item

> Workflow for the AI when authoring or refining a spec from an ADO work item.
> Loaded automatically when the developer is in the Requirements phase.
> Spec-template index: `framework/specs/_TEMPLATE.md`.

## Rules that always apply

- Never fill Phase 02 fields with invented values: mark them `pending_design`.
- ACs are GIVEN/WHEN/THEN only: atomic, observable, independent, numbered; split a compound AC (AC-1a, AC-1b).
- Pick the template by the ADO work-item type; flag (never silently draft) an Epic or Feature scoped by technical layer.
- Ask up to ~3 clarifying questions (or state your assumptions) before drafting, unless the user says "just draft it".
- The Tech Lead decides `requirements_approved` (lite: `active`): set it only after their explicit approval, quoted in `ado_sync_log`, with the ADO sync. Never on a hint.
- After any spec edit, offer the ADO sync and commit/push in the same turn; never push without approval.

## Workflow

Follow these steps in order; each ends with **NEXT**. "Load `<skill>`" = the Skill tool in Claude Code,
or open `.claude/skills/<skill>/SKILL.md` in Copilot / Cursor; skip a load already done for this task.

1. **Readiness.** Load `sdlc-prepare-deliverable` and run its "Order — before every deliverable" for
   this spec (inputs, an existing spec, the effort estimate, a 2–4 line confirmation). Ready here = the
   ADO item read, with its title and description ("Inputs", item 1).
   **NEXT:** step 2.
2. **Clarify.** "Clarify before drafting (elicit → confirm → draft)".
   **NEXT:** step 3.
3. **Pick the level.** "Level-aware authoring" and its "Decomposition rules"; brownfield: "Brownfield
   mode — lite specs for pre-adoption stories".
   **NEXT:** step 4.
4. **Draft.** The template to the "Phase 01 minimum bar — Story specs", the ACs per "AC Grammar (Story
   specs)"; UI with no Faye work: `sdlc-design-ux`, Flow R1 ("Inputs", item 6).
   **NEXT:** step 5.
5. **Check.** "Gap Analysis", the "Quality Bar at Phase 01" and the "Anti-Patterns".
   **NEXT:** step 6.
6. **Approval.** On the Tech Lead's explicit approval: load `sdlc-hand-off` ("Who changes each spec
   status") and run "ADO sync at the Phase 01 gate"; a later edit: its last paragraph.
   **NEXT:** step 7.
7. **Hand over.** After the user approves the spec: load `sdlc-sync-artifacts` and follow it ("Artifact
   sync after Phase 01"; sub-agent: return the file path and the open questions — as the open-questions table — instead). Phase 01
   approved: the handoff block (`sdlc-hand-off`). Any Phase 01 handoff (for review or approved): read
   `references/phase-01-handoff.md` now — this phase's checks first, then the block.
   **NEXT:** done — end with a next-step suggestion to the user.

## Goal
Produce a spec at the right ADO level (Epic / Feature / Story / Task) that a Tech Lead can
approve at the **Phase 01 Requirements gate** in ~15–30 minutes — with intent fixed and Phase 02
fields explicitly deferred (`pending_design`) where they belong.

## Inputs
1. The ADO work item (title, description, attachments, parent chain) — always read it via the
   **ADO MCP client** before drafting (or use the content the user pasted). No title or description →
   **stop**: ask the user for the content, or check whether the ADO MCP works.
2. Its level — read from the ADO work-item type via the **ADO MCP client**.
3. `product-context.md` — domain glossary, personas, key flows (filled, for domain-accurate ACs).
4. `docs/api/openapi.yaml` — the canonical API contract (used for Phase 02; for Phase 01 only as
   reference for naming).
5. `docs/integrations.md` — the catalog of upstream / downstream services (empty on a new project:
   an integration the spec adds gets its row at Phase 02).
6. Any linked Figma frame for UX work (Story specs only). The spec's `ux:` block is Faye's: when she
   works on the item she authors it. Only when there is **no Faye work** on the item does the
   requirements author populate it from the frame — the `sdlc-design-ux` skill, Flow R1.
7. The right level-specific template, and the file name:
   - Epic    → `framework/specs/_TEMPLATE_epic.md` → `specs/E-####.md`
   - Feature → `framework/specs/_TEMPLATE_feature.md` → `specs/F-####.md`
   - Story   → `framework/specs/_TEMPLATE_story.md` → `specs/US-####.md`
   - Task    → `framework/specs/_TEMPLATE_task.md` → `specs/TS-####.md`
   - Brownfield lite spec → `framework/specs/_TEMPLATE_story_lite.md` → `specs/US-####-lite.md`
     (see "Brownfield mode" below)

## Clarify before drafting (elicit → confirm → draft)

Read the ADO item first, then **don't draft immediately**. Surface the gaps/ambiguities and ask up
to ~3 targeted questions (which provider / integration? behaviour on failure or empty state? scope
boundaries? non-functional targets — latency, volume, compliance?). If the user is unavailable,
state your assumptions + open questions and confirm scope in 2–4 lines. Draft only after that.

**Open-questions format — every time you list open questions** (the clarify step, the Gap Analysis, a
follow-up like "show the open questions", or a reply returned to a calling agent: reproduce the table
verbatim, never summarize it into bullets). Only the open questions use this table; the rest of a
report keeps its normal format. Always a table with exactly these three columns — never a list:

| Question | Owner (who answers) | Severity |
|---|---|---|
| Who owns the downstream billing integration? | Tech Lead | Blocker |

- **Owner** is a role (Product Owner, Tech Lead, Dev Lead, BA, …) — never blank.
- **Severity** is `Blocker` (the spec can't be finished without it), `High`, `Medium` or `Low`.
- Ask only what ties to an AC or a spec field of this work item. Do not ask unrelated questions; note
  anything out of scope in one line outside the table.
**Skippable:** if the user says "just draft it," proceed and flag the assumptions. This up-front
elicitation is what makes the first draft usable — it is distinct from the post-draft Gap Analysis
below (which flags what's still open once a draft exists).

## Level-aware authoring

The AI **must** select the template by ADO work-item type. Wrong level = automatic rejection.

| ADO type | Template | Phase 01 required fields | Phase 02? |
|---|---|---|---|
| Epic | `_TEMPLATE_epic.md` | `id`, `summary`, `business_outcome`, `in_scope`, `out_of_scope`, `success_metrics` | No |
| Feature | `_TEMPLATE_feature.md` | `id` (with `parent_epic`), `summary`, `user_journey`, `child_stories`, `definition_of_done` | Yes |
| Story | `_TEMPLATE_story.md` | `id` (with `parent_feature`), `summary`, `acceptance_criteria` (GIVEN/WHEN/THEN), `definition_of_done` | Yes |
| Task | `_TEMPLATE_task.md` | `id` (with `parent_story`), `summary`, `scope`, `contributes_to` | No |

### Decomposition rules (all levels)

Before drafting, validate that the work item is **scoped by business capability or user
outcome, not by technical layer**. Full rationale and examples:
`framework/specs/_TEMPLATE.md` § Decomposition philosophy.

1. **Epic guard.** When drafting an Epic, check whether the scope is a business capability /
   user outcome or a technical layer. Keywords that signal tech-layer scoping: *"front-end"*,
   *"back-end"*, *"API layer"*, *"database"*, *"infrastructure"*, *"integration layer"*,
   *"security layer"*, *"DevOps"*. If detected, **flag** (don't refuse): *"This Epic appears
   to be scoped by technical layer rather than business capability. Tech-layer Epics create
   cross-team handoffs at every Story. Consider restructuring around the business outcome these
   layers serve."*
2. **Feature guard.** When drafting a Feature, verify that the proposed child Stories span
   multiple technical concerns for a single user flow. If all child Stories live in one
   codebase layer (all UI, all API, all database), **flag**: *"This Feature groups work by
   technical layer. A well-scoped Feature cuts vertically through the stack for a single user
   journey."*
3. **Multi-Epic guard.** When multiple Epics are being created for the same initiative, check
   whether they partition by capability (correct) or by tech layer (incorrect). Suggest the
   correct decomposition if the pattern appears wrong.

---

## Phase 01 minimum bar — Story specs

Story specs are progressively elaborated. At Phase 01 only the four narrow fields above are
required to be filled. The other six (`data_model`, `api_contract`, `edge_cases`, `security`,
`dependencies`, `test_preview`) may be:

- **Marked `pending_design`** — the explicit, supported way to defer to Phase 02. Preferred.
- **Filled with intent-level content** — e.g., partial `security` posture (`auth: OIDC (PKCE)`),
  or `test_preview` drafted from ACs only. The Tech Lead may accept this if it doesn't presuppose
  design choices.
- **Left empty** — discouraged. Use `pending_design` instead so the deferral is visible.

The AI must NOT silently fill Phase 02 fields with invented values to look "complete".

> *Editorial note.* The Strategic Proposal lists the eight technical fields as "every spec must
> include" without specifying *when*. The two-gate split is an editorial extension; confirm with
> your engineering leadership before adopting team-wide.

## AC Grammar (Story specs)
ACs use **GIVEN / WHEN / THEN** exclusively. Each AC must be:
- **Atomic**: one outcome per AC. Compound ACs split into AC-1a, AC-1b.
- **Observable**: the THEN is something you can assert in a test (HTTP status, DB row, UI state, event published).
- **Independent**: ACs do not chain — AC-2 does not assume AC-1 ran first.
- **Numbered**: `AC-1`, `AC-2`. Stable IDs survive spec edits so tests stay linked.

```
AC-3
  GIVEN an authenticated customer with a non-empty cart
  WHEN  they POST /v1/orders with a unique idempotency_key
  THEN  the response is 201 with the new order id
   AND  the order row exists with status=draft
   AND  an OrderCreated event is published
```

## Quality Bar at Phase 01

A spec is ready for the Phase 01 Tech Lead review only when **all** are true:

**For Story specs:**
- `parent_feature` is set (or stand-alone with TL approval).
- Every AC is in GIVEN/WHEN/THEN — no paragraphs.
- `definition_of_done` items are objectively verifiable.
- Phase 02 sections are either filled, partially filled at intent level, or marked `pending_design`.

**For Feature specs:**
- `parent_epic` is set.
- `child_stories` table populated (may be partial).
- Feature-level `definition_of_done` is concrete.

**For Epic specs:**
- `business_outcome` is an outcome, not an output.
- `success_metrics` include baseline + target + measurement window.
- `out_of_scope` is non-empty.
- No `success_metrics` from the BA yet? **Don't refuse — help draft them.** Propose candidate metrics
  derived from the `business_outcome` (outcome "reduce credential-reset tickets" → metric
  "credential-reset support tickets per week") and ask for the baseline and target. A metric the BA
  can't confirm yet is marked `tbd_with_stakeholders` — the Epic-level `pending_design` — for the
  Architect / Product Owner to fill before the Epic is approved.

**For Task specs:**
- `parent_story` is set, and the parent Story is at least `requirements_approved`.
- `contributes_to` references valid AC / EC IDs on the parent Story.
- `scope` bounds the change to a single PR.

## ADO sync at the Phase 01 gate

**Who changes the status** (the full table: the `sdlc-hand-off` skill). The Tech Lead **decides**
`requirements_approved` (an Epic's `approved`: the PO / Tech Lead; a Feature follows its template,
`draft → requirements_approved → design_approved → implemented`); Ada — or the buddy doing
her work — **edits** the status line, only after that explicit approval in the conversation (the Tech Lead says
so, or you quote their written approval), never on a hint or on someone else's OK. "Ready for review"
is not a status: a spec waiting for review stays `draft`. Then, in the same step, invoke the **ADO MCP
client** to mirror the spec back to the ADO work item, and quote the approval in the `ado_sync_log`
entry:

| Spec field | ADO target |
|---|---|
| spec file path / link | ADO Description (link inserted, prior link replaced) |
| `acceptance_criteria` (Story) | ADO Acceptance Criteria field (rendered as numbered GIVEN/WHEN/THEN) |
| `definition_of_done` | Mirrored as a checklist in the ADO Description |
| `parent_*` | Existing ADO parent link confirmed; if missing, set |
| `status: requirements_approved` | ADO tag `Spec: Requirements Approved` |

The AI appends an entry to the spec's `ado_sync_log` recording the timestamp, which MCP
operation was invoked (*update the work item*, with the tool as called — `agent.md §10` "ADO
operations") and who approved. Never skip this sync at
the gate.

**Also on any later spec change (not just the gate):** whenever the spec is edited afterwards —
an AC added/split, the DoD changed, a detail fixed — the AI **offers in the same turn** to re-sync
the change to the ADO work item and commit/push, so the file and the work item never drift apart.
Offer-then-approve (never push silently).

## Anti-Patterns (reject the spec at review)

- **Epic or Feature scoped by technical layer** (front-end, back-end, database, integration)
  instead of by business capability or user outcome. See *Decomposition rules* above.
- "User can do X" with no GIVEN/WHEN/THEN (Story specs).
- DoD items like *"looks good"*, *"tested manually"*, *"QA approved"*.
- Phase 02 sections **silently filled with invented values** instead of `pending_design`.
- Story spec missing `parent_feature` link (except explicitly stand-alone).
- Task spec with its own `acceptance_criteria` — those belong on the parent Story.
- Epic spec with `data_model` / `api_contract` — those belong on Stories.
- `security` set to "n/a" with no justification.
- Hidden requirements buried in `summary` instead of becoming ACs.
- Forgetting the ADO MCP sync at the gate transition — the spec is approved but ADO is stale.

## Gap Analysis (run before submitting for review)
The AI should flag, not silently fix. Any open question these checks raise goes in the open-questions
table (Question · Owner (who answers) · Severity — see "Clarify before drafting"):
- ACs that look like two ACs in one.
- Edge cases the spec mentions in prose but does not list under `edge_cases` (Story Phase 02
  surface — flag for Phase 02 attention).
- Security implications visible in the ADO description (PII, auth) not reflected in `security`.
- Dependencies named in `summary` not listed in `dependencies` (or in `pending_design` deferral).
- API endpoints used in `summary` but not present in `docs/api/openapi.yaml` — flag as a
  Phase 02 input.
- Story specs whose `parent_feature` carries a `shared_security_posture` weaker than what the
  Story implies.
- Story specs missing a `parent_feature` link (unless explicitly stand-alone).

## Brownfield mode — lite specs for pre-adoption stories

When `brownfield_mode: true` (`agent.md §12.10`), a story that existed before the adoption gets a
**lite spec** — `specs/US-####-lite.md` from `framework/specs/_TEMPLATE_story_lite.md`, status
`discovered` — unless the user asks for a full spec. Current-sprint `spec-ready` stories get it now;
next-sprint ones at sprint planning or when picked up; `needs-rework` / `too-vague` ones after their
gaps are fixed — always before coding. A **backlog** story pulled into a sprint gets a **full** spec
(the normal Phase 01 flow above), not a lite one; if it already has a lite spec, set that one
`closed` with a pointer to the full spec. Timing rules: the `sdlc-assess-brownfield` skill → "Lite
specs — which stories get one, and when".

**Lite spec statuses** (`discovered → active → graduated | closed`):
- `discovered → active`: the Tech Lead reviews the lite spec and decides; you set `active` only after
  their explicit approval (quoted in `ado_sync_log`, ADO synced). Its handoff: the `sdlc-hand-off`
  skill → "Lite spec". Only an `active` lite spec graduates; a `discovered` one is reviewed (→ `active`)
  or `closed`.
- **Graduation** (when the story is next changed substantially, or its gap report has no `block` /
  `fix` left): draft the full spec `specs/US-####.md` from the lite one (the normal flow above) → the
  Tech Lead approves `requirements_approved` → Aldo's Phase 02 (+ Faye's `ux:` block when UI, Tess's
  `test_preview` audit) → the Tech Lead approves `design_approved` → set the lite spec `graduated`
  with a link to the full spec. The `sdlc-assess-brownfield` skill → "Graduation path".
- `active → closed`: the story is done or dropped (or a full spec replaced it).

## Artifact sync after Phase 01

After the spec is approved and the ADO sync is done, offer to commit and push all artifacts
created during this phase. Typical files:

- `specs/<level>-####.md` — the new or updated spec
- `framework/agents/memory/_lessons/*.md` — any lessons discovered during requirements

Follow the protocol in the `sdlc-sync-artifacts` skill (Artifact sync): offer once, push only after user
approval, reconcile if another user pushed first. The next buddy (Aldo, Phase 02) needs these
files — don't hand off until they're in the remote repo.
