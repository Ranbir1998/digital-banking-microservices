# Content model — what goes where, and how it loads

> One page that says which **kind** of file each piece of the framework is, where it lives, and when an
> AI tool loads it. Use it when you add something — a rule, a procedure, a guideline, a template, a skill
> from another framework — and when you wonder why a buddy did or didn't "know" something.
> The framework pack's own tests (`tests/test_content_model.py`, not shipped to projects) enforce it.

## The seven kinds

| Kind | What it is | Lives in (framework pack) | In a project | Loaded |
|---|---|---|---|---|
| **Rule** | A constraint every answer must respect (spec gate, commit format, the Hard limits that hold with or without a skill, Forbidden Patterns FP-01…FP-11) | `framework/AGENTS.md` | root `AGENTS.md`, managed block, committed | **always**, by every tool: Cursor reads `AGENTS.md` natively, Claude Code through `@AGENTS.md` in `CLAUDE.md`, GitHub Copilot natively — VS Code reads it by default (`chat.useAgentsMdFile`; keep it on), so Copilot's instructions don't repeat it |
| **Buddy core** | Behaviour every buddy shows in every answer (greet first, end with a next step, readiness before deliverables, skill triggers, retry budget, sub-agent mode). The core holds Priority 0, the rules that always apply (one line each), the mandatory triggers and a list of references; the full text is in the references | `framework/agents/_BUDDY_BASE.md` (about 6 KB); its references in `framework/agents/core/`: `conversation.md`, `skills.md`, `working-rules.md`, `improvement-and-deferred.md`, `delivery-chain.md`, `gates-and-refusals.md`, `model-and-retry.md` | the core: embedded in each installed buddy; the references: `framework/agents/core/`, shipped with the framework, committed | the core **always**, for buddies; a reference **when its moment comes** (the core's list says when) — read at runtime, so a pull delivers a change |
| **Agent** | One buddy's persona (≤ 3.5 KB): identity and job, a menu whose items name the skill they start, the role rules that always apply, and "Your page" — the page and the sections to read when their moment comes. The rest is on the page: journey map, model tier, memory shape, reports, prerequisites, what it won't do (Rex: also G-1…G-9 and the gate wiring) and the `## Prompt reference — <Topic>` sections | `framework/agents/<buddy>.md`: the persona is its `## System prompt`; the other sections are on the same page | the persona, with the core and the capability index: `.claude/agents/<name>.md`, `.github/agents/<name>.agent.md`, `.cursor/rules/<name>.mdc` (generated, git-ignored; about 12 KB each); the primary buddy: also appended to Claude Code's `CLAUDE.md` (with the `@AGENTS.md` import and a short note: about 150 lines) and Copilot's `.github/copilot-instructions.md` ("Active buddy"), and Cursor's `.mdc` is always on. The page: `framework/agents/<buddy>.md`, committed | the persona when that buddy is active; a page section when its moment comes — read from the page at runtime, not installed |
| **Task skill** | A procedure used at one moment (draft a spec, review code, hand off, sync artifacts) | `framework/skills/<sdlc-verb-object>/SKILL.md` (+ `references/`, `assets/`; a role's procedure moved out of a buddy prompt is a reference of that role's skill, e.g. `sdlc-draft-spec/references/phase-01-handoff.md`) | `.claude/skills/<name>/`, committed | **on trigger**: the tool sees name + description; the body loads when it applies; references/assets only when the body points to them. Its *Rules that always apply* open the body, so they load with it; the capability index lists only the skill's name and trigger |
| **Knowledge skill** | Reference material looked up for a task (language recipes, architecture patterns, DevOps standards) | source: `framework/guidelines/*.md`, `framework/patterns/*.md` | `.claude/skills/sdlc-stack-<stack>/`, `sdlc-devops-guide/`, `sdlc-architecture-patterns/` — **generated** by setup and by `framework/scripts/knowledge_skills.py`, one topic file per section, committed | index on trigger, then **only the topic files the change touches** |
| **Template** | A form to fill in (ADR, PR description, release note, Mermaid diagram) | the `assets/` of the one skill that uses it; shared templates (spec templates, the platform gate doc) in `framework/specs/` and `framework/templates/` | same | when filling it |
| **Human doc** | Explanations for people (phases, role guides, setup guide, FAQ) | `00-*.md`, `phases/`, `for-roles/`, `adoption/`, `README.md` | **not shipped** | never by buddies — runtime text must not point at them |

Plus **project settings** — `framework/agent.md` §12 (machine fields such as `stack`, `brownfield_mode`,
`deploy_readiness`), read by setup and by the buddies field by field.

## The one-question test

Ask about the piece of content: **"When is it needed?"**

| Needed … | It is a … | Put it in |
|---|---|---|
| in every answer, by any AI tool | rule | `framework/AGENTS.md` |
| in every answer, by every buddy | buddy core | `_BUDDY_BASE.md`, as one line — keep it small (about 6 KB); the full text goes in the `framework/agents/core/` reference the core lists; prefer a skill trigger |
| only when one buddy is active | agent | that buddy's `## System prompt` if every answer needs it (≤ 3.5 KB); otherwise a section of its page, named under "Your page" — or, for a procedure, a reference of its role skill |
| at one moment, as steps to follow | task skill | `framework/skills/sdlc-<verb>-<object>/SKILL.md` |
| when looking something up for a task | knowledge | a guideline / pattern section (setup turns it into a topic file) |
| when filling in a document | template | the skill's `assets/` |
| by a person reading about the framework | human doc | `00-*.md`, `phases/`, `for-roles/` |

If the answer is "only sometimes", it is not always-on. The always-on budget per buddy is checked by
the pack's tests. The saving is on that always-on part and on sessions that don't need every
procedure: a flow that loads every skill it touches (for Ada: start-session, draft-spec,
prepare-deliverable, sync-artifacts, hand-off) can load about as much as one big file did.

## Skills — how they are organised

- **One skill = one task**, named `sdlc-<verb>-<object>` (`sdlc-draft-spec`, `sdlc-review-code`,
  `sdlc-hand-off`). Knowledge skills are named by subject (`sdlc-stack-java`, `sdlc-architecture-patterns`).
  `sdlc-` is reserved for the framework pack.
- **Agent Skills format** (agentskills.io): a folder with `SKILL.md`; YAML front matter `name` (= folder,
  a-z 0-9 and single hyphens, ≤ 64), `description` (≤ 1024 — *what it does* and *when to use it*: the
  tools pick a skill by it), `license`, `metadata` (`type: task|knowledge`, `buddies`, `phase`, `source`,
  `version`). Body under 500 lines, ~20 KB (the test allows 24 KB); bulky material in `references/`
  (read when …) and templates in `assets/`, one level deep, linked with relative paths.
- **Rules that always apply.** Every task skill has a section with exactly that heading right after its
  title and one-line intro: 3–8 bullets (≤ 900 bytes), each a *must* or *never* from the body whose
  breach would break a gate, a non-negotiable or a human gate. They open the skill, so they are read
  whenever it is loaded — by its owner or by another buddy doing that work; the capability index
  doesn't copy them. What must hold without any skill is `AGENTS.md`'s **Hard limits**. A buddy
  prompt names the skill to load and when — it doesn't summarise the procedure (a summary made
  models skip the skill).
- **Who owns a skill** is `metadata.buddies` — ownership only. Setup builds each buddy's **capability
  index** from the installed skills, so a buddy is never told about a skill the project doesn't have:
  its own skills (and the approved external ones) with a one-line trigger each, then the core,
  knowledge and other roles' skills by name — about 2 KB.
- **Workflow — the chain inside the task skill.** Right after its rules, every task skill has a
  `## Workflow`: numbered steps, each ending with `NEXT:`. Step 1 of a skill that produces a deliverable
  loads `sdlc-prepare-deliverable` (readiness); a knowledge step loads the stack skill, the patterns
  or the DevOps guide the work needs; the last steps load `sdlc-sync-artifacts` after the user approves
  and `sdlc-hand-off` when the phase ends. A model doesn't remember a moment named elsewhere — in the
  v1.40.0 eval the readiness gate ran before 1 of 23 deliverables and the stack skill before 6 of 17
  code changes — so the moment is a step of the procedure it belongs to (the pattern BMAD uses).
- **Mandatory triggers** for the core skills (`sdlc-start-session`, `sdlc-prepare-deliverable`,
  `sdlc-sync-artifacts`, `sdlc-hand-off`, `sdlc-manage-memory`, `sdlc-open-parallel-stream`) are in the
  buddy core's "Mandatory triggers" table — the fallback for work without a task skill, or with an
  approved external skill that replaced one (it has no Workflow); a buddy's role skills are listed in its
  capability index with their triggers.
  Other buddies' skills are another role's work: by default the buddy hands it off; when the user asks
  it for that work, it loads that skill and follows it (that skill's rules apply), says which buddy
  owns the work and offers the owner a review. The human approvals, the spec gate, the Forbidden
  Patterns and the security gates and waivers never move, whoever is asked.
- **Session start is a hook.** Setup writes the session-start hook for each person as one entry in
  Claude Code's `.claude/settings.local.json` (git-ignored, merged into what is there); GitHub Copilot
  (VS Code) and Cursor read Claude Code's hook settings too. It runs `framework/scripts/session_start.py`,
  which tells the calling tool from the hook's input and puts an "SDLC session status" block in the
  buddy's context: branch, behind / ahead after a fetch — and a fast-forward when the tree is clean and
  the branch only behind (v1.42.0; never a merge or rebase) — working tree, framework version
  against the person's memory, knowledge skills, stack, first session. The buddy loads
  `sdlc-start-session` only when the block says it is needed, or when there is no block — Copilot's
  hooks are in Preview (VS Code's Local harness reads Claude settings only with `chat.useClaudeHooks`
  on), Cursor runs `sessionStart` without waiting for it, and a managed policy
  (`allowManagedHooksOnly`) can block project hooks.
- **Path rules carry the knowledge step.** Setup also writes, per person and git-ignored, a few pointer
  rules each tool attaches when the agent reads or writes a matching file: Claude Code's
  `.claude/rules/sdlc-*.md` (`paths`), Cursor's `.cursor/rules/sdlc-*.mdc` (`globs`), Copilot's
  `.github/instructions/sdlc-*.instructions.md` (`applyTo`). One per stack in `agent.md §12.2` (its
  code and build files → that `sdlc-stack-<stack>` skill, the accepted-ADR rule for a new dependency,
  the code and test owners), one for pipelines / IaC (`sdlc-devops-guide`), one for ADRs, the API
  contract and architecture documents (`sdlc-architecture-patterns`), one for specs (readiness,
  approvals, the `ux:` block). Pointers only — the rules are in the skills; nothing is added to the
  always-on context. A team test had Cursor skip the Workflow's knowledge step in a third of sessions.
- **One install for every tool:** `.claude/skills/` is read natively by Claude Code, GitHub Copilot
  (VS Code) and Cursor (compatibility loading — keep "Include third-party Plugins, Skills and other
  configs" on). It is committed, so a `git pull` delivers a skill change.
- **When teammates re-run setup.** Each person's buddy files are git-ignored and built from the buddy
  core (`_BUDDY_BASE.md`), the buddy's persona (only the `## System prompt` of its page), a tool
  template (`framework/CLAUDE.md`, `framework/copilot-instructions.md`), the list of installed skills
  (each buddy's capability index is built from it) and the `stack` field. Setup records what they were
  in `framework/agents/.buddy-config.json` (committed). If the Dev Lead's update changed any of them,
  it tells the team to re-run setup; otherwise a pull is enough. The core references
  (`framework/agents/core/`) and the pages' other sections are read at runtime, so a pull delivers
  them; skill bodies, the knowledge skills and `AGENTS.md` itself always arrive by pull too. The first
  update to v1.40.0 always needs the re-run.

## Knowledge skills — loading only what the change needs

`agent.md §12.2` has the machine field `stack`, for example the line `stack: java, typescript-frontend`
(ids: `python`, `java`, `dotnet`, `typescript-backend`, `typescript-frontend`, `agentic-ai`). Setup detects
it on a brownfield repo, the Dev Lead confirms it, and only those `sdlc-stack-<id>` skills are installed
(all of them while the field is unset) — plus `sdlc-stack-agentic-ai`, always, because FP-06/07 and the
agent-code rules apply to any change that touches LangGraph / LangChain / agent code. Each knowledge
skill is an index: every `##` section of the source becomes a topic file, and a large section (over
~10 KB, such as *Recipes* or *Security-sensitive patterns*) is split by its `###` subsections. A buddy
reads the index and then only the topics the change touches — a new endpoint reads the endpoint recipe,
its error handling and the security topics it involves (about 13 KB, 20 KB with the index) instead of
the whole 68 KB Java guide.

The guideline files stay the single place to edit; the generated skill says so in every topic file.
The knowledge skills are built from the **project's** `framework/guidelines/*.md` and
`framework/patterns/*.md` by `framework/scripts/knowledge_skills.py` (shipped to the project; setup runs
the same generator). So a guideline or pattern change is:
**edit → `python framework/scripts/knowledge_skills.py` → commit both together** — no setup re-run;
teammates get both with their next pull. `knowledge_skills.py --check` lists stale skills and exits 1; G2 runs it, so a PR
that changes a guideline without the rebuild fails, and `setup --doctor` reports it. Register a changed
framework file in `.framework-customized`: a **version** update then backs it up to
`.framework-backup/` and installs the new pack version, and the merge-back is (1) show the diff,
(2) apply it after the Dev Lead says yes, (3) run the rebuild, (4) register the path and commit
everything in one commit. (Adding a stack to `stack` changes the installed skill list: the Dev Lead
runs setup (update).)

## Skills from other frameworks or the internet

An external skill is used **only** when the project approved it in `agent.md §12.16` (External skills):

| Column | Meaning |
|---|---|
| `name` | the skill's folder / front-matter name; never `sdlc-…` |
| `source` | a git URL, optionally `//<path-in-repo>` (e.g. `https://github.com/org/skills//pdf`), or a local folder |
| `version` | a tag or a commit — a branch is refused |
| `checksum` | `sha256:…` of the approved folder; leave it empty for a new skill — setup prints it and records it when the Dev Lead approves |
| `use_for` | the buddies that use it (`all`, or ids): the skill is listed only in those buddies' capability indexes |
| `mode` | `complement` (adds a procedure) or `replace:<sdlc-skill>` (the project uses it instead of that pack skill — only with `use_for: all`, since the pack skill is removed for every buddy). A core skill (`sdlc-start-session`, `sdlc-prepare-deliverable`, `sdlc-sync-artifacts`, `sdlc-hand-off`, `sdlc-manage-memory`, `sdlc-open-parallel-stream`) cannot be replaced, nor can a knowledge skill (`sdlc-stack-*`, `sdlc-devops-guide`, `sdlc-architecture-patterns` — change the guideline or pattern it is built from) — setup refuses both |
| `reviewed_by` · `reviewed_on` · `review_until` | who reviewed it, when, and until when the review holds |

**Approving one:** the Dev Lead adds the row with an empty `checksum`. On the Dev Lead's next setup run,
setup fetches the skill, shows its checksum and a risk scan, and asks *"Approve &lt;name&gt; for this project
and record its checksum in §12.16?"*. On yes it records the checksum and installs the skill, which is
committed with the run.

Setup vendors each approved skill into `.claude/skills/<name>/` (committed, so everyone gets the
reviewed copy), refuses it on a checksum mismatch, an expired review or a reserved name, and lists what a
reviewer must look at (scripts, pre-approved tools, download-and-run commands, instructions to override
or hide things, hidden Unicode, links outside the folder). A skill whose row is removed or has a
problem (expired review, branch pin …), or one edited after its review, is moved out of
`.claude/skills/` to `.framework-backup/external-skills/` on the next setup run (an edited external
skill is fetched again from its pinned source). `setup --doctor` reports drift and expired reviews,
fails an installed external skill with no valid row, and reports **personal skills that shadow the
project's** (in Claude Code a personal skill with the same name wins over the project's).

**Precedence:** rules (`AGENTS.md`, `agent.md`) > buddy core > pack skills > external skills — see
`agent.md §2` (Precedence & inheritance). A skill adds a procedure; it never overrides a rule.

## Changing things

- **A framework file** (rules, core, a buddy, a pack skill, a guideline) changes through a new framework
  version; a project-only change uses the `.framework-customized` exception (the `sdlc-sync-artifacts`
  skill, "Customization tracking"). The buddy shows the diff, applies it only after the Dev Lead
  approves, and registers the path; Sam proposes and drafts, never applies. A guideline or pattern
  change also needs `python framework/scripts/knowledge_skills.py` before the commit (see above). A
  buddy prompt or the core can't be customised for one project — setup builds every buddy from the
  pack's copy — so a change to one is proposed as a framework version. The core's references (`framework/agents/core/`) and a page's other sections are read from the project's copy: register an edit there in `.framework-customized` like any framework file. On a
  version update a registered file is backed up to `.framework-backup/` (committed with the update)
  and replaced: merge the change back the same way. An unregistered edit is overwritten without a
  backup.
- **Project-wide AI instructions** go in the root `AGENTS.md`, outside the managed block (setup
  refreshes only the block). Claude Code, Cursor and GitHub Copilot read them — VS Code reads the root
  `AGENTS.md` by default (`chat.useAgentsMdFile`; keep it on).
- **A project skill of your own**: give it a name without the `sdlc-` prefix, register it in §12.16 like
  an external one (source = its folder, a fixed `version` — not a branch name — and the three review
  columns filled in), and setup treats it the same way. Kept in `.claude/skills/<name>/` itself (source
  = that folder), it is edited in place. To change it: edit it there, then the Dev Lead runs setup
  (update) — setup shows the change, asks to approve it again and records the new checksum in §12.16
  (it doesn't move the skill out) — and commits the edit with the new checksum. Until then
  `setup --doctor` reports the checksum drift.
