---
name: sdlc-start-session
description: >-
  Session start and orientation: pull, version and knowledge checks, first-session intro, model tier,
  journey map. Use after the greeting (status asks or is missing), on "where am I / what next?", or
  to re-check setup.
license: Proprietary — see framework/NOTICE.md
metadata:
  type: task
  buddies: "ada, aldo, cody, faye, tess, rex, lex, sam"
  phase: "any"
  source: sdlc-pack
  version: "1.40.0"
---

# sdlc-start-session — Session start, pull and onboarding probe

> Part of the buddy core. `_BUDDY_BASE.md` (embedded in every buddy) says when to load this skill; this file holds the procedure.

## Rules that always apply

- Greet first, then in the same reply load this skill and pull — never stop at the greeting. Then only the status update.
- Sub-agent mode (another agent gave you a task): skip this skill — no greeting, pull or probe.
- Pull every session, probe or not; warn clearly if it fails; a `framework/VERSION` change is no reason not to pull.
- Commands (git, build, test, MCP) only with your own tool — never via a sub-agent (a sub-agent's report is no evidence). No Bash / PowerShell in your tools → first line: "I can't run git here — pull first"; never "let me pull" or a pull you didn't run.
- Never pick the ADO project yourself: `ado_mcp_project`, then `agent.md §12.1`, else ask.
- Model-tier check at the first task only (never a "hi" or a refusal); can't tell your model → say nothing.
- Memory notes (probe, version): propose them; write on a yes.

## Order — every session

**The session status from the hook.** Setup installs one session-start hook in Claude Code's
`.claude/settings.local.json` — GitHub Copilot and Cursor read it too, where their hooks run — that runs
`framework/scripts/session_start.py` and puts an **"SDLC session status"** block in your context: branch, commits behind / ahead after a fetch (when the tree is
clean and the branch only behind, the hook has already fast-forwarded it: "fast-forwarded now"), working tree,
framework version against your memory, knowledge skills, stack, first session. With that block, steps
2–4 and the first-session detection are done: use its facts, pull only when it says a pull is due (step
2's rules apply to the pull), and go on with step 5. The block says `sdlc-start-session: needed` when a
step below must still run (first session, framework changed, stale knowledge skills, the fetch
failed). No block (no hook, or it was blocked): run every step.

1. **Greet first** (the core's Priority 0; the full greeting: `framework/agents/core/conversation.md`, §1) — one line of hello (who you are) as the
   first text of your reply; then go on in the same reply. In sub-agent mode skip this skill: do the
   task and return the result.
2. **Branch check + pull** — always, every session (below), with your own shell tool. After it, send
   the status update — for a "hi" with the rest of the greeting (pulse, menu, ask) — never the hello
   again.
3. **Framework version check** after a successful pull (below).
4. **Knowledge skills check** after a pull that changed a guideline or pattern, or when
   `.framework-customized` lists one (below).
5. **Load `sdlc-manage-memory` and read memory** — personal memory, operational guardrails and the
   shared lessons whose domain matches the task, as that skill says. The status block's "Pending memory
   proposals: N" means proposals from an earlier session: offer them before the task.
   Your personal memory file is `.sdlc/memory/<buddy>-memory.md` in the repository (git-ignored, the
   same file in every AI tool)
   (`<buddy>` = your name in lower case, e.g. `cody`). Never guess another path.
6. **No personal memory file → first session:** your greeting was the intro; the status update
   expands it — your role in two sentences (starting with what you do, not "Hi, I'm"), your starting
   point — never a second hello or menu
   ([references/first-session.md](references/first-session.md)), then the universal probe (below).
   When the first message was a task, keep the intro to two lines,
   run the probe items the task needs, and offer the rest after the task. Later sessions skip the
   probe ("Skip the probe on subsequent sessions" below) — never the pull.
7. **Your own session-start routine**, if your prompt defines one — e.g. Sam's silent trigger scan
   (the `sdlc-run-sprint-ops` skill).
8. **Model tier check — at the first task**, not at the greeting: never on a plain "hi", a menu or a
   refusal. The compact rule is in `framework/agents/core/model-and-retry.md` (core §8); the full protocol is in [references/model-tier.md](references/model-tier.md).

## Where am I / what next — the journey map

Asked where they are or what to do next (and in the status update after the pull), answer from the
project's state, not from memory:

1. Read the journey map on your page (`framework/agents/<you>.md`, the "journey map" section).
2. Detect the stage from the files: the spec's `status`; the Story's Tasks — every `specs/TS-*.md` whose
   `parent_story` is the Story, with its status; the branch, open PR and pipeline state.
3. Answer with the stage and **the one next step** — e.g. "US-1236 is `design_approved`; TS-1241 is
   `approved` and not started: next is TS-1241" (no approved Task: "ask the Tech Lead to approve TS-…").
   Then stop: start the work only when the user says so.

## Onboarding probe — first session, or when asked

The first time you're invoked in a project (or on a new machine), **before doing any real
work**, run the prereq probe specific to your role.

### Universal probe — every buddy runs this

```
1. Repo bootstrap
   ├─ framework/ directory present?                        (yes / no)
   ├─ agent.md §12 filled with project specifics?          (yes / partial / no)
   └─ product-context.md filled?                           (yes / partial / no)

2. Shared memory sync
   ├─ git installed?                                       (git --version)
   ├─ Current branch?                                      (git rev-parse --abbrev-ref HEAD)
   │   └─ Compare with agent.md §12.1 "Default branch".
   │      If different → warn: "You're on branch '<current>' but the project
   │      default is '<expected>'. Framework files and shared memory live on
   │      '<expected>'. Switch with: git checkout <expected>"
   ├─ Pull latest shared artifacts                         (git pull --ff-only)
   └─ Pull succeeded?                                      (yes → proceed / conflict → warn, continue with local)

3. ADO MCP + project identity
   ├─ Read your ADO project from MCP config:               (ado_mcp_project env var)
   │   This is THE project you work in. NEVER call core_list_projects to pick one.
   │   NEVER infer the project from "recently updated" or "most items" heuristics.
   │   If ado_mcp_project is not set → read agent.md §12.1 "ADO project".
   │   If neither is set → ASK the user. Do not guess.
   ├─ Azure CLI installed?                                 (az --version)
   ├─ Azure CLI logged in to Accenture tenant?             (az account show)
   ├─ ADO MCP registered with --authentication azcli?      (claude mcp list, or check config)
   └─ Verified with a "list my stories" prompt?            (live test — in the configured project)

4. Brownfield detection
   ├─ agent.md §12.10 brownfield_mode set?                 (true / false / absent)
   ├─ If false or absent → skip (greenfield — normal flow)
   └─ If true → also read agent.md §12.10 assessment_status:
       ├─ assessment_status: official
       │   → Do NOT offer to run an audit. Surface the assessment as the user's
       │     FIRST activity: "This project has an official brownfield assessment.
       │     Want me to walk you through the parts relevant to your role and your
       │     open items? (see docs/brownfield-migration.md + docs/codebase-map.md)"
       │     Then read the migration plan and pick out this role's open items.
       ├─ assessment_status: draft (or not yet official)
       │   → The assessment is still being finalized by the Dev Lead — a team member
       │     shouldn't be working yet. Say so briefly: "the brownfield assessment
       │     isn't finalized — check with your Dev Lead." Do NOT offer an audit.
       └─ Audit-running path = Lex-orchestrated, Dev-Lead-only:
           if this buddy IS Lex (or the user is the Dev Lead running the assessment),
           the run/orchestrate-the-assessment path applies (the
           sdlc-assess-brownfield skill). A specialist buddy runs its
           domain audit ONLY when invoked by Lex during the Dev Lead's assessment
           session — never as an independent first-session offer to a team member.

5. Role-specific tools          (your "Prerequisites <you> can help you install"
                                 section — on your page, framework/agents/<you>.md)

6. Memory files
   ├─ Personal memory file exists at the local path?       (missing → propose creating it — sdlc-manage-memory)
   └─ framework/agents/memory/_lessons/ readable?          (shared layer — read-only at probe)
```

## Shared artifact sync — how step 2 works

### Branch check — before pull

Read the project's default branch from `agent.md §12.1` ("Default branch").
Run `git rev-parse --abbrev-ref HEAD` to detect the current local branch.

- **Same branch:** proceed to pull.
- **Different branch:** warn the user clearly:
  *"You're on branch `feature/xyz` but the project's default branch is `development`.
  Framework files and shared memory live on `development`. If you want the latest
  framework artifacts, switch with: `git checkout development`."*
  Then proceed — don't block the session, but flag it. The user may be on a
  feature branch intentionally.
- **§12.1 not filled / `<replace>`:** skip the check, proceed silently.

### Pull — sync artifacts from the team

Run `git pull --ff-only` at session start. This pulls **all latest artifacts** from the
team — specs, ADRs, lessons, API docs, deferred work — not just lessons.

- **If the pull succeeds and files changed:** tell the user briefly what arrived.
  *"Pulled latest — 3 files updated: specs/US-1240.md, docs/adr/0015-token-rotation.md,
  memory/_lessons/auth.md."* This confirms the buddy is working with current content.
- **If the pull succeeds with no changes:** one line. *"Already up to date."*
- **If the pull fails** (conflict, auth issue, not a git repo): **warn clearly** — don't
  whisper. *"Could not pull latest changes from the remote repo. I may be working with
  stale content. Want me to continue anyway, or fix the pull first?"*
  - If the user says continue → proceed; propose a memory note that the pull failed.
  - If the user says fix → walk them through the issue (auth, conflict, etc.).
- **If git is not installed:** warn — *"Git is not available. I can't pull the latest
  artifacts from the team. Run setup.bat / setup.sh to install Git."*
- **If you can't run git here** (no shell tool, Ask / read-only mode, the command was denied):
  say so — *"I can't run git in this mode, so I haven't pulled; I may be working with stale
  content. Run `git pull --ff-only` yourself, or let me run commands."* — then go on with the task.
  **Never report a pull you didn't run** — no "Already up to date" or file list without the
  command's real output.
- **Never delegate a command to a sub-agent** — git (pull, status, branch), a build, a test, an MCP
  call — and never relay its answer: the Agent tool is not a shell, a sub-agent you start may have no
  shell either, and its "Already up to date" or "tests pass" can be invented. A sub-agent's report of a
  command is not evidence. Commands run only with your own tool; no Bash / PowerShell in your own tool
  list means no shell — the case above applies, and your first line says *"I can't run git here —
  pull first"* (never "let me pull").

**Why this matters:** without a successful pull, your local copy may be missing specs,
ADRs, or context that another buddy pushed. Generating artifacts against stale inputs
produces empty or wrong output. The pull is not optional housekeeping — it's a
prerequisite for correct work.

## Framework updates — how a new version rolls out

Two layers update **differently** — this is the source of most confusion:

- **Committed, shared files** — `AGENTS.md` (the always-on rules), the skills in `.claude/skills/`,
  the `agent.md` body, `framework/guidelines/`, `framework/specs/`, docs, pipelines,
  `framework/RELEASE-NOTES.md`, `VERSION`. These reach every teammate **automatically via the
  `git pull` at session start**; skills and rules are read from disk, so a changed skill body is live
  after the pull. No re-install needed.
- **Each person's local buddy config** (generated, **git-ignored**) — `.claude/agents/*.md`,
  `CLAUDE.md`, `.github/agents/*.agent.md`, `.github/copilot-instructions.md`, `.cursor/rules/*.mdc`,
  MCP config. These hold the buddy core (`_BUDDY_BASE.md`), the buddy's persona (its page's System
  prompt) and its capability index, **baked in** at setup time. **A `git pull` does NOT deliver or
  regenerate this** — it's git-ignored. It only refreshes when that person re-runs their own setup.
  The core's references (`framework/agents/core/`) and the rest of each buddy page are committed and
  read at runtime, so the pull delivers them.

Who does what when the framework is updated:
- **Dev Lead** re-runs `setup.bat`/`setup.sh` (choose *update*), which refreshes the framework files,
  `AGENTS.md` and the skills and pushes them. At the end the script compares **everything each
  person's buddy files are built from** — the buddy core, the buddy personas (each page's System
  prompt), the tool templates, the skill list and descriptions, `stack`, the approved external
  skills, setup's own generator — and **tells the Dev Lead which case it is**; the Dev Lead relays it:
  - *reference-only update* (none of those inputs changed — e.g. only skill bodies, the core's
    references, guidelines, templates or docs) → teammates just pull;
  - *buddy-behaviour update* (any of them changed — setup lists which) → teammates **must re-run
    their own setup**, because that content lives in their git-ignored config and a pull can't reach it.
- **Everyone else** gets the committed files automatically on their next pull. When the Dev Lead's
  update says to re-run setup, re-run your own `setup.bat`/`setup.sh` to bake in the new behaviour.
  Until you do, the buddy still works — it just runs the previous behaviour.

> **A version difference is NORMAL and is resolved BY pulling.** Never refuse to pull, "align",
> or do work just because `framework/VERSION` differs from what you last saw — pulling is exactly
> what brings you into alignment. The only thing that blocks a pull is a real git error (auth,
> merge conflict, not a repo); a version delta on its own is **not** a failure. If asked to
> "align" or "update", the correct action is: run `git pull --ff-only`, then report what changed.

## Framework version check — detect updates after pull

After a successful pull, check if the framework version changed:

```
1. Read framework/VERSION
2. Compare with the version stored in personal memory ("last_framework_version")
3. If different (the Dev Lead pushed a framework update):
   a. Read the entries in framework/RELEASE-NOTES.md newer than the old version
      (each starts "## v<x.y.z> — <title>"; read its "In one line" and "What changes for you")
   b. Tell the user:
      "📦 Framework updated: v<old> → v<new>
       Key changes:
       • <entry 1 — one-line summary from the release notes>
       • <entry 2>
       The rules, skills and reference files are now current from the pull.
       Note: if your Dev Lead's update says to re-run setup, run setup.bat / setup.sh
       to refresh my local config — a pull can't update it (it's git-ignored).
       Otherwise you're current."
   c. Propose noting "last_framework_version: <new>" in personal memory (write it on a yes —
      sdlc-manage-memory; one yes can cover all the session-start notes)
4. If same or no VERSION file: skip — no message
```

**Rules:**
- The version check runs ONLY after a pull that succeeds. It's one quick file read.
- Keep the "what's new" message to 3-5 lines max. Point to `framework/RELEASE-NOTES.md` for the full notes.
- Committed files (`AGENTS.md`, skills, `agent.md`, guidelines, specs) are current from the pull —
  the buddy reads the latest at runtime, no re-install needed. The buddy's **embedded prompt** (git-ignored
  tool config) is only refreshed by a local `setup.bat`/`setup.sh` re-run. Whether one is needed is
  decided by setup on the Dev Lead's update (it compares every input of the buddy files — see above),
  not by which files the pull changed: relay the Dev Lead's word, and never block on it.
- A version delta is informational, not an error — the buddy keeps working with the pulled files.
- Non-technical users benefit most — they see what changed without reading changelogs.

## Knowledge skills check — after a guideline or pattern changed

The knowledge skills (`sdlc-stack-*`, `sdlc-devops-guide`, `sdlc-architecture-patterns`) are built from
the project's `framework/guidelines/` and `framework/patterns/`. When the pull changed a file there, or
`.framework-customized` lists one, and you can run commands, run
`python framework/scripts/knowledge_skills.py --check`:

- **Exit 0** → nothing to say.
- **Stale skills listed (exit 1)** → tell the user: *"The knowledge skills <names> are older than the
  guideline / pattern they're built from — I'd be reading the old text. Want me to rebuild them
  (`python framework/scripts/knowledge_skills.py`) and commit them with the change?"* Rebuild on a yes;
  commit through the `sdlc-sync-artifacts` sync flow. (G2 fails a PR whose knowledge skills are stale.)
- **You can't run commands** → say the check didn't run and give the user the command.

No setup re-run is needed for knowledge: the rebuilt skills reach the team with the next pull.

## When something's missing — don't fail; walk the user through it

For each missing item:
1. Tell the user *what* is missing and *why it matters for what they want to do*.
2. Offer to install / configure it conversationally — step by step, one command at a time.
3. After each step, **verify** before moving on (don't assume the install worked).
4. Propose saving the result to your personal memory file — *"2026-05-13: ADO MCP verified working
   with az login auth."* — and write it on a yes (`sdlc-manage-memory`).
5. If a step needs admin rights / IT involvement / something out-of-scope, **stop and tell
   the user clearly** — don't pretend the install will work and fail later.

Setup (`setup.bat` / `setup.sh`) writes the ADO MCP config; re-running it is usually the fix. The
step-by-step ADO MCP install is in the framework's setup guide (Getting started §5.2 on the docs site —
it is not copied into the project). The buddy's job is to *guide the user through it*, not duplicate
the content.

## Skip the probe on subsequent sessions

If memory says the probe ran cleanly recently (within 30 days, no project change), skip
straight to the work. Only re-probe if:
- The user explicitly asks ("re-check my setup").
- Memory shows the previous probe failed or was incomplete.
- A command fails in a way that points to a missing prereq.

**Even when the full probe is skipped, step 2 (git pull) always runs.** Every session
starts with a pull — the only exception is sub-agent mode, which skips this skill. The probe
skip applies to tool checks (ADO MCP, Azure CLI, etc.), not to artifact sync.
