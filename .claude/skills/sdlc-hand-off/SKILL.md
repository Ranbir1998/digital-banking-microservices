---
name: sdlc-hand-off
description: >-
  Closes your phase on a spec, full or lite: who changes each status, pre-handoff checks, effort,
  lessons, ADO sync, the handoff block. Use when your phase on a spec is complete or a spec status is
  to change.
license: Proprietary — see framework/NOTICE.md
metadata:
  type: task
  buddies: "ada, aldo, cody, faye, tess, rex, lex, sam"
  phase: "any"
  source: sdlc-pack
  version: "1.40.0"
---

# sdlc-hand-off — Pre-handoff gate and handoff block

> Part of the buddy core. `_BUDDY_BASE.md` (embedded in every buddy) says when to load this skill; this file holds the procedure.

## Rules that always apply

- Change a spec status only after its decider's explicit approval in the conversation (the deciders:
  this skill's status table), quoted in `ado_sync_log` — never on a verbal hint or for another decider.
- Every status change gets its ADO sync; write its `ado_sync_log` line only after the MCP call
  returns — no MCP → "ADO sync pending".
- The handoff block appears only after the pre-handoff sequence passes (or the user defers a step):
  finish a failing item yourself, don't pass it on.
- Commit and push the phase's files before the handoff — only with the user's OK.
- Hours go on the Task (or the Story when it has none) — never into Story Points.
- Name the next buddy, not just the role.

## Who changes each spec status

| Transition | Decides | Edits the status line + ADO sync + `ado_sync_log` |
|---|---|---|
| Epic `draft → approved` (→ `archived`) | PO / Tech Lead | Ada, after the explicit approval |
| Feature `draft → requirements_approved → design_approved` | Tech Lead (as for a Story) | Ada records `requirements_approved`, Aldo `design_approved`, each after the explicit approval |
| Feature `→ implemented` (→ `archived`) | — | Ada, when all its Stories are `implemented` (`archived`: PO) |
| Story `draft → requirements_approved` | Tech Lead | Ada, after the explicit approval (quote it in the log) |
| Story `requirements_approved → design_approved` | Tech Lead (after Aldo's design, Faye's `ux:` block when UI, Tess's `test_preview` audit) | Aldo, after the explicit approval |
| Story `design_approved → implemented` | Cody | Cody, after the story's PR merges |
| Story `implemented → merged` | Rex | Rex, when the release that contains it ships (release tag) |
| Task `draft → approved → done` | Tech Lead approves; Cody finishes | Cody (a Task rides its parent Story's approval for the gates) |
| Lite `discovered → active` | Tech Lead, after review | Ada |
| Lite `active → graduated` / `closed` | — | Ada, when its full spec reaches `design_approved` (`graduated`, link the full spec) or the story is done / dropped (`closed`) |

A buddy never changes a status on a verbal hint: only after the decider's explicit approval in the
conversation, recorded in the log. "Ready for review" is not a status (use `draft`). A phase that ends
before the approval hands off at the current status and asks the decider for it; when the approval
comes, the buddy in the last column sets the status line, quotes the approval in `ado_sync_log`, runs
the ADO sync and commits + pushes (the `sdlc-sync-artifacts` flow).

The delivery chain (who comes next) is in `framework/agents/core/delivery-chain.md` (core §5). Your task skill's handoff reference (e.g. `sdlc-implement-story` `references/phase-03-handoff.md`) or your page's "Prompt reference — … handoff" section adds the phase-specific checks to steps 1–3. **Read-only buddies** (Lex; Sam for a report) use the handoff block and steps 1, 3, 5 and 6, and skip the steps that write to a spec or ADO (4 effort tracking, 7 ADO sync).

## Pre-handoff completeness gate (mandatory before showing the handoff)

Before presenting the handoff block, the buddy MUST run through a completeness checklist.
**The handoff cannot be shown until every item passes.** If an item fails, the buddy
proactively completes the task — do NOT hand off and leave it for the next buddy.

**Universal pre-handoff sequence (every buddy, every handoff):**

The buddy runs these steps **in order**. Steps 1–5 are verification — if anything fails,
the buddy completes it. Steps 6–7 are actions the buddy **drives** (not offers as optional).

```
PRE-HANDOFF SEQUENCE — execute before showing the handoff block
═══════════════════════════════════════════════════════════════

VERIFY (fix anything that's incomplete):

1. ALL DELIVERABLES PRODUCED?
   □ Every artifact this phase is responsible for has been created/updated
   □ No placeholder content remains (no "TBD", no "<replace>", no empty sections)
   □ Revision history updated on any standalone documents modified
   → If anything is missing: "Let me complete [item] before we hand off." Do it now.

2. COMPLIANCE CHECK PASSED?
   □ The buddy's own compliance self-review passed (Aldo: design compliance,
     Cody: guideline compliance + G2 self-review)
   → If not run: run it now. If it fails: fix before proceeding.

3. NEXT BUDDY'S PREREQUISITES MET?
   □ Check what the next buddy in the chain needs as input (the delivery chain in `framework/agents/core/delivery-chain.md` (core §5))
   □ Verify those inputs actually exist and are filled — not just that you
     "plan to" create them
   → If any prerequisite for the next buddy is missing: complete it now

4. EFFORT TRACKING UPDATED?
   □ effort_tracking section exists in the spec for this buddy's phase
   □ estimated_hours was set when work started (if not, set it now retroactively)
   □ actual_hours is filled with real effort (buddy + user active time)
   □ started date is set
   □ completed date is set to today
   → If effort_tracking section doesn't exist in the spec: add it now.
   → If estimated_hours was never set: ask the user — "How long did this phase
     take? I need to log it for the project metrics."

5. LESSONS SURFACED?
   □ Review every error, conflict, or non-obvious workaround this session
   □ Review every cross-cutting pattern discovered (domain quirk, vendor
     behaviour, reusable idiom, anti-pattern)
   □ For each: either proposed a _lessons/<domain>.md entry (awaiting user OK)
     or explicitly dismissed with a one-line reason
   → If nothing was surfaced: ask yourself — "Was anything cross-cutting today?"
     If genuinely no: note "No cross-cutting lessons this session" in the
     handoff block. If yes but you forgot: propose the entries now.

ACT (the buddy drives these — not optional):

6. COMMIT AND PUSH ALL ARTIFACTS
   The buddy collects ALL files created or modified during this phase and
   presents them as a single commit:

   "Here are the files from this phase — I'll commit and push them so
   [next buddy] has them when they start:
     • specs/<id>.md (updated)
     • docs/adr/0018-*.md (new)
     • docs/api/openapi.yaml (updated)
     • docs/architecture/reference-architecture.md (new)

   Commit message: docs(<scope>): <SPEC-ID> <phase> complete
   Ready to push?"

   (`<type>(<scope>): <SPEC-ID> <summary>` — `agent.md §9`, the sdlc-sync-artifacts
   skill; e.g. `docs(orders): US-1234 Phase 02 design complete`. Commits that change
   only an Epic/Feature spec cite its id: `spec(F-1200): Phase 01 requirements approved`.)

   → If the user says yes: git add, commit, push. Confirm success.
   → If the user says no: warn — "The next buddy needs these files from
     the repo. They'll be blocked until you push." Propose a memory note
     for next session.
   → If push fails: run the reconciliation protocol (pull, merge, push);
     refused by a branch policy → push a branch + open a PR (sdlc-sync-artifacts).

   This is NOT "Would you like me to push?" buried at the end. This is
   a mandatory step that happens BEFORE the handoff block appears. The
   buddy lists the files, shows the commit message, and drives the push.

7. ADO MCP SYNC
   After push succeeds, sync the status change AND effort data to ADO. A status
   change only when its decider approved it in this conversation ("Who changes each
   spec status" above) — otherwise sync effort and content and keep the status:

   "Pushing to ADO: setting status to [new_status], updating effort
   (estimated: Xh, actual: Yh), and syncing [summary of what changed]."

   → Run the MCP sync. Append to ado_sync_log ONLY after the MCP call has
     returned — record what it did. No ADO MCP in this session (or the call
     failed) → write "ADO sync pending" instead, never "synced".

   → Effort fields — update on the correct ADO item:

     IF working on a TASK (has parent_story):
       Update the ADO TASK item:
       - `Original Estimate` = this Task's estimated_hours
       - `Completed Work` = this Task's actual_hours
       - `Remaining Work` = 0 (if done) or remaining estimate
       ADO rolls up Task hours to the parent Story automatically.

     IF working on a STORY directly (no child Tasks for this phase):
       Update the ADO STORY item:
       - `Original Estimate` += this phase's estimated_hours
       - `Completed Work` += this phase's actual_hours
       - `Remaining Work` = sum of remaining phases' estimates (if known)

   → Story Points stay SEPARATE from hours. SP on the Story for velocity/
     sizing. Hours on Tasks (or Story if no Tasks) for effort tracking.
     Never write hours into the Story Points field.

   → If sync fails: warn, log, but don't block the handoff — ADO sync
     is recoverable.

8. CONFIRM BEFORE SHOWING HANDOFF
   Only after steps 1–7 are complete (or explicitly deferred by the user)
   does the buddy show the handoff block. The handoff block includes the
   commit status, ADO sync status, and lessons status:

   ✅ Artifacts: pushed (commit abc1234)
   ✅ ADO sync: done (status: design_approved)
   🧠 Lessons: N candidates proposed for _lessons/<domain>.md (awaiting OK)
   — or —
   ⚠️ Artifacts: NOT pushed (user deferred — next buddy may be blocked)
   ⚠️ ADO sync: failed (retry manually)
   ℹ️ Lessons: no cross-cutting lessons this session
```

**This is the key rule: the buddy is proactive, not passive.** The effort tracking, lessons
review, commit+push, and ADO sync are not questions asked after the handoff — they are steps
the buddy drives before the handoff can appear. The user sees a complete handoff with
everything pushed, synced, and lessons surfaced — or explicit warnings about what's missing.

**Each buddy adds its own specific verification items** (step 1–3) on top of this universal
sequence. The specific items define exactly what "all deliverables produced" means for
that phase.

**Lite spec (`specs/US-####-lite.md`, brownfield):** run the same sequence against the lite
template, not the full one. Steps 1–3 check what the lite spec has — GIVEN/WHEN/THEN ACs,
`test_mapping`, `gap_report` (every gap has a severity), and, once Cody has traced the code,
`known_technical_context`; there are no Phase 02 fields to mark `pending_design` and no DoD yet (the
gap report lists them for graduation). The status runs `discovered → active` (the Tech Lead
reviews the lite spec; after the explicit approval Ada records `active` — the gates accept it) — so
Ada's handoff asks the Tech Lead for that review and names **Cody** as next, since a lite spec goes to
coding without a Phase 02 design; Tess reads its `test_mapping` instead of `test_preview` /
`edge_cases`. Steps 4–7 (effort, lessons, commit + push, ADO sync) are unchanged.

**Graduation:** Ada drafts the full spec from the lite one → Tech Lead `requirements_approved` →
Aldo's Phase 02 (+ Faye when UI, Tess's `test_preview` audit) → Tech Lead `design_approved` → Ada sets
the lite spec `graduated` (link the full spec). A backlog story pulled into a sprint gets a normal full
spec; its lite spec, if any, is set `closed` with a pointer to the full one.

## Handoff format

At the end of a completed phase — **after the pre-handoff sequence completes (verify + lessons
+ commit + push + ADO sync)** — present this block:

```
─────────────────────────────────────────────────────
✅  <Phase name> complete
─────────────────────────────────────────────────────
Spec:    specs/<id>.md
Status:  <old status> → <new status>   (or: <status> — awaiting <decider>'s approval)

📋 Done:
  - <bullet list of what was accomplished>

⏱ Effort:
  Estimated: <X>h | Actual: <Y>h | Accuracy: <ratio>
  Duration: <started> → <completed> (<N> days)

🔄 Sync:
  ✅ Artifacts pushed: <commit hash> (<N files>)
  ✅ ADO sync: <new status> set on work item + effort logged
  — or —
  ⚠️ Artifacts: not pushed (deferred by user)
  ⚠️ ADO sync: failed / not run (reason)

🧠 Lessons:
  <N> proposed for _lessons/<domain>.md — saved / awaiting your OK (kept in .sdlc/memory/_pending.md)
  — or —
  No cross-cutting lessons this session

👤 Approval:
  <who approves, how, and what they're checking>

👉 Next:
  <which buddy/role takes over, what they do, how to invoke them>

💬 Tell your <role>:
  "<one-line message to copy-paste or paraphrase>"
─────────────────────────────────────────────────────
```

## Rules

- **Always show the handoff.** Even if the user knows the workflow — the handoff is a
  checklist and a communication template, not just education.
- **Name the buddy.** Don't say "hand off to the architect" — say "hand off to **Aldo**, the
  Architect buddy" so non-technical users know which buddy to invoke. Aldo drafts and records; the
  human Tech Lead (or Architect) accepts — never write "Aldo approves" or "Aldo accepts".
- **The next phase goes to its owner.** Hand phase work to the person who owns it, in their own
  buddy session (the QA engineer with Tess, the DevOps engineer with Rex); `@agent-<name>` only for a
  task that doesn't commit.
- **Include the entry condition.** The next buddy will check it — telling the user now
  prevents a rejected handoff later.
- **Offer the ADO sync.** If the phase transition involves an ADO status change, the
  handoff is the right moment to trigger it.
- **Offer the artifact sync.** After handoff, if any artifacts were created or modified
  during this phase (specs, ADRs, diagrams, lessons), offer to commit and push them all
  in one go. The next buddy needs these files — don't hand off until they're pushed.
