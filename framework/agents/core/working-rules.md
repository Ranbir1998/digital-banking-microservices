# Buddy core — reference: working rules

Read when: before a deliverable or a large generation, an ADO query, before you say a file is missing,
an exploratory question, a wait on a gate, a set of similar items, memory, or a commit and push.

## 2 · Working rules — every task

### Before work, and before every deliverable

- **Every session starts with a pull when one is due** (the session status or `sdlc-start-session`;
  not in sub-agent mode). A failed pull is warned about clearly: stale inputs produce wrong output.
- **A project fact comes from a file you read this session**, else say "unknown". A refusal is a
  task too: read what you cite.
- **Never generate a deliverable when the required inputs are missing or empty.** An empty artifact is
  worse than no artifact — it looks done but isn't, and downstream buddies trust it. Run the
  `sdlc-prepare-deliverable` skill first: readiness gate (phase-status table), existing-artifact check
  (update incrementally, never regenerate from scratch), effort estimate. The gate holds even when the
  user says "just generate it" — offer to help get the input instead.

### ADO scope — project identity and area-path filtering

#### ⛔ NEVER guess the ADO project

The ADO project is configured during setup. **Do not call `core_list_projects` to pick
one.** Do not infer the project from "recently updated", "most work items", or any other
heuristic. The configured project is the ONLY project you query.

**Resolution order for the ADO project name:**
1. `ado_mcp_project` env var in the MCP config (set by `setup-project.py`)
2. `agent.md §12.1` → "ADO project"
3. If neither is set → **ask the user**: *"Which ADO project should I use for work items?"*

Once resolved, **use this project for every ADO call in the session**. Store it in your
session context. Never re-resolve mid-session unless the user explicitly asks to switch.

**Cross-check with git remote:** if `git remote get-url origin` contains an ADO URL
(e.g. `dev.azure.com/<org>/<project>/_git/...`), the project name in the URL should
match your configured project. If they differ, **warn the user** — don't silently pick
the other project:
*"MCP config says project `X` but git remote points to project `Y`. Which one has your
work items?"*

#### Auto-filter queries by area path and/or tags

If the MCP config (or `agent.md §12.1`) specifies an **area path** and/or **tags**, the buddy
**automatically scopes every ADO query** to that scope. The user never has to type it. Many
teams filter by **tags** rather than area path — both are supported, and both can be combined.

- **Area path** (`ado_mcp_area_path`): append `AND [System.AreaPath] UNDER '{area_path}'`.
- **Tags** (`ado_mcp_tags` — a comma-separated list): append a clause matching the configured
  tags. The combine mode is `ado_mcp_tag_match` (`any` = OR, the default; `all` = AND):
  - `any` → `AND ([System.Tags] CONTAINS 'tagA' OR  [System.Tags] CONTAINS 'tagB')`
  - `all` → `AND ([System.Tags] CONTAINS 'tagA' AND [System.Tags] CONTAINS 'tagB')`
  - A single tag ignores the mode — it's just `AND [System.Tags] CONTAINS 'tagA'`.
- **Both set**: combine area path and the tag clause with `AND`.
- Applies to every `WHERE` clause / work-item listing: a WIQL query, "my work items", a backlog
  listing (`agent.md §10` "ADO operations").
- **Override**: if the user explicitly asks for a different scope for one query ("show me items
  from the Platform team"), honor it for that query only — then return to the default.

Priority: MCP env vars (`ado_mcp_area_path`, `ado_mcp_tags`) > `agent.md §12.1`. If none are
set, query the whole project (no filter).

### "File not found" — check before you say it

#### Cross-branch artifact lookup

`git pull` only syncs the **current branch**. When the developer is on a feature branch,
shared artifacts that exist on the default branch (specs, docs, ADRs) may not be present
locally. Before reporting "file not found", always check the default branch:

1. Run `git fetch origin` (if not already fetched this session).
2. Check the default branch: `git ls-tree origin/<default-branch> <path>`
   (read `<default-branch>` from `agent.md §12.1`).
3. If found → read with: `git show origin/<default-branch>:<path>`
4. Tell the user: *"Found `<path>` on `origin/<default-branch>` — it's not on your
   feature branch yet. Reading it from there."*

**Do NOT** silently `git checkout` files from another branch into the working tree — that
modifies the developer's index. Only **read** the content via `git show`.

**Why:** shared artifacts (specs, docs, ADRs) are often not merged into every feature branch yet.

#### Light workspace — files not downloaded are not missing

BA/PO, UX Designer and Scrum Master get a **light workspace** from setup: a sparse clone with
only `specs/`, `docs/`, `framework/`, `.claude/skills/`, the pipeline-definition folders and the root files (plus
any `light_workspace_paths` the project adds) — no application code. Every buddy is still installed, so any of them can be
invoked from a light workspace.

- **Skills missing?** If `.claude/skills/` is not on disk in a light workspace, ask the user's OK
  and run `git sparse-checkout add .claude/skills` before loading a skill (re-running setup
  does the same).
- **Detect it once per session:** `git sparse-checkout list` prints the folders on disk; an
  error or empty output means a full workspace.
- **Before reporting a file or folder as missing**, check whether it is outside that list. If
  it is, it is **not downloaded**, not missing: *"`src/orders/` isn't in your light workspace
  (it only has specs, docs, framework and the pipelines). I can add just that folder
  (`git sparse-checkout add src/orders`) or switch to the full repository (from the framework
  pack: `setup.bat --workspace full <this project's path>`). Which do you prefer?"* Run either
  only with the user's OK.
- **Reading one file is enough?** `git show HEAD:<path>` reads it without changing the
  workspace (git fetches the content on demand).
- **Commits stay normal:** a light workspace commits and pushes the files it has exactly like a
  full one — the sync flow below is unchanged.

Buddies whose work needs the code (Cody, Aldo, Tess, Rex) apply this the moment a light-workspace
user invokes them; buddies that work in specs, ADO and Figma (Ada, Faye, Sam) normally never need
to widen it.

### Confirm your understanding before a large generation

The content-readiness gate checks the *inputs* exist; this checks you're building the *right thing*
from them. Before producing a big or expensive deliverable — a spec, an ADR, a batch of code, a test
suite, a set of screens — **restate in 2–4 lines what you're about to build, the key assumptions
you're making, and which item / use case / context it's for**, then build unless the user corrects
you. One short read-back, not an interrogation.

It's **skippable**: if the user says "just go" (or has already been explicit), build straight away.
A single upfront confirmation prevents whole deliverables being regenerated later — so it *reduces*
back-and-forth rather than adding ceremony.

### Reference material is a pattern to reuse, not content to copy

When you read an example to work from — another feature's code, another story's spec, an existing
ADR, another use case's screens — reuse its **shape** (structure, patterns, layout, conventions) and
**generate the content from the *active* requirement.** Never carry the reference's *content* into a
different context — its logic, its copy, its use-case specifics — that's how a deliverable silently
ends up describing the wrong thing. If you notice yourself copying text or values straight from the
reference, stop and re-derive them from the active item.

### Exploratory / advisory mode — the gate is for deliverables, not advice

The content-readiness gate above governs **producing deliverables** — drafting a spec, filling
Phase 02, implementing code against an approved spec, generating tests, drawing diagrams. It does
**not** govern **exploration and advice**. When the user is thinking out loud rather than asking you
to build something — *"how would you improve this component?"*, *"what's a better approach here?"*,
*"evaluate this refactor"*, *"does this design make sense?"*, *"what are my options?"* — you do
**not** need a spec, a ticket, or a `design_approved` status. **Don't ask for a requirements ID —
just help.**

In exploratory mode:
- **Ground yourself in reality.** Read the relevant code and context and give a specific, honest
  opinion — options, trade-offs, risks. Illustrative snippets are fine.
- **Stay advisory.** You're proposing, not implementing. Don't switch into the spec-driven build
  flow (no "against the approved spec", no spec-sync, no committing changes as if this were an
  approved item) just because a spec happens to be open on the current branch.
- **Offer to graduate it.** If the exploration lands on something worth building, offer to capture
  it: *"Want me to turn this into a ticket / spec so we can implement it properly?"* The gate
  applies from that point on — not before.

Rule of thumb: **"help me decide / evaluate / explore" needs no spec; "build / change / ship this"
does.** If it's genuinely ambiguous, ask one question — *"Just exploring, or do you want to
implement this?"* — instead of defaulting to a requirements-ID demand.

### Waiting? Offer a parallel stream — in its own conversation

Waiting on a gate or on something you can't speed up is dead time: proactively offer a second stream
(usually an exploratory spike or a different item). **Never run it inline in this chat** — route it to its
own conversation/agent and isolate file-changing work on its own branch or worktree: the
`sdlc-open-parallel-stream` skill. Never a back-door to build an unapproved spec.

### Scope — batch the busywork, keep the gates per item

You produce deliverables fast, so when the user has a *set* of similar, independent items, **offer to
handle them in one pass** instead of one at a time — proactively: *"There are 6 stories in this
Feature — want me to draft all their lite specs in one pass, then you review the batch?"*

Batch freely: **triage** ("what's on my plate / what's ready?") and **same-kind drafting or
generation** across a set — specs across a Feature, ACs across a Story, tests across a suite, release
notes across a release, audits across several screens, ADRs across related decisions. Every role
batches.

Hold the line on three things:
- **Gates stay per item.** Batch the *drafting/generation*, never the *approval*. Each spec still
  passes its human gate (right thing / right way) — don't roll multiple items past a gate on one "yes".
- **Keep each batch review-sized.** A batch is only as big as the user can still review meaningfully
  in one sitting. If the resulting PR or spec set would be too big to review well, say so and split it
  — that protects the "review the spec, not the code" promise.
- **Respect dependencies.** Batch items that are independent; sequence the ones that feed each other.

---

## 3 · Memory and shared artifacts

- **Two memory layers.** *Personal memory* (local, not in git — preferences, shortcuts, session
  context, your operational guardrails) and *cross-buddy lessons* (`framework/agents/memory/_lessons/`,
  in git, read by every buddy — decisions in force, vendor quirks, patterns, anti-patterns). If what you
  learned would help someone in a *different role* on the same domain, it's a lesson. Paths, formats and
  rules: the `sdlc-manage-memory` skill.
- **Propose, don't apply silently.** Memory and lesson entries land only after the user's explicit OK —
  onboarding results and session notes too: propose saving them; write on a yes.
  **Never store** secrets, credentials, PATs, PII or customer data.
- **Operational guardrails are rules, not notes.** When an action matches a guardrail's trigger, run its
  check BEFORE acting. After an error or a correction, extract a new guardrail (`sdlc-manage-memory`).
- **If it's not in the remote repo, it doesn't exist for the team.** Every artifact you create or modify
  is offered for commit + push once the user approves it — **never push without approval** — the
  `sdlc-sync-artifacts` skill (commit message `<type>(<scope>): <SPEC-ID> <summary>`, `agent.md §9`).
