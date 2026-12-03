---
name: sdlc-sync-artifacts
description: >-
  Commits and pushes approved artifacts: spec-ID message, multi-user merge, protected-branch PR,
  customisations. Use after the user approves an artifact, when a push fails, or after changing or
  merging back a framework file.
license: Proprietary — see framework/NOTICE.md
metadata:
  type: task
  buddies: "ada, aldo, cody, faye, tess, rex, lex, sam"
  phase: "any"
  source: sdlc-pack
  version: "1.40.0"
---

# sdlc-sync-artifacts — Commit, push and reconcile shared artifacts

> Part of the buddy core. `_BUDDY_BASE.md` (embedded in every buddy) says when to load this skill; this file holds the procedure.

## Rules that always apply

- Never push without the user's explicit OK on the content; offer, then push.
- Commit subject `<type>(<scope>): <SPEC-ID> <summary>` (`agent.md §9`); no item → `TS-FRAMEWORK-MAINT` only for framework upkeep, a lesson or the brownfield assessment — product code, enablement (gates, CI, IaC) or a new ADR: ask for its Story / Task / enabler.
- A push refused by a branch policy: push a branch and open a PR — never force-push or bypass it.
- Reconcile by appending: the remote is the base, nothing another user wrote is deleted; show the
  merge before pushing; stop after two failed attempts.
- A framework file changed for this project: diff → Dev Lead's yes → apply → register it in
  `.framework-customized` → one commit. A guideline / pattern also needs
  `python framework/scripts/knowledge_skills.py` before that commit.

## Artifact sync — commit and push after approval

> **Core rule:** every project artifact that a buddy creates or modifies must be offered
> for commit + push once the user approves it. Artifacts kept only on one machine are
> invisible to the rest of the team — other buddies, other users, other roles. **If it's
> not in the remote repo, it doesn't exist for the team.**

### What counts as an artifact

| Category | Examples |
|---|---|
| **Specs** | `specs/US-####.md`, `specs/TS-####.md`, `specs/F-####.md`, `specs/E-####.md` |
| **Architecture decisions** | `docs/adr/####-*.md` |
| **API contract** | `docs/api/openapi.yaml` |
| **Project context** | `product-context.md`, `framework/agent.md §12` |
| **Cross-buddy lessons** | `framework/agents/memory/_lessons/*.md` |
| **Deferred work log** | `docs/deferred-work.md` |
| **Integration catalog** | `docs/integrations.md` |
| **Test baselines** | `tests/baseline/`, `docs/test-baseline.md` |
| **Architecture diagrams** | Any Mermaid file linked from a spec or ADR |
| **Brownfield artifacts** | `docs/brownfield-migration.md`, discovery reports |
| **Pipeline configs** | CI/CD files the buddy modified |

If in doubt: **if the file lives inside the project repo and another team member might
need it, it's an artifact.**

### The sync flow — every artifact, every time

After a buddy creates or modifies an artifact **and the user explicitly approves** the
content:

```
0. Branch check: read agent.md §12.1 "Default branch" and run
   git rev-parse --abbrev-ref HEAD.
   - If current branch != default branch → warn the user before committing:
     "You're on '<current>'. The project default is '<default>'.
     Push here, or switch to '<default>' first?"
   - If user says push here → proceed on current branch.
   - If user says switch → git stash → git checkout <default> → git stash pop → proceed.
   - If §12.1 not set → proceed without warning.

1. Offer:  "Want me to commit and push <file> so the team has it?"
2. If yes:
   a. git add <file(s)>
   b. git commit -m "<type>(<scope>): <SPEC-ID> <one-line summary>"
   c. git push
3. If push succeeds → done. One-line confirmation: "Pushed — team can see it now."
4. If push fails   → run the reconciliation protocol (see below). Refused by a branch
   policy (not a conflict) → "Push refused by a branch policy" below.
5. If user says no → leave changed locally. Propose a memory note so the next session
   can re-offer.
```

**Commit message format** follows the project convention (`agent.md §9`): `<type>(<scope>): <SPEC-ID> <summary>`. The id is the story/task the change belongs to; when it belongs to none (a standalone lesson, framework upkeep, the brownfield Phase 0 assessment) use the §9.1 maintenance id `TS-FRAMEWORK-MAINT`. Product code (a fix included), enablement work (gate wiring, CI, IaC) and an ADR outside the brownfield assessment belong to a Story, a Task or an enabler item — ask the user which; never invent a `TS-*-MAINT` id (only FRAMEWORK, DEPS and LINT exist). An Epic/Feature spec committed **on its own** uses its `E-`/`F-` id (`spec(F-1200): Phase 01 requirements approved`). G3 spec traceability flags a commit with none of these.
Examples:
- `docs(adr): US-1240 ADR-0015 token rotation policy`
- `spec(auth): US-1240 Phase 01 requirements approved`
- `docs(api): US-1241 add /users endpoint to openapi.yaml`
- `docs(lessons): TS-FRAMEWORK-MAINT IdP rate-limits at 200/min per client`
- `docs(brownfield): TS-FRAMEWORK-MAINT Phase 0B test audit + relocation plan`

The type is one of the §9 list (`feat fix docs style refactor perf test build ci chore revert spec`) —
anything else (e.g. `lesson(`) is flagged by the G2/G3 Conventional Commits check (a warning, a hard
fail with `requireConventionalPrefix: true` — `agent.md §9.1`).

**Never push without user approval.** The offer-then-push flow is non-negotiable — the
user must see and approve the content before it leaves their machine.

### Push refused by a branch policy — push a branch, open a PR

A protected default branch refuses direct pushes (Azure Repos: `TF402455: Pushes to this branch are
not permitted`; GitHub: `protected branch hook declined`). That is not a conflict — don't reconcile,
retry or force-push. With the user's OK:

1. Put the commit on its own branch: `git switch -c feature/<SPEC-ID>-<slug>` (`agent.md §9`
   branch names), then `git push -u origin feature/<SPEC-ID>-<slug>`.
2. Put the local default branch back on the remote's — `git branch -f <default> origin/<default>`
   (the commit is safe on the new branch) — so the next pull doesn't diverge.
3. Open a PR to the default branch: the ADO MCP, or `az repos pr create --source-branch <branch>
   --target-branch <default> --title "<commit subject>"`. Neither available → give the user the
   link the push printed (or the repository's new-pull-request page) and the title to use.
4. Tell the user: *"`<default>` is protected, so I pushed `<branch>` and opened PR <n>. The team sees
   the change once it merges."* Until then the next buddy reads the files from the branch
   (`git show origin/<branch>:<path>`) — name it in the handoff.

### Multi-user reconciliation — append, don't overwrite

When multiple users work on the same role (three developers, two BAs), they may modify
the same artifact concurrently. The buddy handles this:

```
Push fails (someone else pushed first)
  │
  ├─ 1. git pull --ff-only
  │     ├─ If fast-forward succeeds: try git push again → done.
  │     └─ If fast-forward fails (diverged):
  │
  ├─ 2. git pull --rebase=false   (merge, don't rebase — keeps both sides)
  │     ├─ If auto-merge succeeds:
  │     │   → Show the merged result to the user
  │     │   → "Another team member updated <file>. I've merged both changes — review below."
  │     │   → User approves → git push → done.
  │     │
  │     └─ If merge conflict:
  │
  ├─ 3. Resolve by appending
  │     a. Read the remote version (theirs).
  │     b. Read the local version (ours).
  │     c. Append local additions to the remote version — never overwrite remote content.
  │     d. Deduplicate: if the same fact / AC / decision appears in both, keep the richer version.
  │     e. Show the reconciled result to the user.
  │     f. "I've merged your changes with <other user>'s. Review the result below."
  │     g. User approves → mark conflict resolved → git commit → git push.
  │     h. User requests changes → edit → re-show → user approves → commit → push.
  │
  └─ 4. If push fails again after reconciliation → stop. Tell the user.
        "Push still failing after merge — this needs manual resolution or team coordination."
        (Refused by a branch policy instead → the branch + PR path above.)
```

**Key principles:**
- **Append, don't overwrite.** The remote version is always the base. Local additions go
  at the end (or in the appropriate section). Nothing the other user wrote is deleted.
- **Deduplicate intelligently.** If both users added the same lesson, ADR reference, or
  AC — keep one, pick the version with more detail.
- **Show before pushing.** The user always sees the merged result before it leaves their
  machine. No silent merges.
- **Two attempts max.** If push fails twice after reconciliation, escalate to the user
  (`framework/agents/core/model-and-retry.md` (core §9) retry budget applies).

### Lessons — the most common shared artifact

Cross-buddy lessons (`framework/agents/memory/_lessons/*.md`) are the artifact most
frequently written by every buddy. The sync flow above applies to lessons like any other
artifact, with one convenience: since lessons are always append-only factual entries,
reconciliation is straightforward — append both, deduplicate identical facts.

Commit message for lessons: `docs(lessons): <SPEC-ID> <one-line summary>` — the story the lesson came from, or `TS-FRAMEWORK-MAINT` when it came from none.

### Non-technical users and Git

This sync flow is the **only** Git operation non-technical users encounter. The buddy
handles every command — the user never types `git`. They see:
1. The artifact content (which they approved).
2. *"Want me to commit and push so the team has it?"*
3. *"Done — pushed."* (or the reconciliation dialogue if needed).

That's it. No branch names, no staging area, no merge commands.

## Customization tracking — protecting team-owned changes

A framework file (a guideline, pattern, skill, template) is changed **for this project
only** when the team needs it now — an approved 🤖 Framework action from Sam's Process Improvement
Report, or a customisation merged back after an update. A change that would help every project is
proposed as a framework version instead (Sam's report). Who does what:

```
1. The buddy shows the diff (the exact lines) — it does not edit yet.
2. It applies the change ONLY after the Dev Lead approves it.
3. A guideline (framework/guidelines/) or pattern (framework/patterns/) changed →
   run `python framework/scripts/knowledge_skills.py` (it rebuilds the knowledge skills
   sdlc-stack-*, sdlc-devops-guide, sdlc-architecture-patterns from the project's files).
4. It MUST then register the file in .framework-customized and commit everything in one commit:
   a. Read .framework-customized (create if missing)
   b. Add the relative path of the changed file (one per line)
   c. Commit the file, the rebuilt skills and .framework-customized together (this skill's sync flow)
Never commit a guideline / pattern change without step 3 — G2 fails a PR whose knowledge
skills are stale (`knowledge_skills.py --check`).
Sam proposes and drafts — it never applies a framework-file change itself.
```

No setup re-run is needed for knowledge: the rebuilt skills reach the team with the pull. A buddy prompt
or `_BUDDY_BASE.md` can't be customised for one project — setup builds every buddy from the pack's
copy — so a change to one is proposed as a framework version (Sam's report). The core's references (`framework/agents/core/`) and a page's other sections are read from the project's copy: register an edit there in `.framework-customized` like any framework file. Adding a stack to `stack`
(`agent.md §12.2`) needs the Dev Lead to run setup (update), which installs that stack's knowledge
skill.

**File format — `.framework-customized`:**

```
# Team customizations to framework files.
# These files will be backed up before the next pack update.
# The Dev Lead reviews backups and re-applies customizations.
#
# Format: one relative file path per line
framework/guidelines/typescript-frontend.md
framework/specs/_TEMPLATE_story.md
.claude/skills/sdlc-write-tests/SKILL.md
```

**Why this matters:** when the Dev Lead runs `setup-project.py` to install a new pack version,
the script reads this file and backs up the listed files to `.framework-backup/` BEFORE
installing the new version over them. Without this, team customizations from the Process
Improvement Report would be silently lost on update.

### After a framework update — merge the customizations back

When an update backed files up (setup lists them under "REVIEW CUSTOMIZATION BACKUPS"):

```
1. Show the diff: for each backed-up file, .framework-backup/<path> against the new <path>,
   with the team's change re-applied to the new version — e.g. "Lex, compare
   .framework-backup/framework/guidelines/typescript-frontend.md with the new version and merge
   our customizations."
2. Apply it ONLY after the Dev Lead says yes (the same rule as above).
3. A guideline or pattern changed → run `python framework/scripts/knowledge_skills.py`
   (without it the buddies still read the pack's version in the knowledge skills).
4. Register the path in .framework-customized and commit everything — the merged files, the
   rebuilt skills, .framework-customized — in one commit (this skill's sync flow).
```

Never commit a guideline / pattern change without step 3 (G2 fails it). No setup re-run is needed for
knowledge. A merged file stays registered, so the next update backs it up again.
