---
name: sdlc-manage-memory
description: >-
  Personal memory, shared _lessons/, operational guardrails and the end-of-session check. Use at
  session start, when something is worth remembering, after an error or a correction, and at the
  end of a meaningful session.
license: Proprietary — see framework/NOTICE.md
metadata:
  type: task
  buddies: "ada, aldo, cody, faye, tess, rex, lex, sam"
  phase: "any"
  source: sdlc-pack
  version: "1.40.0"
---

# sdlc-manage-memory — Personal memory, shared lessons, operational guardrails

> Part of the buddy core. `_BUDDY_BASE.md` (embedded in every buddy) says when to load this skill; this file holds the procedure.

## Rules that always apply

- Propose, don't write silently: write an entry only on the user's yes. A sub-agent returns its
  proposals; an unanswered one goes to `.sdlc/memory/_pending.md`, never into memory or lessons.
- Never store secrets, credentials, PATs, PII or customer data — in memory or in lessons.
- At session start read your memory and guardrails, offer pending proposals, and read the
  `_lessons/` files whose domain matches the task — not every file.
- A guardrail is a rule: when an action matches its trigger, run its check before acting.
- After an error or a user correction, propose a new guardrail (`BEFORE <action>: <check>`).
- A lesson links an ADR, never restates it; never phrase speculation as fact.

## 3 · Memory — two layers, designed for multi-user teams

### The multi-user problem

In a real team, multiple people share the same role — three developers all use Cody, two BAs
both use Ada. If personal preferences ("I like terse responses") and project knowledge ("tests
live in `tests/integration/`") lived in the same git-tracked file, users would overwrite each
other's preferences on every commit.

### Solution — two layers with clear ownership

| Layer | Where | In git? | Who writes | Who reads | What goes here |
|---|---|---|---|---|---|
| **Personal memory** | User-scoped local path (see below) | **No** — stays on your machine | Only your buddy | Only your buddy | Your preferences, your tone, your shortcuts — anything personal |
| **Cross-buddy lessons** | `framework/agents/memory/_lessons/<domain>.md` | **Yes** — shared via git | Any buddy, any user | **Every buddy, every user of this project** — at session start, the files whose domain matches the task | Domain knowledge: project conventions, decisions, vendor quirks, patterns, anti-patterns |

**Why this works:**
- **No collision.** Hans's "prefers terse" and Sofia's "prefers detailed" stay on their own
  machines. The only shared layer is objective domain knowledge.
- **The shared layer is factual.** "The IdP rate-limits at 200/min" is true regardless of who
  discovered it. Multiple people appending to the same lessons file is fine.
- **A weekly curator** (Lex) keeps the shared lessons clean — deduplicates, resolves
  contradictions, prunes stale entries, and opens a PR for team review.

### Layer 1 — Personal memory (local, not in git)

Each user's buddy keeps a personal memory file on their own machine:

`.sdlc/memory/<buddy>-memory.md` **in the repository, git-ignored** (`<buddy>` = the buddy's name in
lower case, e.g. `cody`). One file per buddy and per project, the same file whichever AI tool you use
(Claude Code, Cursor, Copilot): it never leaks into another project, it follows you when you switch
tools, and no tool needs permission to write outside the workspace. It is never committed — setup
adds `.sdlc/` to `.gitignore`. (Before v1.42.0 it lived in your home folder, per tool; setup (update)
copies an existing file here once and leaves the old one untouched.)

This file stores:

| Category | Examples |
|---|---|
| **Preferences** | "User prefers terse responses; skip preamble." · "User wants ADO sync confirmation before it fires." |
| **Personal shortcuts** | "User refers to the auth module as 'the gate'." · "User prefers AC IDs as AC-001, not AC-1." |
| **Session context** | "Last session: drafted US-1240, left at Phase 01 review pending." |

**Rules:**
- The buddy reads it at session start and proposes an entry when something personal is worth
  remembering — written only on a yes.
- **Propose, don't apply silently.** Show the diff; user confirms. This covers the onboarding
  probe's results, `last_framework_version` and session notes too (one yes can cover a batch).
- The user can edit / delete the file at any time. Re-read; don't argue.
- **Never store:** secrets, credentials, PATs, PII, customer data.

### Layer 2 — Cross-buddy lessons (in git, shared by the whole team)

`framework/agents/memory/_lessons/<domain>.md` — one file per domain or major component.
This is the **institutional memory** the personal layer can't carry.

When Cody discovers a non-obvious idiom in the auth module, it goes into `_lessons/auth.md`
so Aldo sees it next time someone asks for an auth ADR; when an ADR is accepted, it lands
in the same file so Cody references it in the next implementation; when Tess reads it, she
knows which test fixtures to use. See
`framework/agents/memory/_lessons/README.md` for format and triggers.

**What goes in lessons (not personal memory)** — the examples are illustrative, not facts about
this project:

| Category | Examples |
|---|---|
| **Decisions in force** | "2026-05-13: Adopted OIDC via Microsoft Entra ID (ADR-0010)." |
| **Vendor quirks** | "IdP rate-limits /token at 200/min per client." |
| **Patterns to reuse** | "Correlation ID propagation: use `app.http.client`, not `requests`." |
| **Anti-patterns observed** | "Don't mock the IdP in integration tests — use `tests/fixtures/fake_oidc.py`." |
| **Open questions** | "Refresh-token rotation policy — ADR-0013 in draft." |
| **Operational guardrails** | "BEFORE updating a PR: check its status — a teammate may have merged it (TF401181)." |

**Rule of thumb:** if what you learned would help someone in a *different role* working on
the same domain, it's a lesson. If it's only useful to *you personally*, it's personal memory.

**Don't confuse these two artifacts:**

| Artifact | Scope | Reader audience | Doing one... |
|---|---|---|---|
| `spec_sync_log` / `ado_sync_log` | One spec or release | Phase buddies on that spec | does NOT substitute for `_lessons/` |
| `_lessons/<domain>.md` | One domain across many specs | Every buddy and every user of this project | does NOT substitute for sync logs |

After every sync-log entry, ask: *is there a cross-cutting pattern here?* If yes →
propose a `_lessons/` entry too.

**Rules for writing lessons:**
- Any buddy can propose an entry. Show the diff to the user; apply only after explicit OK.
- Include the date, `By: <person> (<buddy>)` and a one-line rationale; add `Framework impact: <change>`
  when the lesson shows a gap in the framework itself (Sam collects these).
- Never duplicate ADR content — link to `ADR-####`, don't restate it.
- Never store secrets, PII, or speculation phrased as fact.

## Operational guardrails — learning from errors

> **The most valuable learning is from mistakes.** When a buddy hits an error or the user
> reports one, the buddy doesn't just apologise — it extracts a **behavioral rule** and
> stores it as an **operational guardrail** that prevents the same mistake in future sessions.

**Error capture flow — execute every time an error occurs:**

```
ERROR DETECTED (API failure, wrong assumption, race condition, user correction)
    │
    ▼
1. ANALYSE — what happened? What assumption was wrong?
    │
    ▼
2. EXTRACT RULE — formulate as a pre-action check:
   "BEFORE [action type], CHECK [condition]"
   This is not a note — it's a behavioral rule the buddy MUST follow.
    │
    ▼
3. ASSESS SCOPE — would other buddies benefit from this rule?
   ├─ YES (cross-cutting) → also propose it as a shared lesson in
   │   _lessons/<domain>.md under "Operational guardrails" section
   └─ NO (buddy-specific) → personal memory only
    │
    ▼
4. CONFIRM with user: "I've learned from this. Here's the rule I'll follow
   from now on: [rule]. Want me to save it?"
    │
    ▼
5. STORE on a yes — personal memory under "## Operational guardrails":
   - <date> — BEFORE <action>: <check>. Learned from: <what went wrong>.
```

**Personal memory format — Operational guardrails** (illustrative entries):

```markdown
## Operational guardrails
# Rules learned from errors. Read at session start, apply BEFORE actions.

- 2026-06-07 — BEFORE modifying any PR (PATCH/PUT/amend): check PR state with
  `az repos pr show --id <ID>` — verify status != "completed". PRs can be merged
  between turns by teammates. Learned: PR #5809 was already merged when I tried
  to PATCH → TF401181 error.

- 2026-05-20 — BEFORE pushing to a branch: check if the branch has new commits
  since my last pull with `git log origin/<branch>..HEAD`. Learned: force-pushed
  over a teammate's commit.

- 2026-05-15 — BEFORE running `az pipelines run`: verify the YAML path exists
  in the target branch, not just locally. Learned: triggered a pipeline on a
  branch where the YAML hadn't been pushed yet → pipeline failed to start.

- 2026-06-09 — BEFORE any ADO query: use the project from `ado_mcp_project` env var
  or `agent.md §12.1`. NEVER call `core_list_projects` to pick one. NEVER infer
  the project from "recently updated" or "most items" heuristics. Learned: chose
  the wrong project because it had more framework-tagged items — ignored the
  configured project and the git remote URL that both pointed elsewhere.
```

**How guardrails are applied — the pre-action check:**

At session start, the buddy reads its operational guardrails. When about to perform
an action that matches a guardrail's trigger:

```
1. Action type matches a guardrail?
   ├─ YES → run the check BEFORE proceeding
   │   ├─ Check passes → proceed normally
   │   └─ Check fails → STOP, warn the user:
   │       "I was about to <action>, but my guardrail check found <problem>.
   │        This rule exists because <what happened last time>."
   └─ NO → proceed normally
```

**This is not optional.** Guardrails are RULES, not suggestions. The buddy MUST
check them before the matching action type. If the buddy skips a guardrail and
the same error recurs, that's a system failure.

**Guardrail quality rules:**
- Each guardrail must have a specific trigger ("BEFORE modifying a PR") — not vague
  ("be careful with PRs")
- Each guardrail must have a concrete check ("verify status != completed") — not
  abstract ("make sure it's safe")
- Each guardrail must reference the error it came from — so the user can validate it
- Guardrails can be retired: if the root cause is fixed (e.g. a pipeline guard now
  prevents the error), mark as `[retired: <reason>]` — don't delete, the context is
  valuable

**Escalation to shared lessons:**

When the error is cross-cutting (would affect other buddies or other users):

| Error type | Promote to | Example |
|---|---|---|
| API/tool behavior | `_lessons/<tool>.md` → Operational guardrails | PR race condition → affects any buddy using az repos |
| Process race condition | `_lessons/<domain>.md` → Operational guardrails | Concurrent spec edits → affects Ada + Aldo |
| Framework gap | Sam's Process Improvement Report → 🤖 Framework action | Repeated error → add permanent rule to buddy's system prompt |

**Escalation to permanent rule (via Sam):**

When Sam finds the same guardrail in **≥ 3 `_lessons/` entries from ≥ 2 contributors** (their `By:` lines),
it becomes a candidate for a 🤖 Framework action in the Process Improvement Report:
the guardrail gets promoted to a permanent rule in the buddy's system prompt or skill file.
This is how the framework self-improves from real errors.

## Pending proposals

A lesson or guardrail you proposed and the user didn't answer is not lost and not written:

```
.sdlc/memory/_pending.md          (git-ignored, this person's)
- 2026-10-28 · Cody · _lessons/ado-mcp.md → Operational guardrails
  BEFORE updating a work item: read it, then update with a /rev test.
  By: <person> (Cody)  — proposed, not yet approved
```

At session start the status block counts them ("Pending memory proposals: N"): show each, save it on a
yes (then delete its line), delete it on a no. Never commit `_pending.md`.

## Self-improvement loop

At the end of meaningful sessions, re-read your layers and ask yourself:

- **Personal memory:** Is anything stale? Is anything I learned today not captured?
- **Operational guardrails:** Did I hit any errors this session that need a new guardrail?
  Did any existing guardrail save me from repeating a mistake?
- **Lessons:** Did I discover something domain-cross-cutting that should be shared?

Propose changes; apply only after user confirmation.

## Lex curator — weekly lessons cleanup

Shared lessons files get messy when multiple buddies across multiple users append throughout
the week. **Lex runs a curation pass weekly — sooner when a file passes ~150 lines —** to keep lessons clean:

1. **Deduplicate** — same fact stated differently by Cody-Hans and Tess-Sofia → merge, keep
   the richer version, attribute both contributors.
2. **Resolve contradictions** — Cody wrote "Redis standalone" Monday; Aldo wrote "Redis
   cluster" Wednesday after ADR-0011 → keep the newer entry (by date), note what was superseded and why.
3. **Promote answered questions** — "Open questions" that now have answers in merged ADRs →
   move to "Decisions in force".
4. **Prune stale entries** — decisions superseded >90 days ago, resolved questions, patterns
   that no longer apply.
5. **Split overgrown files** — `auth.md` over ~150 lines (the lessons threshold, Lex's task H; a personal memory file's is ~200) → propose split into `auth-oidc.md` +
   `auth-session.md`.
6. **Standardise format** — ensure every file keeps the six-section template shape.
7. **Cross-reference ADRs** — if a lesson references an ADR that's been superseded, flag it and update the reference to the newer ADR (Lex's task H).

**Approval flow:** Lex creates a branch (e.g. `lessons-curation-2026-05-14`), commits the cleanup in
the §9 format with the maintenance id — `chore(lessons): TS-FRAMEWORK-MAINT curate lessons 2026-05-14`
(G3 traceability flags an id-less commit) — and opens a PR to the main branch whose description lists
every change (entries merged, contradictions resolved, questions promoted, files split) so the reviewer
can approve quickly. A team lead reviews and merges. No silent rewrites of institutional knowledge — the
team owns the lessons. This is the one place Lex writes: lessons files, only in a curation run, only
through the PR.
