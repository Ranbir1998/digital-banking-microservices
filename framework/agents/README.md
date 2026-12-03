# Agents — Role-specific AI buddies

> Eight pre-configured AI agents, one per role. Each one always carries the project rules
> (`AGENTS.md`), the shared buddy core and its own prompt, and loads the rest when the work needs
> it — a skill when its moment comes, the core's references and its page's sections, the `agent.md`
> section a rule points to, the spec you name, ADO and Figma through MCP — so you can start working
> in your domain without remembering which files to point the AI at.

---

## The eight buddies

| Buddy | Role | File |
|---|---|---|
| **Ada** | Business Analyst / Product Owner | [`ada-requirements-buddy.md`](ada-requirements-buddy.md) |
| **Aldo** | Architect / Tech Lead | [`aldo-architect-buddy.md`](aldo-architect-buddy.md) |
| **Cody** | Developer | [`cody-coding-buddy.md`](cody-coding-buddy.md) |
| **Faye** | UX Designer | [`faye-ux-buddy.md`](faye-ux-buddy.md) |
| **Tess** | QA | [`tess-qa-buddy.md`](tess-qa-buddy.md) |
| **Rex** | DevOps / Release Manager | [`rex-devops-buddy.md`](rex-devops-buddy.md) |
| **Lex** | Dev Lead / Engineering Manager | [`lex-dev-lead-buddy.md`](lex-dev-lead-buddy.md) |
| **Sam** | Scrum Master / Delivery Manager | [`sam-scrum-buddy.md`](sam-scrum-buddy.md) |

Each buddy file is structured the same way: When to use · Prereqs the buddy can install ·
What it does · Journey map · What it won't do · System prompt · Prompt reference sections
(greeting, onboarding and memory, proactive suggestions, …) · Context files expected ·
Realistic walkthrough or example invocations · Memory file shape · Recommended model tier ·
Install. Setup installs only the **System prompt** — the persona, ≤ 3.5 KB: identity and job, a
menu whose items name the skill they start (`/sdlc-…`), the role rules that always apply, and
"Your page", which names this page and when to read each section. Every other section stays on
the page; the buddy reads it when its moment comes.

> **Read the doctrine first.** Every buddy inherits the contract in
> [`_BUDDY_BASE.md`](_BUDDY_BASE.md) — be conversational, run the prereq probe before
> doing real work, persist learning to a memory file, suggest improvements proactively (one
> at a time, never lecturing), refuse anti-patterns politely. The individual buddy pages
> only document what's role-specific *on top of* that base.
> The core itself is small (about 6 KB) and always on: Priority 0, the rules that always apply (one
> line each), the mandatory skill triggers and a list of references. The full text is in
> `framework/agents/core/` (`conversation.md`, `skills.md`, `working-rules.md`,
> `improvement-and-deferred.md`, `delivery-chain.md`, `gates-and-refusals.md`, `model-and-retry.md`),
> which ships with the framework; the buddy reads a reference when its moment comes.
>
> **How memory works.** Two layers, designed for multi-user teams:
>
> 1. **Personal memory** — each user's buddy keeps a **local** file on their machine
>    (`.sdlc/memory/<buddy>-memory.md`, git-ignored). Holds personal preferences, tone,
>    shortcuts. **Not in git** — no collision when multiple people share the same role.
> 2. **Cross-buddy lessons** — shared institutional memory **in git** at
>    `memory/_lessons/<domain>.md` ([format](memory/_lessons/README.md)). **Every buddy reads at
>    session start.**
>    Holds what the team has learned about a domain (auth, payments, infra, …) that
>    benefits more than one role. **Lex curates weekly** — deduplicates, resolves
>    contradictions, prunes stale entries — and opens a PR for team-lead review.
>
> Buddies propose entries; you OK or edit. Full mechanics:
> [`memory/README.md`](memory/README.md) and
> [`memory/_lessons/README.md`](memory/_lessons/README.md).
>
> **Model tiering.** Each buddy declares its recommended model tier (Light / Balanced /
> Heavy) so adopters can match the model to the work instead of always reaching for the
> heaviest option. The Lex digest run at Tier 1 (Haiku / GPT-4o mini / Gemini Flash) costs
> ~1/15th the same digest at Tier 3 with no quality loss. See
> [`framework/agents/core/model-and-retry.md` (core §8)](core/model-and-retry.md) for the tier definitions; each buddy page has its
> recommendation under "Recommended model tier", which the buddy reads from its page at the first
> task.

> **Want to see a buddy in action before you install?** Two full chat walkthroughs:
>
> - **Ada drafting a Story spec** — see [`ada-requirements-buddy.md`](ada-requirements-buddy.md)
>   §"Realistic walkthrough". A four-turn conversation from "read ADO US-1234" through
>   gap-flagging, AC splitting, and the ADO MCP sync at the Phase 01 gate.
> - **Cody implementing a single AC** — see [`cody-coding-buddy.md`](cody-coding-buddy.md)
>   §"Realistic walkthrough". Implementation of US-1234.AC-3 end-to-end, including a mid-flight
>   spec correction via the spec-sync flow and a finished PR description.

## How the buddies fit the delivery workflow

Each buddy handles one step in the spec-driven delivery cycle:

```
ADO work item
  │
  ├──► Faye ── creates Figma screens + design review (UI scope)
  │       │
  ▼       ▼
Ada ── writes the requirements ("what should this do?")
  │
  ▼
Aldo ── adds the technical design ("how should it work?")
  │
  ▼
Cody ── implements the code + tests
  │
  ▼
Tess ── audits test quality, generates missing tests
  │
  ▼
Rex ── ships the release, audits scanners and pipelines
  │
  ▼
Lex ── reports on team health and adoption (read-only)

Sam ── runs alongside every phase: sprint flow, KPIs, retros (read-only)
```

**You don't need all eight.** Use whichever buddy matches your role. A BA might only ever
talk to Ada. A developer primarily uses Cody. Your role guide (`for-roles/` in the framework pack,
the *Your Role* tab of the framework site) says which buddy to start with.

**Key terms you'll see in the examples below:**

| Term | What it means |
|---|---|
| **ADO work item** | A User Story, Feature, or Epic in Azure DevOps — the starting point |
| **Spec** | A structured Markdown file (`specs/US-1234.md`) that captures requirements + design for that work item |
| **Phase 01 (Requirements)** | Ada's territory — writing *what* the feature should do (acceptance criteria, edge cases) |
| **Phase 02 (Design)** | Aldo's territory — adding *how* it should work (data model, API contract, security) |
| **Phase 03 (Coding)** | Cody's territory — implementing the code against the approved spec |
| **`pending_design`** | A placeholder in the spec meaning "Aldo hasn't filled this in yet" — Ada leaves these during Phase 01 |

For the full workflow, see the phase guides (`phases/`) and the glossary (`00-taxonomy.md`) in the
framework pack — they are human docs, not shipped to a project.

---

## Why buddies (rather than just "use the skills")

The skills (pack source `framework/skills/<name>/SKILL.md`, installed into `.claude/skills/`, Agent
Skills format) are the procedures the AI follows — Claude Code, Copilot and Cursor load one when its
description matches the moment, or when you name it ("use the `sdlc-review-code` skill"). On their own
they still leave you to know which procedure fits and which other files to load.

Buddies are the same procedures + the right context already bundled + a friendly entry point.
The trade is: less typing per prompt, slightly less flexibility (a buddy is opinionated about
what files it loads). For day-to-day work the trade is good. For exotic tasks fall back to
invoking the skills directly.

Each buddy's **capability index** (built by setup, about 2 KB) lists every skill the project has: its
own with a one-line trigger each, then the core, knowledge and other roles' skills by name. It
doesn't copy the skills' *Rules that always apply*: each skill opens with them, so they are read
when it loads — also when a buddy does another role's work. What must hold without any skill is
`AGENTS.md`'s **Hard limits**.

## Setup — see the Set up guide

Installing the framework, joining a project, and connecting Azure DevOps are all covered in one
place: the **[Set up guide](../../00-setup.md)** (`00-setup.md` in the framework pack). In short: run `setup.bat` / `setup.sh` once —
it installs any prerequisites and configures your AI tool for you. The Dev Lead sets the project
up first; everyone else joins after (run `setup.bat` / `setup.sh` and paste the Dev Lead's
`project-setup.json` path when asked, to pre-fill the join).

**Where your buddy config lands** — setup installs the buddies and the skills for the tool(s) you pick:

| What | Cursor | Claude Code | GitHub Copilot |
|---|---|---|---|
| **Project rules** (committed) | `AGENTS.md` (read natively) | `AGENTS.md` (imported by `CLAUDE.md` via `@AGENTS.md`) | `AGENTS.md` (read natively) |
| **Entry file + primary buddy** | `.cursor/rules/<primary>.mdc` (always on) | `CLAUDE.md` (`@AGENTS.md` + the primary buddy, appended by setup) | `.github/copilot-instructions.md` |
| **Buddies** | `.cursor/rules/<name>.mdc` | `.claude/agents/<name>.md` | `.github/agents/<name>.agent.md` |
| **Skills** (committed) | `.claude/skills/<name>/` | `.claude/skills/<name>/` | `.claude/skills/<name>/` |
| **MCP config** | `.cursor/mcp.json` | `.mcp.json` | `.vscode/mcp.json` |

`AGENTS.md` (a managed block at the repo root) and `.claude/skills/` are committed and shared by all
three tools. The entry files, buddy files and MCP config are **project** files that setup writes and
git-ignores. BA / PO, UX Designer and
Scrum Master get a **light workspace** (sparse clone: `specs/`, `docs/`, `framework/`, `.claude/skills/`,
pipeline definitions, root files — no application code) with the same eight buddies installed;
`setup.bat --workspace full <project>` switches to the full repository.

---

## How to talk to your buddy (after setup)

| Tool | How to invoke a buddy | Example |
|---|---|---|
| **Cursor** | Your primary buddy is **always on** — just start chatting. To switch, type `@name` (e.g. `@cody`) in a new chat and Cursor pulls in that buddy's rule. The other buddies are manual rules (`alwaysApply: false`, no description): Cursor attaches one only when you `@`-mention it. Rules live in `.cursor/rules/`. | *"Read ADO US-1234 and draft the Story spec."* (Ada is already loaded) |
| **Claude Code** | Your primary buddy is in `CLAUDE.md` (setup appends it), which Claude Code loads on top of its own system prompt — just start chatting. For one task, `@agent-<name>` (or pick it from the `@` list) or *"use the ada agent to …"* runs another buddy as a sub-agent that does the task and answers back in your conversation; it also sees `CLAUDE.md`, and the identity line at the top of its buddy file tells it which persona is its own. A whole session as another buddy is `claude --agent <name>`, but it runs without Claude Code's own system prompt (Claude Code's design) — so prefer `@agent-<name>` for a task, or change your primary by re-running setup with another role. `/agents` only manages the agent files — it doesn't switch. | *"Use the ada agent to draft the spec for US-1234."* |
| **GitHub Copilot** | The primary buddy loads automatically; for the others, pick the buddy in the Copilot Chat **agent dropdown** (`.github/agents/<name>.agent.md`) | *"Ada, read ADO US-1234 and draft the Story spec."* |

**Example prompts for each buddy** (written with Cursor's `@name`; in Claude Code use `@agent-ada` or
say *"use the ada agent"*, in Copilot pick Ada in the agent dropdown):

```
@ada   Read ADO US-1234 and draft the Story spec. Phase 01 minimum bar only.

@faye  Read ADO US-1234 and create the Figma screens for it. Use our design system.
       Cover all interaction states.

@aldo  Requirements for US-1234 are approved. Add the technical design — data model,
       API contract, security posture.

@cody  Implement US-1234 acceptance criterion AC-3 (unexpected IdP error handling).
       Generate the integration test alongside the code.

@tess  Audit the test plan for US-1234. Are there gaps — missing edge cases, untested
       security threats, shallow assertions?

@rex   Generate the release notes for everything merging into today's release branch.

@lex   Weekly digest. How are the teams doing over the past 7 days? 6 sentences, no jargon.
```

### Working across roles

A buddy's role is a default, not a wall. Ask your buddy for another role's work — Cody for an ADR,
Tess for a fix in production code — and it does it: it loads that role's skill and follows its rules,
says which buddy normally owns the work, and offers that buddy a review (in Claude Code it can call
it with `@agent-<name>`; in Cursor and Copilot, open that buddy in a new chat). Some limits never
move, whoever is asked: the Tech Lead's approvals (`requirements_approved`, `design_approved` — a
buddy records them, never makes them), the spec gate, the Forbidden Patterns and other
non-negotiables, security and compliance gates and their waivers, Lex's read-only stance on project
artefacts (his listed exceptions only), and Sam never applying a framework-file change.

A buddy started by another agent — a sub-agent, one of Lex's assessment audits, a parallel stream —
skips the greeting, the menu, the git pull and the onboarding checks: it does the task and returns
the result and its open questions. It never commits or pushes.

---

## Updating the framework

The framework is versioned (`framework/VERSION`). When a new pack version is released,
the Dev Lead pushes the update and the whole team receives it via git pull.

### How updates flow

```
New SDLC pack version released
    ↓
Dev Lead re-runs:  setup.bat / setup.sh  → chooses "update"
    ↓
Script: v1.3.0 → v1.4.0
  ├─ Backs up team-customized files
  ├─ Refreshes framework/ files, the root AGENTS.md block and .claude/skills/
  │    (keeps agent.md §12 and the brownfield/assessment state; asks for `stack` if it isn't set)
  ├─ Removes retired framework files it can (unedited copies, e.g. the old framework/skills/*.md)
  ├─ Pushes: "chore(framework): TS-FRAMEWORK-MAINT update SDLC framework to v1.4.0"
  │    (protected branch: to a new sdlc/framework-v1.4.0-<yyyymmdd-hhmm> branch + a PR —
  │     tell the team after it merges)
  └─ Compares with framework/agents/.buddy-config.json and tells the Dev Lead what the TEAM must do:
       • reference-only update → team just pulls
       • buddy-behaviour update → team must RE-RUN their own setup
```

Coming from v1.39 or earlier? The switch to skills has a few extra steps: see
[Set up → Upgrading from v1.39 or earlier to v1.40](../../00-setup.md#upgrading-from-v139-or-earlier-to-v140-skills)
(`00-setup.md` in the framework pack)
and the [release notes, v1.40.0](../../RELEASE-NOTES.md#v1400-skills-on-the-agent-skills-standard-loaded-on-demand)
(in a project: `framework/RELEASE-NOTES.md`). Everyone runs setup from their own copy of the **new**
pack — check its `framework/VERSION`.

### What team members need to do — depends on the update

Two layers update differently:

- **Reference files** (committed: `agent.md` body, `AGENTS.md`, the skills in `.claude/skills/`, the
  buddy pages and the core's references in `framework/agents/`, guidelines, spec templates, docs,
  pipelines) reach everyone **automatically via the `git pull`** their buddy runs each session.
- **Each person's buddy config** (`.cursor/rules/*.mdc`, `.claude/agents/*.md`, `CLAUDE.md`,
  `.github/agents/*.agent.md`, `.github/copilot-instructions.md`, MCP config) is **generated locally
  and git-ignored**, with the buddy's persona (its page's System prompt), the shared buddy core
  (`_BUDDY_BASE.md`) and the buddy's capability index **baked in** — about 12 KB per buddy file. A
  `git pull` can't update it — only re-running your own setup does.

**When teammates re-run setup.** Each person's buddy files are built from the buddy core
(`_BUDDY_BASE.md`), the buddy's persona (only the System prompt of its page), a tool template
(`framework/CLAUDE.md`, `framework/copilot-instructions.md`), the list of installed skills (each
buddy's capability index is built from it) and the `stack` field. Setup records what they were in
`framework/agents/.buddy-config.json` (committed). If the Dev Lead's update changed any of them,
the script reports a **buddy-behaviour
change** and team members must **re-run `setup.bat` / `setup.sh`** (it pulls + regenerates their
config in one step); otherwise it is **reference-only** and a pull is enough. The core's references
(`framework/agents/core/`) and the pages' other sections are read at runtime, so a pull delivers
them. Skill bodies and
`AGENTS.md` itself always arrive by pull. The first update to v1.40.0 always needs the re-run. The
Dev Lead relays which case it is; the buddy also notes the version change after each pull.

### Protecting team customizations

When the team customizes a framework file (usually from Sam's Process Improvement Report — Sam
proposes and drafts, never applies), the buddy shows the Dev Lead the diff, changes the file only after
the Dev Lead approves, and registers it in `.framework-customized`. A guideline or pattern change needs
no setup re-run: the buddy runs `python framework/scripts/knowledge_skills.py`, which rebuilds the
knowledge skills the buddies read, and commits both together (G2 fails a PR whose knowledge skills are
stale). A buddy prompt or `_BUDDY_BASE.md` can't be customised for one project — setup builds every
buddy from the pack's copy — so a change to one is proposed as a framework version. The core's references (`framework/agents/core/`) and a page's other sections are read from the project's copy: register an edit there in `.framework-customized` like any framework file.

On the next **version** update, setup backs these files up to `.framework-backup/` (committed with the
update) and installs the new pack version. The Dev Lead merges the team's change back with Lex:
(1) Lex shows the diff; (2) applies it only after the Dev Lead says yes; (3) if a guideline or pattern
changed, runs `python framework/scripts/knowledge_skills.py`; (4) registers the path in
`.framework-customized` and commits everything in one commit. A change that would help every team is
better proposed as a framework version.

### What's always safe (NEVER overwritten)

| File | Why protected |
|---|---|
| `agent.md` (§12 project overrides) | Dev Lead fills this once per project |
| `product-context.md` | Project-specific context |
| `agents/memory/_lessons/*.md` | Team's institutional memory — grows over time |
| Personal memory files | Local only, not in git |
| `specs/*.md` | Work artifacts — never touched by the setup script |
| `docs/**` | Project documentation |

---

## ADO MCP requirement

Every buddy that interacts with ADO (Ada, Aldo, Cody for spec linking, Rex, Lex) expects the
**ADO MCP server** to be configured in your AI tool. The setup script creates the MCP config
file if you provide your ADO org + project during setup.

If you skip the ADO config, the buddies still work — they'll ask you to paste ADO content
manually, or skip the sync-back step. See
[Set up → Advanced / manual configuration](../../00-setup.md#advanced-manual-configuration)
(`00-setup.md` in the framework pack) for the full MCP setup runbook.

---

## Artifact sync — keeping the team in sync

Every project artifact (specs, ADRs, API docs, lessons, diagrams, deferred work, etc.)
must be pushed to the shared repo so the whole team can see it. **Buddies handle this
automatically — non-technical users never need to type Git commands.**

- **At session start:** your buddy runs `git pull --ff-only` silently to get the latest
  artifacts from the team. If it fails, the buddy warns you and continues with the local
  copy.
- **After any artifact is created or modified:** once you approve the content, your buddy
  offers: *"Want me to commit and push so the team has it?"* If yes, it runs
  `git add` → `git commit` → `git push` automatically.
- **If someone else pushed first:** the buddy pulls the remote version, merges your
  changes (appending, never overwriting), shows you the merged result, and pushes after
  your approval. No manual merge needed.

This applies to **all project artifacts** — specs, ADRs, `openapi.yaml`, diagrams,
`product-context.md`, `deferred-work.md`, lessons, test baselines, and everything else
that lives in the repo. The full protocol is in the `sdlc-sync-artifacts` skill
(`.claude/skills/sdlc-sync-artifacts/SKILL.md` in a project).

---

## When NOT to use a buddy

Buddies are opinionated. (Work that crosses roles is not a reason: any buddy does another role's work
when you ask — see *Working across roles* above.) Fall back to bare AI + manual context-pointing when:

- You need to bypass a buddy's guardrails for a one-off — e.g. an "out-of-scope refactor" that
  Cody would refuse, but the Tech Lead has authorised.
- A skill was added and your buddy's capability index doesn't list it yet — re-run setup.

In those cases, invoke the relevant skill directly by name (e.g. *"use the `sdlc-write-tests`
skill"*) with a one-shot prompt.

---

## Customising buddies

Three levels of customisation, from broadest to narrowest:

### Level 1 — Project-wide (shared by the team)

Don't edit the buddy files setup generates (`.claude/agents/<name>.md`, `.cursor/rules/<name>.mdc`,
`.github/agents/<name>.agent.md`): they are git-ignored and regenerated on every setup run. Tailor the
project in committed files instead:

- **Project-wide AI instructions** go in the root `AGENTS.md`, **outside** the managed block (setup
  refreshes only the block; Copilot reads the file when `chat.useAgentsMdFile` is on). Example:
  ```
  ## Project additions
  - Always use the project's logger (loguru) for new logging code.
  - Naming convention: prefix all FastAPI routers with `proj_`.
  ```
  Commit it; everyone gets it with their next pull. An exception to a base standard (`agent.md
  §1–§11`) is also recorded in `agent.md §12.11` (Waivers & exceptions to §1–§11).
- **A project procedure** is a project skill (a name without the `sdlc-` prefix) registered in
  `agent.md §12.16`. A **skill from another framework or the internet** goes through the same table:
  the Dev Lead adds the row, and setup shows its checksum and a risk scan and asks to approve it.
- **A change to a framework skill** goes into a new framework version, or — for this project only —
  the `.framework-customized` exception. A change to a buddy page or the core goes into a framework
  version only: setup builds every buddy from the pack's copy.

Which kind of file holds what, and how each loads: [`../CONTENT-MODEL.md`](../CONTENT-MODEL.md).

### Level 2 — Personal preferences (just for you, across all buddies)

Things like "I prefer terse responses", "skip preamble", "always confirm before writing files":

| Tool | Where to put personal rules |
|---|---|
| **Cursor** | **Settings → General → Rules for AI.** These apply to every conversation on top of any project rules or `@buddy` invocation. Not committed to the repo. |
| **Claude Code** | `~/.claude/CLAUDE.md` (user-scoped). Loaded on every session. |
| **GitHub Copilot** | No native user-scoped rules; use the starter-prompt pattern (prefix each session). |

This is also where the buddy **personal memory** layer lives (see the `sdlc-manage-memory` skill,
`.claude/skills/sdlc-manage-memory/SKILL.md` in a project) —
the buddy reads your local memory file at session start and adapts to your preferences
over time.

### Level 3 — Personal per-buddy overrides (just for you, one specific buddy)

If you want your own version of Ada with extra instructions that don't apply to Cody:

Append your additions at the bottom of the buddy file setup created for your tool:
`.cursor/rules/ada.mdc` (Cursor), `.claude/agents/ada.md` (Claude Code) or
`.github/agents/ada.agent.md` (Copilot). These files are git-ignored, so the change stays yours —
but setup **regenerates them on every re-run**, so keep a copy of your additions to paste back.

> **Which level should you use?** Most personal preferences (tone, verbosity, confirmation
> style) belong at Level 2 — they apply to all buddies. Per-buddy overrides (Level 3) are
> for role-specific workflow tweaks that only make sense for one buddy.

---

## Naming

The personified names (Ada, Aldo, Cody, Faye, Tess, Rex, Lex, Sam) are deliberately warm to lower the
adoption barrier for AI-novice users. They are entirely optional — every buddy file is also
identified by its role suffix (`-requirements-buddy`, `-architect-buddy`, etc.). Rename freely
to match your org's tone.

---

<details>
<summary><b>Reference — what the setup script does under the hood (per tool)</b></summary>

This is what the setup script automates. You should never need to do this manually, but it's
documented here so you understand what files exist and why.

### Cursor

The script extracts each buddy's **system prompt** and writes it to
`.cursor/rules/<name>.mdc` using Cursor's MDC format (Markdown with YAML frontmatter).

- **Primary buddy** (`alwaysApply: true`): loaded on every conversation automatically.
- **Other buddies** (`alwaysApply: false`, no description — Cursor's manual rules): the user types
  `@ada`, `@cody`, etc. in the chat panel and Cursor pulls in that buddy's instructions. Cursor never
  attaches one by itself, so a second persona doesn't join a conversation unasked.

Cursor reads the project rules from `AGENTS.md` at the repo root natively. The script configures MCP
servers in the project's `.cursor/mcp.json` (Cursor reads both that file and the user-level
`~/.cursor/mcp.json`; setup writes only the project one).

### Claude Code

The script extracts each buddy's **system prompt** and writes it to `.claude/agents/<name>.md`.
Claude Code auto-discovers agents in that directory. It also creates `CLAUDE.md` (imports
`AGENTS.md` via `@AGENTS.md`, a short note on what loads, and your primary buddy in an "Active buddy"
section, which Claude Code loads on top of its own system prompt — about 150 lines in all) and
`.mcp.json` (MCP config). In `.claude/settings.local.json` (Claude Code's personal settings,
git-ignored) it merges only the session-start hook entry and keeps the rest.

### GitHub Copilot

The script creates `.github/copilot-instructions.md`: a short note + the primary buddy embedded.
It doesn't repeat the project rules — VS Code reads the root `AGENTS.md` by default
(`chat.useAgentsMdFile`; keep it on). It also creates `.github/agents/<name>.agent.md` for **all
eight buddies** — Copilot custom agents: the primary buddy loads automatically; to switch buddies,
pick another one in the Copilot Chat **agent dropdown**. The script also creates `.vscode/mcp.json`
(ADO MCP).

### Skills (all three tools)

The script installs the skills into `.claude/skills/<name>/` (committed): the task skills from
`framework/skills/` plus the knowledge skills it generates from `framework/guidelines/*.md`
(`sdlc-stack-<stack>` for each stack in `agent.md §12.2`, `sdlc-devops-guide`) and
`framework/patterns/*.md` (`sdlc-architecture-patterns`), and any external skill approved in
`agent.md §12.16`. Claude Code, Copilot and Cursor all read that folder and load a skill's body only
when it applies. VS Code Copilot discovers the project skills in `.claude/skills/` on its own. In
Cursor, keep **"Include third-party Plugins, Skills and other configs"** on (Settings → Rules, Skills
and Subagents): it is how Cursor loads `.claude/skills/`. The knowledge skills are rebuilt from the
project's guidelines and patterns by `python framework/scripts/knowledge_skills.py` (shipped with the
framework; setup uses the same generator) — run it after you change one, and commit both.

### Rules files

The three AI clients share one rules file, `AGENTS.md`, which setup installs at the repo root
(a managed block, committed). Each tool adds its own entry file and buddies:

| Tool | Rules + buddies | What it does |
|---|---|---|
| **Cursor** | `AGENTS.md` + `.cursor/rules/*.mdc` | Project rules (always on) + buddy rules (primary always-on, others with `@name`) |
| **Claude Code** | `AGENTS.md` (via `CLAUDE.md`) + `CLAUDE.md` (primary buddy) + `.claude/agents/*.md` | Project rules (always on) + primary buddy (always on, in `CLAUDE.md`) + all buddies (`@agent-<name>` for a task; `claude --agent <name>` for a whole session, without Claude Code's own system prompt) |
| **GitHub Copilot** | `AGENTS.md` + `.github/copilot-instructions.md` + `.github/agents/*.agent.md` | Project rules + primary buddy (always on) + all buddies (agent dropdown) |

All three load the same org rules from `AGENTS.md` (and read the project settings in `agent.md §12`),
so the standards are identical regardless of tool.

</details>
