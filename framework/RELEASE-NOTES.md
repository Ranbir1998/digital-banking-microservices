# Release Notes

> **What each release adds, changes and deprecates — and what you need to do to take it.**
> For the complete historical record of every change, see `CHANGELOG.md` in the framework pack (setup
> ships these release notes into a project as `framework/RELEASE-NOTES.md`; the changelog stays in the
> pack).
>
> Newest release first. Each entry starts with the **contents** of the release, then covers **upgrade
> impact**: who is affected, what to do, how to verify, how to roll back.

---

## v1.42.0 — lessons and memory: per person and project, nothing lost, a way back to the framework

**Released:** not yet (unreleased)

**In one line:** your buddy's personal memory moves into the project folder (git-ignored, the same file in
every AI tool), proposals you didn't answer wait for you instead of vanishing, lessons merge without
conflicts, the Azure DevOps sync names operations instead of tools that didn't exist, and a monthly
feedback pack brings your KPIs to the framework team with nothing private in it. v1.42.0 builds
on v1.41.0.

### What changes for you

- **Everyone — personal memory:** `.sdlc/memory/<buddy>-memory.md` in the project (git-ignored, never
  committed). One per buddy and project: notes from another project no longer leak in, and the file is
  the same whether you use Claude Code, Cursor or Copilot. Setup (update) copies your old home-folder
  file once — it may hold other projects' notes: ask your buddy to prune them. The old file is untouched.
- **Everyone — pending proposals:** a lesson or guardrail you didn't answer is kept in
  `.sdlc/memory/_pending.md` and offered at your next session ("Pending memory proposals: N").
- **Everyone — writing a lesson:** each entry has `By: <person> (<buddy>)`; add
  `Framework impact: <change>` when the lesson shows a gap in the framework itself — Sam turns it into a
  Framework action.
- **Dev Lead:** curate lessons weekly ("Lex, curate lessons"); the session status shows when it last
  ran. A starter lesson you delete stays deleted.
- **Dev Lead — the framework feedback pack (monthly):** download the `framework-feedback` artifact of
  the metrics pipeline (or build it: `agent.md §12.17`), read it, and send it to the address in §12.17
  (a placeholder until the framework team sets it). It holds counts, rates and framework names only — no
  names, prompts, code, work items or project details; the builder refuses to write a pack that looks
  private. Teammates can add their session counts: `python framework/scripts/feedback_pack.py sessions`.
  Commit `framework/feedback-id` (a random id) when setup creates it.
- **Everyone — the model and an up-to-date branch:** use a Sonnet- or Opus-class model for the buddies;
  Haiku-class models load the right skills but skip steps inside them (measured: the session-start pull,
  0 of 24 sessions). The session-start hook now fast-forwards your branch itself when it is clean and
  only behind; where the hook can't run (Claude Code with a managed-hooks-only policy), `git pull` before
  you start. To get the hook there too, send your Claude Code admin the request in `00-setup.md` ("Ask
  your Claude Code admin").
- **Angular projects:** G1 now writes JUnit results for both Angular test builders, so your ACs no
  longer block for want of evidence. Nothing to add to the project (the reporter is installed for the
  run only).
- **Azure DevOps:** setup (update) pins the server to `@azure-devops/mcp@2.11.0` and loads only its
  work-item tools (15 of 44 — about 14k fewer tokens in every session); a `-d` list you set yourself is
  kept. Buddies call the operation through the tool your server lists (`agent.md §10` "ADO operations").

### Upgrade

- **Who:** every project on v1.41.0.
- **Do:** the Dev Lead runs setup (update) from the v1.42.0 pack and commits (it adds `.sdlc/` to
  `.gitignore` and an SDLC block to `.gitattributes`). Each person then runs setup for their role once,
  which copies their memory files.
- **Verify:** `framework/VERSION` shows `1.42.0`; `.sdlc/memory/<buddy>-memory.md` exists for anyone who
  had memory; `git check-ignore .sdlc/memory/x` prints the path; the session status shows "Lessons last
  curated" or "never curated".
- **Roll back:** re-run setup from the v1.41.0 pack. The old home-folder memory files were never
  changed, so a rollback finds them as they were (minus anything written since).

---

## v1.41.0 — the gates close the bypasses an outside review found

**Released:** not yet (unreleased)

**In one line:** an independent comparison with BMAD (22 October) found ways to get a change through the
gates without what they are meant to check — a self-written security baseline, a waiver that hides a
secret, a `hotfix/` branch or an invented `TS-*-MAINT` id that switches the spec gates off, an AC
"covered" by a test that never ran. Each one is now closed, and each is a regression test that must
stay blocked. v1.41.0 builds on v1.40.0: take v1.40.0 first.

### What changes for you

- **Dev Lead / Tech Lead — waivers:** every active waiver in `agent.md §12.11` needs owner, ADR, granted,
  expiry and the new **Approved by** column, all filled in (no placeholders). Setup adds the column and
  lists the rows to fill. An incomplete or over-renewed row is not active: the finding it covered fails
  its gate. A leaked secret can be waived only by a file- or fingerprint-scoped row.
- **Everyone — the spec gates judge the diff, not the branch name.**
  - `TS-FRAMEWORK-MAINT`, `TS-DEPS-MAINT` and `TS-LINT-MAINT` are the only maintenance ids, each for its
    own files. A "maintenance" commit that also changes product code needs its Story or Task.
  - `hotfix/<slug>`, and the new `lite/<slug>`, skip the spec gates only for a **lite change**: at most
    50 changed product-code lines in at most 5 files (test lines don't count), a test changed with
    them, and no endpoint, `docs/api/`, dependency or build file, migration, `framework/` file,
    pipeline or security code. Anything bigger is a Story or Task with its spec (a production hotfix
    still gets its post-hoc Story, as before).
  - A change to `docs/api/` merges with an approved design (`design_approved`), not as a draft-stage
    document commit. The same for `docs/ops/platform-prerequisites-*.md`.
- **Developers / testers — AC evidence:** G1 maps each AC to a test **that ran and passed**, read from
  the JUnit / `.trx` results of the same run. Keep the Test ID in the test's method or function name
  (or its title). **Angular** on the Karma or unit-test builder writes no JUnit report: add
  `karma-junit-reporter` (or a JUnit reporter for the unit-test builder) or its ACs block.
- **G1 enforces the coverage floor** (`agent.md §12.5` and the root pipeline's `coverageThreshold`, 80 % by default); lowering it is a
  `COVERAGE-FLOOR` waiver. The flake quarantine limit is 24 hours, counted in hours.
- **Security baseline (G3-Static):** a PR cannot add entries to `security-baseline.json` on its own.
  Adopting a gate's current findings is a deliberate run with `securityBaselineAdoptGate: <gate>`.
- **Scanners are pinned:** Opengrep, osv-scanner and grype are checked against SHA-256 sums and ZAP runs
  by image digest. A scanner that errors, an unknown severity floor or an empty SBOM fails its gate.
  FP-05 (hard-coded credentials) is three Opengrep rules, and its findings are treated as secrets.
- **Setup:** it installs the pre-commit hook (`core.hooksPath = framework/hooks`; a different hooks path
  is kept, with a warning). With no gitleaks installed, the hook warns and lets the commit through; G1
  still scans. Setup never overwrites a `CLAUDE.md` or Copilot instructions file the team committed: your
  buddy goes to `CLAUDE.local.md` / `.github/instructions/sdlc-buddy.instructions.md` (git-ignored).

### Upgrade

- **Who:** every project on v1.40.0.
- **Do:** run setup (update) from the v1.41.0 pack, then fill the **Approved by** column it lists. Check
  that your test runner writes JUnit / `.trx` results (Python, Vitest, Jest, Maven, Gradle and .NET do
  in G1 already; Angular needs a reporter). Make sure `security-baseline.json` on the target branch is
  the one you want to keep.
- **Verify:** `framework/VERSION` shows `1.41.0`; `python setup-project.py --doctor` is green; a PR's G1
  log shows the AC coverage job reading `g1-evidence` and the coverage floor step.
- **Roll back:** re-run setup from the v1.40.0 pack. The "Approved by" column can stay (v1.40.0 ignores it).

---

## v1.40.0 — skills on the Agent Skills standard, loaded on demand

**Released:** not yet (unreleased)

**In one line:** the buddies stop carrying everything in every session. The project rules move to one
`AGENTS.md` that every AI tool reads, procedures and guidelines become skills that load only when
needed, and a buddy's always-on file shrinks from 125–248 KB to about 12 KB: a 6 KB core, a short
persona and an index of its skills. Everything else (the journey map, model tier, Rex's guardrails, the
core's explanations) is read from a file when its moment comes, and the rules that must hold without
any skill are `AGENTS.md`'s new Hard limits. A full flow loads less than v1.39.3 too.

### What changes for you

- **Everyone:** the rules every AI follows (spec gate, commit format, Forbidden Patterns FP-01…FP-11)
  are in the root **`AGENTS.md`**. Procedures (draft a spec, review code, hand off, sync artifacts…) are
  **skills** in **`.claude/skills/`**, which Claude Code, GitHub Copilot and Cursor all read. Both are
  committed: after this upgrade, a skill or rule change arrives with a plain `git pull`.
- **Everyone: a buddy helps with another role's work when you ask.** Ask Cody for an ADR or Tess for
  a production fix and it does it: it loads that role's skill and follows its rules, says which buddy
  normally owns the work, and offers that buddy a review. What never moves, whoever you ask: the Tech
  Lead's approvals (a buddy records `requirements_approved` / `design_approved`, never makes them), the
  spec gate, the Forbidden Patterns, the security gates and waivers. Each task skill opens with
  *Rules that always apply*, and setup installs those rules with every buddy, so they hold even before
  the skill is loaded. A spec status changes only after its decider's explicit approval, recorded in
  `ado_sync_log` (who decides and who records each transition: the `sdlc-hand-off` skill).
- **Everyone: skills load at their step, and the session start is a hook.** Each task skill now carries
  its own ordered **Workflow**: readiness first, then the knowledge the work needs (your stack's
  guidelines, the patterns, the DevOps guide), sync after you approve, and hand-off at the end of a
  phase. Before, a model often skipped the skills around the task: in 76 test sessions the readiness
  check ran before 1 of 23 deliverables.
  - Setup also adds a **session-start hook** for you, one entry in Claude Code's
    `.claude/settings.local.json` (yours, git-ignored, merged with what is there). Copilot and Cursor
    read it too.
  - **Copilot users:** VS Code's hooks are in Preview. They need `chat.useHooks`, and for the Local
    harness also `chat.useClaudeHooks` (it reads Claude settings files only with it). Without them the
    buddy runs the session start itself.
  - The hook runs `framework/scripts/session_start.py`, which tells the buddy your branch, whether a
    pull is due (it fetches, never pulls), the framework version, the stack and whether this is your
    first session.
  - No hook (your organisation blocks hooks, or Copilot's Preview hooks are off): the buddy runs the
    session start itself, as before.
  - To be sure a skill runs, start the task with it: `/sdlc-implement-story US-1236`.
- **A buddy started by another agent** (a sub-agent, Lex's assessment audits, a parallel stream) skips
  the greeting, the menu and the git pull, does the task and returns the result with its open
  questions; it never commits or pushes.
- **BA / PO, UX Designers and Scrum Masters:** setup gives you a **light workspace** — a sparse clone of
  `specs/`, `docs/`, `framework/`, `.claude/skills/`, the pipeline definitions and the root files, no
  application code (you never edit it; your buddy still commits and pushes your work). A file outside
  it is "not downloaded", not missing: the buddy offers to add the folder or reads one file from git.
  `setup.bat --workspace full <project>` turns it into the full repository. Everyone else keeps the
  full clone.
- **Aldo and Sam are installed in full.** The installer cut both prompts at their first inner code
  block, so the installed Aldo had no design self-review or handoff and Sam no feedback loop,
  process-improvement report or handoff. Fixed for every tool, including Copilot's
  `copilot-instructions.md`.
- **Developers, QA, Architects, DevOps:** coding guidelines load **per stack and per topic**. The
  project's stacks are the new `stack` field in `agent.md §12.2`; a buddy reads the guideline index and
  only the recipes the change touches. `sdlc-stack-agentic-ai` is always installed: its rules (FP-06/07)
  apply to any change that touches LangGraph / LangChain / agent code.
- **Brownfield teams:** a lite spec (`specs/US-####-lite.md`) at `active` passes the spec gate, Cody's
  and Tess's checks and G1: its GIVEN/WHEN/THEN ACs and its `test_mapping` table stand in for
  `test_preview` / `edge_cases`. It graduates through the normal gates: Ada drafts the full spec → the
  Tech Lead approves the requirements → Aldo's design (Faye's `ux:` block for UI, Tess's `test_preview`
  audit) → the Tech Lead approves the design → Ada sets the lite spec `graduated`.
- **Claude Code users:** your primary buddy is in `CLAUDE.md`. Setup appends it (an "Active buddy"
  section: the always-on core, the buddy's prompt and its capability index), and Claude Code loads it
  on top of its own system prompt; `CLAUDE.md` also imports `@AGENTS.md`. For one task, `@agent-<name>`
  (or pick it from the `@` list) or *"use the &lt;name&gt; agent"* runs another buddy as a sub-agent:
  it does the task and answers back in your conversation. The sub-agent also sees `CLAUDE.md`; the
  identity line at the top of each buddy file tells it which persona is its own. A whole session as
  another buddy is `claude --agent <name>`, but it runs without Claude Code's own system prompt
  (Claude Code's design) — so prefer `@agent-<name>` for a task, or change your primary buddy by
  re-running setup with another role. `/agents` only manages the agent files — it doesn't switch
  buddies.
- **Copilot users:** buddies are custom agents — pick one in the **Chat agent dropdown**. The paste-in
  files in `.github/buddies/` are gone.
- **Cursor users:** keep Cursor's **"Include third-party Plugins, Skills and other configs"** switch
  **on** (Settings → Rules, Skills and Subagents). It is how Cursor loads `.claude/skills/`: with it
  off, the buddies have no skills. (The old advice, for Cursor + Claude Code, was to switch it off.)
- **Two tools on one machine:** in VS Code, Copilot also lists `.claude/agents/`, so each buddy
  appears twice in the agent dropdown (the same buddy either way); Cursor with the switch on also sees
  `.claude/agents/`. Both tools also read `CLAUDE.md`, which carries your primary buddy, so it loads
  twice. In Copilot, turn `chat.useClaudeMdFile` off in your VS Code user settings if you use both.
  In Cursor the switch has to stay on (for the skills), so the primary buddy is in its context twice.
- **Teams that customised a framework skill:** skills moved to new folders, so an edited old skill file
  is kept, not overwritten. You re-apply the change in the new skill (step 5 below).
- **Teams that customised a guideline, pattern or other framework file** (listed in
  `.framework-customized`): the update backs it up to `.framework-backup/` and installs the v1.40
  version. You merge your change back (step 5 below). A guideline or pattern change no longer needs a
  setup re-run: the buddies read guidelines and patterns through knowledge skills, and
  `python framework/scripts/knowledge_skills.py` rebuilds them from the project's files — edit,
  register the file in `.framework-customized`, run it, commit it all together. G2 fails a PR whose
  knowledge skills are stale (`--check`), and `setup --doctor` fails it. A buddy prompt or the buddy core
  can't be customised for one project (setup builds the buddies from the pack): propose such a change
  as a framework version.
- **Skills from outside the framework** are allowed only when approved in `agent.md §12.16` (pinned
  version, checksum, reviewer, review expiry). See `framework/CONTENT-MODEL.md`.
- **Dev Leads on a protected branch:** each setup run that can't push to the branch pushes a new
  `sdlc/framework-v<version>-<yyyymmdd-hhmm>` branch and opens a pull request (or prints how, without
  the Azure CLI); it reports a push only when the remote has the commit. Tell the team after the PR
  merges (step 4 below).

### Upgrading — step by step

**Dev Lead (once per project):**

1. **Get the v1.40 framework pack** and check that its `framework/VERSION` shows `1.40.0`. Then
   **start from an up-to-date clone** of the branch you deploy the framework on (usually the default
   branch), with no uncommitted changes.
2. **Run `setup.bat` / `setup.sh`** from the v1.40 pack, pick **Dev Lead**, point it at the project and
   choose **1 = update**. Nothing you configured is re-asked.
3. **Answer the stack question.** On a repo with code, setup detects the stacks (`pom.xml` → java,
   `*.csproj` → dotnet, Angular/React → typescript-frontend, …) and shows them: press Enter to keep
   them, or pick others. With nothing detected or recorded, Enter installs every stack until you set
   `stack` in `agent.md §12.2` and re-run. `sdlc-stack-agentic-ai` is installed whatever you pick.
4. **Setup does the rest and pushes it in one commit:**

   | | Your local folder | The remote repository | Your teammates |
   |---|---|---|---|
   | Old `framework/skills/*.md` and `framework/skills/platform-profiles/` | deleted (untouched copies) | the deletions are in the update commit | gone after their next `git pull` |
   | New `AGENTS.md` and `.claude/skills/` | written | committed in the same commit | arrive with the pull |
   | `agent.md`: `stack` (§12.2), External skills table (§12.16), §12.13 text, §12 pointers to retired skill files; the shared §1–§11 brought to the pack's text (the previous copy goes to `.framework-backup/`; left alone if `framework/agent.md` is in `.framework-customized`) | updated in place; your other settings are kept | committed | arrive with the pull |
   | Old per-person files: `.github/buddies/`, `.cursor/rules/org-standards.mdc`, the old `CLAUDE.md` / `copilot-instructions.md` content | removed or regenerated | never in the repository (git-ignored) | each person's own setup re-run replaces them (teammate step 3 below) |
   | `.gitignore` | `.github/agents/` and `.claude/settings.local.json` (Claude Code's personal settings) added; an old inline-comment line fixed | committed | arrive with the pull |
   | Your root `azure-pipelines.yml` (copied earlier) | bare `- template: azure-pipelines.gN.yml` lines repaired to `/framework/pipelines/…` (they could not compile at the root) | committed | arrive with the pull |
   | `framework/agents/.buddy-config.json` | written: what everyone's buddy files are built from | committed | lets the next update tell "just pull" from "re-run" |

   If the branch is protected and refuses the push, setup asks **branch / retry / skip**. *branch*
   pushes the commit to a new branch each run, `sdlc/framework-v<version>-<yyyymmdd-hhmm>`, and
   reports the push only when the remote has the commit. It opens the pull request with the Azure CLI;
   without `az` it prints the steps to open it yourself. The upgrade (including the cleanup) reaches
   the branch when that PR merges. Then bring your local default branch up to date with the command
   setup prints: `git checkout <branch>; git pull --rebase origin <branch>` (your local update commit
   is the one in the merged PR).
5. **Read the "Upgrading to v1.40.0" summary** setup prints at the end. It lists what is left to you:
   - **A `KEPT` old skill file** means your team had edited it. Re-apply the change in the new skill
     folder that the cleanup line names, under `.claude/skills/<skill>/`. Then replace the old path in
     `.framework-customized` with the new one, delete the old file, and commit.
   - **Customised files backed up** (the files listed in `.framework-customized`, e.g. a guideline):
     the update saved your team's copy in `.framework-backup/` and installed the v1.40 version. Merge
     your change back — ask Lex. He (1) shows the diff, (2) applies it only after you say yes,
     (3) runs `python framework/scripts/knowledge_skills.py` if a guideline or pattern changed, and
     (4) registers the path in `.framework-customized` and commits it all in one commit. No setup
     re-run is needed for a guideline or pattern; a commit without step 3 fails G2.
   - **A §12.13 note** means your `agent.md` still mentions `use_optimized_guidelines`, and you had
     edited that text, so setup left it alone. Delete the bullet: the `.opt.md` files no longer exist.
6. **Tell the team.** Setup's *TELL YOUR TEAM* message says it: this is a buddy-behaviour update, so
   everyone re-runs their own setup once, from the v1.40 pack (`framework/VERSION` 1.40.0). If setup
   pushed to a PR branch, tell the team only **after the PR merges**: a teammate who pulls or re-runs
   before that still gets the old version.

**Every teammate (once):**

1. **Get the v1.40 framework pack** (your own copy) and check that its `framework/VERSION` shows
   `1.40.0`. Setup run from the v1.39 pack regenerates the v1.39 buddies without a word — it can't
   know about v1.40. (From v1.40 on, setup warns when its pack is older than the project.)
2. `git pull` (or let your buddy pull at session start).
3. Re-run `setup.bat` / `setup.sh` from the v1.40 pack, pick your role and your existing project folder
   (BA/PO, UX and Scrum Master light workspaces get `.claude/skills` added). It regenerates your
   buddy files for the new layout and removes the retired ones. If the project is still on v1.39 (the
   Dev Lead's update isn't merged yet), setup stops without changing anything — wait for the update.
4. Copilot: choose your buddy in the Chat agent dropdown. Cursor: check the third-party switch is on.
5. If you keep personal skills, any whose name starts with `sdlc-` (in `~/.claude/skills`,
   `~/.copilot/skills`, `~/.cursor/skills` or `~/.agents/skills`) would override the project's. Delete or
   rename them. `setup --doctor` lists them.

### How to verify

- `python setup-project.py --doctor <project>` from the pack folder (`setup.bat --doctor` pauses at the
  end, so scripts use the `python` form): **[OK]** for `AGENTS.md`, `Skills (.claude/skills/)` and
  `Stack`, and no `[FAIL]`. It fails (exit 1) on an installed external skill without a valid §12.16
  row, with an expired review or a changed checksum, and on knowledge skills older than their
  guideline or pattern; it warns about edited framework skills and personal skills that shadow the
  project's.
- `python framework/scripts/knowledge_skills.py --check` exits 0 (the knowledge skills match the
  project's guidelines and patterns — G2 runs the same check).
- `git ls-files AGENTS.md .claude/skills` lists the new files; `git ls-files framework/skills` is empty
  (or only the files you kept on purpose).
- Ask any buddy *"what can you do?"*: it answers from its capability index. In Claude Code, `/agents`
  lists the eight buddies (it only lists and edits them — to work with one, see *Claude Code users*
  above); in Copilot, the agent dropdown does.

### Rollback

1. **Keep the backups first.** The update commit also committed `.framework-backup/` (your team's
   copies of the files listed in `.framework-customized`), so reverting it removes them too. Copy out
   what you need before you revert (or later: `git show <update-commit>:.framework-backup/<path>`).
2. **Revert the update commit** and push: `git revert <update-commit>`. If the update reached the
   branch through a pull request, revert its merge commit with `git revert -m 1 <merge-commit>`; on a
   protected branch the revert itself goes through a pull request. The revert restores the old skill
   files and removes `AGENTS.md` and `.claude/skills/`.
3. **Delete `.github/agents/`** in every checkout that used Copilot: the v1.39 `.gitignore` doesn't
   ignore it, so the v1.40 agent files would stay, show in Copilot's dropdown and could be committed.
4. Everyone re-runs setup **from the previous framework pack** (v1.39.x) to regenerate their old buddy
   files.

---

## v1.39.4 — Java and .NET in the gates, every commit traced, current guidelines

**Released:** 2026-10-18

**In one line:** Java and .NET projects get gates that run their own tests and lint; G2 checks every
commit of a PR; the Spring Boot, Angular and .NET guidelines move to current releases; and every
language guide gets a full secure-coding section.

### What changes for you

- **Everyone:** re-run setup (update) — it ships two new files (`framework/pipelines/checkstyle-fp.xml`,
  `framework/pipelines/scripts/coverage-floor.py`) and the updated templates and guidelines.
- **G2 now checks every commit in the PR, not one per branch.** A PR commit with no spec id
  (`US-`/`TS-`, a `TS-*-MAINT` id, or `E-`/`F-` on a spec-document-only commit) **fails G2**, and every
  spec the commits cite must exist and be approved. Fix by rewording the commits (or squash with a
  compliant title) before the PR. A missing Conventional Commits prefix (`feat(scope): US-1234 …`) is
  only a **warning**; set root `requireConventionalPrefix: true` to make it fail.
- **Java and .NET repos:** G1 no longer mistakes the pack's own Python scripts for your stack. It now
  detects `pom.xml` / `build.gradle(.kts)` and `*.sln` / `*.csproj`, runs your tests (JaCoCo /
  coverlet coverage) and gates **coverage on changed lines** like Python and JS — so a repo whose G1
  was red for the wrong reason may now be red for a real one. .NET test projects need the
  `coverlet.collector` package. G2 adds Checkstyle's Forbidden-Pattern rules (+ Spotless when your
  build declares it) and `dotnet format --verify-no-changes`, on changed files.
- **Angular workspaces:** G1 runs `ng test` with the right flags (it failed before on an Angular +
  Vitest project).
- **New default versions:** `javaVersion` **21**, `dotnetVersion` **10.x**, `nodeVersion` **24.x**
  (Node 20 is end-of-life). A project still on .NET 8 or Node 22 sets the root parameter
  (`dotnetVersion: '8.x'`, `nodeVersion: '22.x'`) — a `net8.0` test project needs the .NET 8 runtime.
- **Security baseline:** OWASP **ASVS 5.0 Level 2** by default; record another level as `asvs_level` in
  `agent.md §12.5` (below L2 needs a §12.11 waiver). The security review adds the OWASP LLM Top 10 2025
  and the Agentic Top 10.
- **Guidelines:** Spring Boot 4.1 (`java.md`), Angular 21+/22 (`typescript-frontend.md`), .NET 10 LTS
  with plain handlers instead of MediatR (`dotnet.md`, MediatR 13 is commercial). Every guide opens its
  security section with a Secure coding approach. Code your teams copied from the old guides keeps
  working; new code should follow the new recipes.
- **Smaller:** setup no longer crashes when its output is redirected on Windows; documentation no longer
  claims checks the pipelines don't run (`agent.md §9.1`, TOOLING-BOM, preflight flags).

### How to verify

- `python -m pytest tests -q` is green.
- On a Java or .NET repo, G1's *Detect stack* step prints `HasPython=false HasJava=true` (or
  `HasDotnet=true`) and the matching test job runs.
- Open a PR with one commit lacking a spec id: G2's spec alignment lists it as `[block]`.

### Rollback

Pin the previous `framework/VERSION` (`1.39.3`) and re-run setup. To keep v1.39.4 but relax one change:
set `dotnetVersion` / `nodeVersion` / `javaVersion` back in the root pipeline, or `HasJava` / `HasDotnet`
to `false` as pipeline variables while a test suite is made CI-ready.

---

## v1.39.3 — brownfield gates that can go green

**Released:** 2026-10-06

**In one line:** fixes the findings from the second adoption run (v1.39.1, a real brownfield repo, end
to end) that kept G3 red for everyone, gave false confidence, or blocked a brownfield team following
the pack's own route.

### What changes for you

- **Everyone:** re-run setup (update) — the FP rules files changed, and an update now also creates a
  missing `docs/ops/gate-config.md` and inserts the §12.11 waiver table the gates require.
- **G3-Static can pass:** the SBOM no longer requires SPDX (set `sbomSpdx: true` only if your
  osv-scanner pin writes it); dependency findings are one per vulnerability with their own severity, so
  far fewer "critical"s; non-standard licence names are review items, not blocks.
- **Baselines:** new seeds record `id:path`, so a seeded finding no longer exempts its rule everywhere.
  **Existing baselines keep working**; `--verify` warns about rule-wide entries — re-seed when convenient.
  `--verify` now counts only what the gate would block (waived and below-floor findings don't fail it).
- **Waivers:** a file-scoped waiver now matches dotfiles (`.env.example`, `.github/…`).
- **Shared repositories:** `scanPaths` / `scanExcludePaths` scope G3's scanners to your component.
- **G1:** a test file that fails at import can now be CI-deferred, and it is counted.
- **Onboarding mode** (`gate_onboarding_mode: true`) now lets the G3-Static security scans run while
  old tests are still red — not only G2. The deploy tier is not affected.
- **Deploy tier:** never runs on a pull request; it has its own condition (`g3DeployStageCondition`).
  The image scan now runs (current Grype), and `warn` mode never pushes an unscanned image. ZAP's own
  exit code no longer skips the DAST gate, and its reports are written.
- **Traceability:** a maintenance id no longer exempts a product PR; merges are judged by their parents,
  and a work item that doesn't exist in ADO now fails the check.
- **Onboarding mode from day one:** `gate-config.md` now carries `onboardingMode` from §12.10, and
  preflight fails a pipeline that is more permissive than §12.10 (warns if stricter).
- **G3-Deploy needs its platform pre-flight:** with the deploy tier on, preflight requires
  `docs/ops/platform-prerequisites-<env>.md` at `go` (`targetEnv` defaults to `dev`). The checklist
  "Before switching G3-Deploy on" lists the variables (incl. `stagingUrl`) and the three job switches.
- **Several images, one G3-Deploy stage:** list the other images in `g3AdditionalImages`; each is
  built, scanned, pushed and health-checked; E2E and ZAP run once. E2E now runs in
  `nodeWorkingDirectory`. Don't edit `framework/pipelines/*` — preflight now warns when one differs
  from what setup shipped (list it in `.framework-customized` if it must stay).
- **Security baseline location:** `docs/ops/security-baseline.json`, never under `framework/`.
- **Infrastructure code (optional):** `enableIacScan: true` scans Terraform, Bicep, ARM, Kubernetes,
  Helm and Dockerfiles with Trivy in G3-Static on every PR. Advisory for now: it lists
  misconfigurations and never blocks the pipeline.
- **A red preflight stops every gate;** onboarding still lets G2 and G3-Static run with G1 red.
- **Officialization:** Lex fills the plan's one "Open at officialization" table, partly-met items included.
- **Smaller:** the .NET password rule stops flagging correct Python; the PR summary counts only what
  blocks and fits in one comment; G2 runs both linters and takes a `nodeVersion`; `containerScanMode` is
  reachable from root; E2E says clearly when there's no Playwright setup; gitleaks ships digest-pinned;
  FP-09's "reason" rule is reported (advisory).

### How to verify

- `python -m pytest tests -q` is green.
- On a brownfield repo with a seeded baseline, G3-Static's remaining reds are genuinely new findings.

### Rollback

Pin the previous `framework/VERSION` (`1.39.2`) and re-run setup. If you seeded a baseline with v1.39.3,
re-seed it after rolling back: v1.39.2's `--verify` compares bare ids, so it would count `id:path` entries
as new.

---

## v1.39.2 — loose ends, a lighter setup, and deploy readiness

**Released:** 2026-10-02

**In one line:** closes what v1.39.1 left open from the adoption report, makes the ADO MCP server
loadable under managed policy, asks fewer setup questions, and stops setup and Rex doing cloud work for
projects that are not deploying.

### What changes for you

- **Everyone using Claude Code with ADO:** re-run setup (update) once. It renames the MCP server
  `ado` → `azure-devops` — the only name the managed policy allows — then approve `azure-devops` when
  Claude Code prompts (or via `/mcp`). Until then the ADO tools do not load.
- **Team members:** re-run setup to pick up the Tess / Rex changes (local config a pull cannot reach).
  Setup no longer asks you for the project name, and keeps (and refreshes) the AI tools you already
  have — it only asks whether to add another.
- **Dev Leads on a new setup:** no ADO PAT question (Rex sets up `adoPat` when you wire the CI). Brownfield
  answers one deployment question; greenfield none. Platform (cloud) questions appear only if the
  solution is already deployed or its resources are provided — and then G3-Deploy is switched on.
- **Python repos linting reasoned `# noqa`s:** G2 no longer reports them (`RUF100` dropped), and the
  pack's own `framework/` files are no longer linted.
- **UI in a subfolder (e.g. `frontend/`):** set `nodeWorkingDirectory: frontend` in your root pipeline.
  Default `.` keeps today's behaviour.
- **Brownfield G3 traceability:** checks only work done after the assessment was made official — not
  old history, the framework's own commits or the assessment itself, even if the repo has old release
  tags. Rex sets the baseline in your root pipeline (existing projects: ask Rex once).
- **Brownfield lite specs:** during the assessment Ada writes lite specs only for the current sprint's
  ready stories; next sprint's are written at sprint planning, and weak stories after they're fixed.
- **Brownfield assessment checklist:** before you review, Lex shows what's complete and what's missing
  (ADO inventory, every buddy's audit including Sam's baseline, `§12.10`, …) and closes the gaps. If you
  mark it official with items still open, he warns you and records them in the migration plan. ADO must
  be connected — Lex stops and asks if it isn't. The platform pre-flight now happens in Rex's first
  session, not during the assessment.
- **Brownfield assessment:** the buddies now fill `agent.md §12` and `product-context.md` during the
  draft phase. You review the filled sections with the team before approving — no "fill §12" to-dos.
- **Gate settings:** you no longer copy anything from `docs/ops/gate-config.md` into the pipeline. Rex
  applies it when he sets up the CI; to change a setting later, edit the file and tell Rex to apply it.
- **The ADO token (`adoPat`):** Rex sets it up — the variable group, the secret entry and the pipeline
  permissions. You only create the PAT and paste its value. Nobody edits YAML.
- **Release pipeline users:** `azure-pipelines-release.yml` now links the `sdlc-pipeline-secrets` group,
  like the CI pipeline. If your project doesn't have that group yet, ask Rex to create it before the next
  release run — ADO rejects a run that names a missing group.
- **G3-Deploy users:** E2E / perf / ZAP no longer run after a failed build. The three switches that turn
  them on (`HasUI`, `HasPerfSLO`, `HasRunningApp`) are now documented; preflight requires each to be set.
- **Python projects with `@pytest.mark.contract` tests:** G1 now runs them (they were silently skipped
  and counted as CI-deferred). If one fails, G1 goes red — fix it, or mark it CI-deferred with an owner +
  expiry in the `§12.10` registry. Projects that set `pytestMarkers` themselves are unaffected.

### What's new

- **`agent.md §12.14 deploy_readiness`** — `ready` (cloud + CI pre-flight, G3-Deploy on), `not_ready`
  (CI checks only; Rex asks the platform questions when you're ready), `not_applicable` (CI checks only,
  never re-raised). Existing projects without the field are inferred from their current cloud config.
- **Test relocation plan** (`docs/test-relocation-plan.md`) — brownfield inherited tests are checked
  for the right pyramid layer before CI-readiness triage.

### How to verify

- `python -m pytest tests -q` is green.
- After the update run, `.mcp.json` lists `azure-devops` (not `ado`), and `python setup-project.py --doctor <project>`
  reports the ADO server as configured.

### Rollback

Pin the previous `framework/VERSION` (`1.39.1`) and re-run setup. The MCP rename is the only config
change; a v1.39.1 setup run writes `ado` again (which the policy blocks).

---

## v1.39.1 — execution-defect fixes from the first two adoptions

**Released:** 2026-10-01

**In one line:** two teams ran v1.39.0 end-to-end on Azure DevOps; this patch fixes the defects that
only a real run surfaces (a 404'd scanner, a deploy tier that could not compile, config read by
nothing, gates that no-op'd on non-PR builds) and adds pack-CI smoke tests so the class cannot recur.

### What changes for you

- **If you do NOT use the G3-Deploy tier:** nothing to do. The lint/SCA/SAST/secret gates behave as
  before; the only new default is a gitleaks config that adds Azure/.NET key shapes (additive — it
  extends, never replaces, the built-in rules).
- **If you DO use the G3-Deploy tier:** move `containerRegistry`, `imageName` and
  `dockerRegistryServiceConnection` from pipeline *parameters* to **variables** in the environment's
  variable group (the same place `stagingUrl` lives). `preflight.py` checks for them there. The build
  inputs `dockerfilePath` / `buildContext` / `containerPort` are now settable from your root pipeline.
- **If you onboard with `secretScanMode: warn`:** gitleaks now honours it — secrets are reported but
  do not block during onboarding (previously the free scanner always blocked).

### Fixes (keyed to the tester report)

- **Deploy tier** compiles and pulls its image (F16/F14/F17); versioned push no longer always tags
  `:latest` (F14).
- **Scanners run as shipped:** opengrep asset name (F11), osv-scanner v1 flags (F12/F21), ZAP
  tab-separated config (F19), ZAP refuses a false green when the target was unreachable (F28), JS
  coverage on Vitest and Jest (F25).
- **Spec-traceability baseline** reachable from root for brownfield (F13).
- **Non-PR builds** gate the last commit (`HEAD~1`) instead of an unset `origin/HEAD` (F24).
- **Docs:** new **§12.15 Monorepo / multi-component** section; the dangling G1 pointer now resolves.
- **Continuous improvement, safely:** every buddy now runs a **proactive improvement loop** — when it
  spots something worth changing (a rule, guideline, lesson, or its own behaviour) it proposes the exact
  file and edit and asks you first, then routes it: a **project-owned** file it can tailor now, or a
  **framework-owned** file that goes to Sam's report for a new version. **Sam** reads retrospectives into
  a classified action list (People · Process · Framework · Guideline · Buddy), each naming the `.md`
  file(s) and tagged **[project-tailorable]** or **[core-team / new version]**. The rule behind it all is
  new **agent.md §2.1 — who owns which file** — so tailoring never gets overwritten on an update and
  framework changes don't cause release conflicts.
- **Lighter setup:** the G3 gate questions are replaced by one skippable "review options now?" door —
  setup applies the minimal working profile and writes `docs/ops/gate-config.md`, which now lists
  every knob (with defaults and where to set it) as the place to change gates later. The closing recap
  names the files to review/tune. Nothing about gates is required to start.

### How to verify

- `python -m pytest tests -q` is green, including the new `tests/test_pack_ci_smoke.py`.
- On your pipeline: a PR build runs every gate; a push/merge build still gates its own commit; the
  G3-Deploy tier compiles with the registry/image set as **variables**.

### Rollback

Pin the previous `framework/VERSION` (`1.39.0`) and re-run setup. No data migration is involved.

---

## v1.39.0 — new tool set, no AI in CI, security gate shifts left

**Released:** 2026-09-29

**In one line:** the pack now *performs* the enforcement it *declares* — a real lint/type layer, a
lockfile-native SCA with a proper four-class licence policy, an LGPL SAST engine, secret scanning on
every PR, and no LLM call in CI — all built inside the v1.38.0 G3 tier split, which is unchanged.

### What changes for you (read before upgrading)

- **Re-run setup** (every team member). The scanner set and gate wiring changed; git-ignored per-role
  config is regenerated by setup, not by `git pull`.
- **Your SAST/SCA baseline is re-seeded.** Swapping Semgrep→Opengrep and Dependency-Check→osv-scanner
  changes every finding's id, so old baseline rows and §12.11 waivers stop matching. Setup detects a
  baseline and prints the `seed-baseline.py --adopt-gate sast|osv` commands to run in your next CI run;
  then `waiver-check.py --report-unused` flags waivers that no longer match.
- **These §12.11 waiver rows may need re-scoping** — any that referenced Semgrep/Dependency-Check rule
  ids. The unused-waiver report names them.
- **G2 no longer calls an LLM.** The semantic review moves to the buddy (Cody/Rex); CI is deterministic.
  Retired files (`g2-review.py`, `g2-post-comments.py`, `requirements-g2.txt`, `license-gate.py`) are
  removed from your project on update **only if unmodified** — a customised copy is kept and named.
- **The G3-static security tier now runs on every PR and can block a merge** (`runG3: true`,
  `g3StageCondition: succeeded()`). It is checkout-only, so the cost is minutes. The deploy tier stays
  off until your platform-prerequisites gate is `go`.
- **These six tools now run by default:** gitleaks (G1), Ruff/ESLint/mypy/tsc (G2), Opengrep +
  osv-scanner (G3-static). Optional tools (Bandit, Trivy, Dependency-Check, Spectral, Schemathesis,
  SonarQube, ADS) are prompted at setup and recorded in `agent.md §12.5`.

### Licensing & IP (new)

The Framework is Accenture Background IP. **Internal use** is governed by `LICENSE.md` (pack root);
**client delivery** is governed by the **SOW** — a separate licence is not needed, and the internal
`LICENSE.md` is **not** placed in a client repo. The adopting repo carries `framework/NOTICE.md`
(Background-IP + AI-assisted-development notice). Per-tool licence impact for internal use vs a client
deliverable is in `framework/TOOLING-BOM.md §9`; SOW model wording is in the repository `README.md`.

### Verify

- G1 runs your tests (it detects the stack) and **fails** if no test suite ran.
- A committed test credential now fails **on the PR** (G1 gitleaks), not post-merge.
- `certifi` (MPL-2.0) passes the licence gate; a GPL dependency blocks.
- With no `aiApiKey` set anywhere, G2 still passes — nothing calls an LLM.

### Roll back

Pin the previous `framework/VERSION` (1.38.0) and re-run setup. Retired-file removals show in
`git status` for review before you commit them; `--no-cleanup` skips that pass.

> **Note.** The context-architecture work renumbers to **v1.40.0** (it previously carried v1.39.0),
> since this release takes v1.39.0.

---

## v1.38.0 — the G3 pack, fixed end to end

**Released:** 2026-09-22

**In one line:** a pilot team wired G3 end to end against a real repository, twice. The first pass
found it could not compile because the installer never copied the files it references; the second,
run after those fixes, confirmed 20 findings fixed **by execution** and surfaced ten more. Thirty-one
findings in total, every one verified against the code before being fixed.

**Why one minor release rather than three patches.** Two reasons. The waiver plumbing fixed early in
this work is *dangerous* without the scoping fix that came later — used exactly as its own notes
instruct, it would trade a false block for a silent miss on a live credential. Shipping those a
release apart would have opened a window where the documentation actively led adopters into it. And
this release contains three deliberate behaviour changes; a minor version can carry those, a patch
should not.

**Four of the thirty-one are ours, introduced while fixing the others.** They are marked below.

### Fixed — blocking

| # | What | Impact |
|---|---|---|
| **1** | **14 files shipped in the pack and were in no copy manifest**, so they never reached any project — on a fresh install as well as an update. Two of them are the G3 tier templates `azure-pipelines.g3.yml` references, so **G3 could not compile anywhere**. | The review reported 8. The completeness check added below found **6 more**: `security-review.md` (shipped v1.35.0, never delivered) and the **four starter lessons + `ci-gates.md`** authored in v1.36.0 to seed the memory layer — so that feature silently never shipped either. |

### Fixed — a gate that passed with nothing behind it

| # | What | Impact |
|---|---|---|
| **2** | E2E, load/perf and DAST are gated on `HasUI` / `HasPerfSLO` / `HasRunningApp`. Unset resolved to `''`, the job **skipped**, and the stage still reported **green** — so a team could believe ZAP had run when it never executed. `preflight.py` already listed all three as *advisory*, which was the gap, not an oversight. | **Preflight now fails** when the deploy tier is in play and any of the three is unset. Setting it to `false` is fine; leaving it unset is not. ⚠️ **Behaviour change:** builds that passed by skipping will now fail preflight until the variables are set explicitly. |
| **8** | `seed-baseline.py --verify` never checked it had **read** anything. With no findings file it reported *"baseline verified — no new finding has been smuggled into it"*, exited 0, and advised trimming every baselined id as resolved — i.e. advised deleting real unresolved debt. It compounded with #10, which produced exactly that no-input state. | No input, or an unparseable report, is now **exit 2**. Same fix applied to `flake-check.py`, which silently skipped unparseable JUnit reports. |
| **13** | `gitleaks-gate.py` was the only adapter invoked without `--baseline`/`--waivers`, so the §12.11 escape hatch was designed, implemented and **not connected**. A false positive blocked forever — a committed `.env.example` with placeholder keys was unfixable. | Now passed `--baseline`, `--waivers` and `--changed-files` like every other gate. Secrets still always-block at critical. |

### Fixed — gates that could never run

| # | What |
|---|---|
| **10** | The Dependency-Check zip already contains a top-level `dependency-check/` directory and the YAML unzipped with `-d dependency-check`, so the binary landed one level below the invocation → **exit 127, every run**. Two advertised outputs were unreachable as a result: `license-gate.py` had never executed anywhere, and `release_note` (`condition: succeeded()` on `oss_deps`) could never run. Now resolves the path and **exits 2 if it cannot find the binary** rather than failing obscurely. |
| **7** | `g3_post_comments` read the PR id from `SYSTEM_PULLREQUEST_PULLREQUESTID`, which exists only on a PR build — but the stage runs only when `Build.Reason != 'PullRequest'`. The stage condition **guaranteed** the variable it needed was absent, so it exited 2 every time in every project. "No PR to comment on" is now a clean skip; "a PR exists and posting failed" is still an error. |
| **6** | `preflight.py` required `stagingUrl`, `containerRegistry` and `imageName` **unconditionally** — the exact three things the static tier's own header says it does not need. The documented day-one entry point (`release.yml` with `runDeployTier: false`) therefore failed preflight and `G3_Static` was skipped without executing. Now required only when the **deploy tier** is in play. |
| **11** | With no release tag, `--commits-since-last-release` resolved to bare `HEAD` and demanded a spec id on **every commit in history**, including commits from before the framework existed — permanently red for any brownfield adopter without tags. Traceability now has a lower bound, as findings do: `--baseline-commit`, or a bounded window with a loud warning. |

### Fixed — security

| # | What |
|---|---|
| **15** | **`publish: '.'` — the entire checkout as a build artifact. The review found one job; there were seven.** The secret-scan one also published an unredacted `gitleaks.json`, which holds the **matched secret values** — so a repo that tripped the secret gate had its secrets copied into artifact storage, retained per the pipeline's policy and readable by anyone with build-read access. Every job now stages only its own named reports; `gitleaks.json` is never published (the gate findings carry rule id, file and severity, never the secret). |
| **12** | **The pack's own code failed the pack's own SAST gate**, which scans `-r .`: `shell=True` in `adoption-report.py` and `baseline-metrics.py` (B602 — and unnecessary, the arguments are all known), and an `xml.etree` parse in `flake-check.py` (B314 / XXE). Two of those three files were among the ones the installer omitted, so **the two bugs masked each other** — fixing #1 would have surfaced these in every project. |
| **5** | `gitleaks` and ZAP ran from **floating tags** while Bandit, Semgrep, Syft and Dependency-Check were pinned — and both unpinned ones have a gate script parsing their JSON, exactly the risk the pack's own pinning comment describes. Now `gitleaksVersion` / `zapVersion` parameters, pinned. The dead `pip install gitleaks || true` (the Docker image does the work) is gone. |

### Fixed — the G3-per-environment model could not be used as documented

A second review assessed the environment model itself and confirmed the tier split is right
("all seven jobs in the static tier need only a checkout"). Three things stopped the idea working.

| # | What | Fix |
|---|---|---|
| **19** | **Of the two documented ways to configure G3, only one could be used.** Option 1 (`release.yml`, `trigger: none`) worked. Option 2 required scoping the stage with a `condition:` — but it was hardcoded in `g3-static.yml`, **none of its 13 parameters exposed it**, the template said *"extend the runtime condition below"*, and `pipelines/README.md` lists that same file under **"Shared (don't edit in projects)"**. Three documented statements that could not all hold. | **`stageCondition` / `g3StageCondition`** parameter, threaded root → composer → both tiers, defaulting to today's exact string. |
| **20** | **The deploy tier could not work in any configuration.** `containerRegistry` empty (the default) → `docker build -t "/imageName:tag"` → Docker rejects a name starting with `/`. Set it → the build works and `docker push` fails **`unauthorized`**: the pipelines tree contained **zero** occurrences of `docker login`, `Docker@2` or any service connection, and a hosted agent has no registry credential of its own. The pack treated the registry as a hostname when what is needed is a credential. | **`Docker@2` + `dockerRegistryServiceConnection`**, with **build → scan → push** ordering preserved and asserted. |
| **21** | **The adoption report scored G3 by presence — in the file whose header forbids exactly that.** It reads branch-policy `isBlocking` for G1/G2 (real enforcement) but scored G3 by counting filename mentions, green at one. It checked nothing about whether the tier could block, whether jobs carried `continueOnError`, or whether any of it matched `§12.9`. | **`score_g3_enforcement`**, asking the same question it asks of G1/G2. |

> **⚠️ A regression introduced earlier in this same release, now fixed.** The `adoption-report.py`
> glob fix (finding 18) added `framework/pipelines/` to the scan, so the **shipped templates**
> supplied the `g3-static` / `g3-deploy` mentions. Measured: a project with the framework installed
> and **G3 not wired at all** scored `g3_tiers = 2` → **green**. Every project passed that area for
> free. Project pipelines and framework templates are now read separately — template text resolves
> parameter *defaults*, project text is the only evidence of *wiring*.
>
> Relatedly, the container gate added in this release **could never execute**: it sits between
> build and push, and finding 20 meant the build failed first in every configuration. Fixing the
> registry credential is what makes it reachable.

**How G3 is scored now** — the same ladder as G1/G2. Some projects will move from green to amber
or red; that is the fix, not a regression:

| State | Score |
|---|---|
| No project pipeline references G3 | **red** — the tier ships with the framework but is not wired here |
| Wired, but a job carries `continueOnError: true` | **amber**, naming the job — it reports rather than gates |
| Wired, but excludes PR builds | **amber** — it runs after the merge, where blocking is no longer possible |
| Wired, runs on PRs, **required** in branch policy | **green** — it can block a merge |

**Making G3 able to block.** The static tier is checkout-only, so it can run as PR validation: set
`g3StageCondition: "succeeded()"` and make the pipeline required in branch policy. That is the only
configuration in which G3 genuinely gates — and, as the review argued, the previously fixed
condition *prevented* the very pattern the report rewards. Seven jobs per PR, so it is opt-in.

### Added

| What | Why |
|---|---|
| **`container-gate.py` + a Grype scan between build and push** | `guidelines/devops.md §5.2` required image scanning and **nothing implemented it**, so the OS-package layer inside the image — openssl, glibc, curl, zlib — was covered by no gate. SAST covers first-party code, Dependency-Check covers app libraries, ZAP covers the running app; the container filesystem was uncovered. **Ships `not-applicable` (off) by default** — see *Adopting the container gate* below. Nothing breaks on upgrade. |
| **`seed-baseline.py --adopt-gate <gate>`** | The gap the container gate exposed. The baseline is one shared file and `--seed` refuses to reseed, so a project that had already baselined SAST/deps had **no sanctioned way** to take a new gate's pre-existing findings on as debt — its options were hand-editing the baseline (breaking the shrink-only invariant), waiving each finding, or disabling the gate. Every future gate would have hit the same dead end. `--adopt-gate` adds one named gate's ids and touches no other gate's. |
| **Image scanning is scored in the adoption report** | A gate that ships off by default is the exact failure mode this report exists to catch: a control not running while everyone assumes it is. `enforce` → green, `warn` → amber, `not-applicable` → amber *(confirm a platform control covers it)*, unset → **red**. Nothing is green by omission. |
| **`tests/test_manifest_completeness.py`** | The reusable half of #1. The installer already warned when the manifest named a file the pack lacked; **the mirror of that check was missing**, so a file present in the pack but absent from the manifest produced no warning at all. Two tests: nothing ships unlisted, and every copied template's `- template:` target is also copied. An exclusion is now an explicit, commented decision. |

### Also fixed

| # | What |
|---|---|
| **9a** | §12.11 was repurposed to a 9-column **enforced** table, but the migration reporter only matched bulleted `` `key`: `` config — so a change expressed as **table columns** was invisible and an upgrading project got no warning, then failed the enforced check with no explanation. It now diffs table columns too (verified: an old §12.11 now reports all 8 new columns). |
| **18** | `adoption-report.py` globbed the project **root** only, so it never read the pipeline templates the framework ships into `framework/pipelines/` — where the G3 tier files and their parameters actually live. `g3_tiers` under-reported as a result. Found while wiring the image-scanning score. |
| **9b** | `_table_rows()` guarded its section break with `and rows`, so a section with **no** table did not stop at the next heading — the scan spilled into §12.12 and reported the model-override table's columns as malformed waiver columns. |
| **14** | `TB="$(System.PullRequest.TargetBranch)"` is an ADO macro **and** a bash command substitution; on a build where the macro is undefined, bash tried to run it → `command not found` in a security log. Three occurrences, not one. Now reads ADO's env var. |
| **16** | `dependencyCheckVersion` was a **required pipeline variable** while the other three scanner versions were parameters with defaults — one of four day-one blockers for a static-tier-only project. Now a parameter. |
| **17** | `secretScanner` defaults to the licensed product, so an unlicensed adopter hit a bare HTTP 403 and went looking for a permissions problem that did not exist. The failure now names the actual choice: set `secretScanner: gitleaks` and record it in §12. The default is unchanged. |

---

### Upgrade impact

**Who is affected:** every project on v1.37.0. Finding 1 alone means G3 has never worked.

**Action required:** `git pull`, then **re-run setup** so the 14 previously-missing files are
copied in. No per-person config changes, so a re-run is quick.

**Report scores will move.** G3 is now scored by enforcement, so a project whose G3 runs
post-merge, carries `continueOnError`, or was never wired drops from green to amber or red.
Nothing about the gates themselves changed — the report stopped overstating them.

**One deliberate behaviour change**, turning a false green into a loud failure:

- **Preflight now fails** when the deploy tier is in play and `HasUI` / `HasPerfSLO` /
  `HasRunningApp` are unset. Set each to `true` or `false` — both are fine, unset is not.
  This cannot affect a project that has not opted into the deploy tier: G3 is off by default
  (`runG3: false`), the deploy tier is a second opt-in (`runG3Deploy: false`), and the check is
  tier-conditional. It is felt only by teams actively wiring the deploy tier — who are exactly
  the people who need to know a DAST scan was being skipped.

### Adopting the container gate

It ships **off** (`containerScanMode: not-applicable`) so that nothing breaks on upgrade. Turning
it on is three steps, because an existing project cannot absorb a new gate's findings into an
already-seeded baseline:

```bash
# 1. set containerScanMode: warn, run the deploy tier once
# 2. take the existing OS CVEs on as recorded debt
python framework/pipelines/scripts/seed-baseline.py --adopt-gate container     --findings-dir . --baseline security-baseline.json
# 3. set containerScanMode: enforce — from now on only NEW CVEs block
```

Leaving it `not-applicable` is a legitimate choice **if** a platform control does this — record
which one in `agent.md §12`. The adoption report scores this area either way, so the decision is
visible rather than an unexamined default.

**All content is generic.** Verified with a diff-wide grep: no team, org, project, registry,
image, tenant or URL from any project appears in the fixes. The only external URLs added are
scanner download sources.

**How to verify:**

```bash
python -m pytest tests -q
python framework/pipelines/scripts/preflight.py   # with and without runDeployTier
```

**How to roll back:** pin the previous `VERSION` and re-run setup.

---

## v1.37.0 — Adoption reporting you can run, and G3 you choose when to run

**Released:** 2026-09-10

**In one line:** two commands now answer "how is adoption going and are we actually faster?", and G3 no
longer runs on every merge — it is off by default and scoped per environment.

**Why:** two pilot teams reported their adoption results. One reached ~75% adoption with cycle time down
62%; the other ~35% with throughput flat. The decisive difference was that the first made its gates
**required in branch policy** and the second left them advisory. Alongside that, both teams said the same
two things: *there is no default report to run to see adoption and productivity against a baseline*, and
*G3 is too heavy for a dev pipeline*. This release answers both.

### Fixed — the second review, run against a real installation

Twenty findings were confirmed fixed **by execution**. These are what the same runs surfaced.

| # | What | Fix |
|---|---|---|
| **26** | **Accepting a false alarm also accepted the real ones.** Waivers and baselines matched the scanner's *rule* id and nothing else, and the waiver branch is tested **before** the always-block branch — so `is_secret` could not protect anything. In the reviewing team's repo a single `generic-api-key` row covered **31 findings: 28 harmless placeholders and 3 live credentials**, silenced together. The documented, safe-looking action hid the risk. | Composite matching (`rule:path[:line]`), with a bare rule id kept as a **deliberate** repo-wide wildcard so no existing row changes meaning. `§12.11` gains a **`Scope`** column and `waiver-check.py` exports the composite — without both, the precise waiver could not be written down anywhere. |
| **27 + 30** | **The scanner pin was right; letting it age was not.** One pinned version predated a rule that had been catching a plaintext credential, so the gate silently stopped seeing it — same bytes, same command, only the tag changed. Separately, pinning the **engine** never pinned the **ruleset**: `--config=auto` re-fetches rules every run, three lines below the comment forbidding exactly that. | `scanner-pins.json` records every pin and when it was last reviewed; preflight warns past the window and fails past the grace period, reusing the `§12.11` expiry pattern. The gitleaks pin moved off the version that lost the rule. |
| **10-fu** | **The library scanner ran and could not finish.** Dependency-Check downloads the NVD database first, NVD refuses unauthenticated clients, and a hosted agent starts every run with an empty cache — 403, exit 13, no report. That also skipped `license-gate.py` and made the release note unreachable. The pack mentioned no key anywhere. | An `nvdApiKey` secret variable, a `--data` cache, and a failure that **names the cause** and links the free signup instead of an unexplained exit 13. |
| **29** | **An AI key was required to run checks that use no AI.** `aiApiKey` was demanded unconditionally, though it appears **zero times** in the static tier and `AI_API_KEY` is read only by `g2-review.py`. A team waiting on AI budget could not run SAST, dependencies, licences, secrets or SBOM — while the tier's own header promises it needs nothing beyond a checkout. **The fourth day-one blocker of the class the previous pass fixed three of.** | Secrets scoped to the stages a pipeline declares it composes, the same way the variables were. Declaring nothing still requires everything, so no existing project loses a check. |
| **24** | **The installer said work was saved when it was not.** Any git failure — including `git init`, which runs before anything is committed — printed "your changes are committed locally". A reader who believed it and ran `checkout`/`reset`/`clean` lost the whole update. | The two states now have separate messages. The failure one says plainly that nothing was committed, names the three destructive commands to avoid, and does not suggest `git pull --rebase` on a dirty tree. |
| **8-r** | **A safety check could tell you to delete real risks.** The zero-input case was fixed; *partial* input was not. A gate that failed before writing its report contributes no ids, so everything it would have found looked *resolved* — and the verifier advised trimming it from the accepted-debt record. With 10-fu, this fired on every run. | `--expect` names the gates the tier ran and fails on a missing one; without it, the trim advice is withheld entirely rather than guessed at. |
| **23** | **A git worktree was not recognised as a repository.** `.git` is a *file* there, so the installer concluded there was no repo and tried to create one. Worktrees are becoming common precisely to isolate concurrent AI agents. | Ask git, rather than testing for a directory. |
| **28** | **One tool reported file locations in a different format.** gitleaks runs in Docker with the repo at `/repo`, so the same file had two names depending on which gate found it, and the changed-file always-block rule could never fire for the secret gate. `_norm` also ended `.lstrip("./")`, which strips a *character set* — every dotfile lost its leading dot. | Mount prefixes stripped; `.env` stays `.env`. |
| **31** | **The doctrine told adopters to do something the template forbade.** `G-9` instructs deny-by-default tenants to point `semgrep --config` at a local mirror. It was hardcoded. | A `semgrepConfig` parameter — the same contradiction shape as finding 19, in a different file. |
| **25** ᴼ | **A new report was unreadable.** It printed the same line three times and never named the missing field: the section was formatted two different ways at the two append sites, the printer rendered the raw source line instead of the computed name, and the scan stopped after the first table — staying silent about the environment-to-gate map the release notes tell adopters to fill in. | All three, plus table body cells no longer reported as columns. |
| **17-r** ᴼ | **One error message could not fire on a cause it named.** ADO answers an unauthenticated call with **203 and an HTML sign-in page**, not 401, so the `>= 300` guard missed it and the real error was swallowed. The gate stayed safe; only the diagnosis degraded. | The guard also rejects a non-JSON content type. |

ᴼ *introduced by this release's own earlier work.*

**On Semgrep, since it came up:** the pack installs the **OSS CLI** from PyPI and runs it with no
token and no login — zero occurrences of `SEMGREP_APP_TOKEN`, `semgrep login` or `semgrep ci`.
There is no licence to procure and nothing to replace. Also, there is no python-only vs
multi-language selection anywhere: **bandit and semgrep both run, unconditionally, every time.**

### Added

| What | Why it matters |
|---|---|
| **`adoption-report.py`** — the adoption scorecard, computed | Adoption health was a narrative someone wrote, so two teams could not be compared and nobody could see movement between sprints. Now: spec coverage & graduation, **gate enforcement**, platform-gate status *and age*, waiver health, ADRs, lessons, metrics cadence → RAG per area + an overall %. |
| **`--compare` on `baseline-metrics.py`** — the measured productivity gain | The "gain" now comes from diffing two pinned measurements rather than from a narrative. |
| **A1 · Adoption & Productivity** — the default report | The answer to "what do I run?". Part A productivity vs baseline · Part B adoption scorecard · Part C prioritised actions. Scripts produce the numbers; the buddy interprets. |
| **`azure-pipelines.metrics.yml`** — scheduled reporting | A cadence that depends on someone remembering dies; one pilot's KPI reporting stopped after a single sprint. Runs both scripts on a cron, publishes an artifact, optionally commits the markdown. |
| **`azure-pipelines.g3-static.yml` / `g3-deploy.yml`** — G3 split by what each job needs | The static tier (SAST, deps+licence, secrets, spec traceability, SBOM) needs **no registry, no staging, no platform gate**. Previously a blocked registry connection also blocked your security scanning. |
| **`azure-pipelines.release.yml`** — standalone release pipeline | `trigger: none` + `pr: none`: no push and no PR can start it. The recommended way to run G3. |
| **`§12.9` environment → gate map** | One short table answers "when does G3 run?", keyed by environment. |
| **`§12.10 advisory_until`** | A date by which advisory gates get promoted to required. Without a deadline, nothing ever promotes them. |
| **`blocked_owner` + `blocked_target_date`** on the platform-prerequisites doc | A blocked gate becomes a task with a name and a date. |
| **`rule-parity.py`** | Proves a context-size reduction removed **no rule** — the gate on any future slimming work. |

### Changed

| What | Before → After |
|---|---|
| **G3 trigger** | Ran on every non-PR build → **off by default** (`runG3: false`). You choose when, per environment. |
| **Baseline portability** | Analytics OData + mandatory PAT + iteration paths → **WIQL** (works on any project), **`az` token** (no PAT needed), and **done-date bucketing** — because weak iteration tagging can understate throughput by ~44%. |
| **Done-date handling** | Assumed `ClosedDate` → falls back to `ChangedDate`, recording which was used. One pilot could not compute cycle time at all because their process template has no `ClosedDate`. |
| **Comparing two windows** | Silently compared anything → **refuses** when filter or method differ. A hand-written baseline once reported ~60 SP/sprint and 14.4 d cycle; recomputed on a pinned filter it was 81 SP and 21.0 d, and *the conclusion changed with it*. |
| **S5 headline KPI** | SP/FTE → **cycle/lead time**, with SP/FTE secondary and an explicit "throughput is not expected to rise". Both pilots show flow improving while throughput stays flat. |
| **Adoption scoring** | "Pipeline exists" counted → **enforcement is scored, not presence**: a gate that cannot block a merge is amber, never green. |
| **Generated `.claude/agents/*.md`** | No front-matter → proper YAML `name`/`description`. They were never valid sub-agents, so `@name` delegation never worked. |
| **Missing metrics** | Emitted silently as blanks → a **computability probe** says up front which metrics this project cannot produce, and why. |

### Deprecated / removed

Nothing removed. One behaviour narrowed: **the stage id `G3` no longer exists** — it is now `G3_Static`
and `G3_Deploy`. `azure-pipelines.g3.yml` remains as a composer with the same parameter names, so
existing imports keep working.

### ⚠ Known limitation — the generated `CLAUDE.md` is still large

**Not fixed in this release.** Teams have reported that not all of the generated `CLAUDE.md` reliably
loads in Claude Code. It is **~173 KB (~43K tokens)**, made up of:

| Component | Size | Share |
|---|---|---|
| `_BUDDY_BASE.md` (shared buddy doctrine) | 91 KB | 53% |
| The primary buddy's skill files | 49 KB | 29% |
| The buddy's system prompt | 24 KB | 14% |
| Base org rules | 9 KB | 5% |

We investigated shrinking it **without any behavioural risk** — removing duplication, extracting worked
examples, compressing prose. Measured, that fat is not there: cross-file duplication is **0.1%**,
`_BUDDY_BASE` has **no repeated headings or lines at all**, and the one large illustrative section isn't
even part of the generated file. The file is large because it contains a lot of genuine, non-repeating
rules. The realistic zero-risk saving is **5–10%**, which would not change the symptom.

Actually fixing it therefore requires one of two deliberate decisions, both of which change behaviour and
so belong to the framework owner rather than to a cleanup pass:
- **trim the doctrine** — decide some rules aren't worth their context cost (e.g. the 32 KB onboarding
  section governs a procedure that runs once per session); or
- **load phase-specific material on demand**, keeping every non-negotiable permanently always-on.

**What ships now to make either safe:** `framework/pipelines/scripts/rule-parity.py`. It snapshots the
normative surface of the always-on context (currently **38 rule ids + 223 obligations**) and fails if any
rule is missing after an edit, while allowing examples, duplication and rewording to change freely. Any
future size work is gated on it rather than on a byte count.

**In the meantime:** `.claude/agents/*.md` now carry proper YAML front-matter, so `@name` delegation to a
non-primary buddy works for the first time — which was separately broken.

---

## Upgrade impact — v1.37.0

**Who is affected**

| You are affected if… | Impact |
|---|---|
| Something in your pipeline says `dependsOn: G3` | Rename to `dependsOn: G3_Deploy` (or `G3_Static`) |
| You relied on G3 running automatically on merge | It no longer does — see item 2 |
| You set `gate_onboarding_mode: true` | Add `advisory_until:` or preflight will warn, then fail |
| Your platform gate is `blocked` | Add `blocked_owner` + `blocked_target_date` or preflight fails |
| None of the above | Pull and carry on — the new reports are additive |

#### 1 · `dependsOn: G3` no longer resolves

**Fix:** rename to `G3_Deploy` (or `G3_Static` if you only need the static tier). The composer
`azure-pipelines.g3.yml` keeps every original parameter name, so imports themselves are unchanged.

#### 2 · G3 is off by default

**Why:** running G3's deploy tier on every merge before the infrastructure exists produces long red runs,
and teams respond by disabling the gates entirely.

**Fix:** either create a second pipeline object from `azure-pipelines.release.yml` (recommended — it
cannot be triggered by a branch push), or set `runG3: true` in your root pipeline and scope it with a
**runtime** `condition:`. Fill in the environment table in `agent.md §12.9`. Start with the static tier —
it needs no platform at all.

> ⚠ Branch matching must use a **runtime** `condition:`. `Build.SourceBranch` is empty at template-expansion
> time, so a compile-time `${{ if }}` silently no-ops while still looking correct.

#### 3 · Advisory gates and blocked platform gates now need a date

**Symptom:** preflight warns, then fails once more than 14 days overdue.

**Fix:** add `advisory_until: <YYYY-MM-DD>` to `§12.10` while `gate_onboarding_mode: true`, and
`blocked_owner` + `blocked_target_date` to `docs/ops/platform-prerequisites-<env>.md` while the gate is
not `go`. Move the dates deliberately if you must — the point is that neither state persists unnoticed.

### Getting the new reports

```bash
# once, as early as possible — every sprint without a baseline is unrecoverable "before" data
python framework/pipelines/scripts/baseline-metrics.py --org <org> --project <proj> \
  --since <YYYY-MM-DD> --until <YYYY-MM-DD> --tags <team-tag> --fte <n> \
  --out docs/metrics/baseline.json --markdown docs/metrics/baseline.md

# every sprint end
python framework/pipelines/scripts/adoption-report.py --repo-root . --org <org> --project <proj> \
  --markdown docs/metrics/adoption-<date>.md
```

Auth is `az login` (no PAT needed) or `--pat`/`$ADO_PAT`; add `--tenant` if your ADO organisation sits in
a different Entra tenant than your default login. Then ask Sam to schedule it —
`azure-pipelines.metrics.yml`.

### Rollback

Project-owned content is untouched. To roll back, pin `framework/VERSION` to `1.36.0` and re-run setup.

---

## v1.36.0 — Gate-honesty hardening + adoption baseline

**Released:** 2026-09-07

**In one line:** three checks that used to pass silently now fail loudly — each was a case where a gate
reported success while checking almost nothing — plus the adoption baseline becomes runnable.

### Added

| What | Why it matters |
|---|---|
| **`framework/pipelines/scripts/baseline-metrics.py`** — a runnable adoption-baseline extractor | The framework already told teams to capture a "before" baseline and documented the exact ADO queries, but nothing ran them, so the ROI numbers stayed aspirational. This executes the `skills/scrum-metrics.md §1` queries against ADO Analytics and emits the baseline as **JSON + the markdown table** the assessment / S5 Productivity-Gain report expects — including the **SP/FTE** headline the gain Δ% is measured against. |
| **Structural validation of the markdown registries** — `validate_table()` in `waiver-check.py` and `deferred-tests-check.py`, plus an up-front check in `preflight.py` | The §12.11 waiver and §12.10 CI-deferred registries are parsed *by shape*. A renamed column or a short row silently shrank them. The shape is now checked before anything is enforced. |
| **Four starter lessons** in `framework/agents/memory/_lessons/` (coding-standards · code-review · ci-gates · specs-and-requirements) | The institutional-memory layer shipped effectively empty, so "buddies learn across sessions" had nothing to stand on at day one. These are generic, banner-marked examples that also make the file format obvious. |
| **Honest reading-time labels** on all eight role guides (9–20 min) | Readers had no way to judge a 250–430 line guide before starting it. |
| **This release-notes document**, and `framework/pipelines/scripts/README.md` added to the docs-site navigation | Five framework documents pointed readers at the gate-scripts reference, but it was never published to the site. |

### Changed

| What | Before → After |
|---|---|
| **G2 review of large diffs** | One call carrying the whole diff → **per-file batches** above a size threshold, so no part of a large PR goes unreviewed. Token budget raised 4096 → **8192**. Tunable via `G2_CHUNK_THRESHOLD`, `G2_CHUNK_MAX_CHARS`, `G2_MAX_TOKENS`. |
| **A truncated AI response** | Silently reported as a completed review (a partial pass) → **fails as "review incomplete"** (exit 2). |
| **`--ai-client mock` in CI** | Accepted — producing a permanently-green G2 that scanned a few regexes → **refused** (exit 2) unless `--allow-mock` is passed. |
| **A malformed waiver / deferred-tests table** | Parsed with fewer rows, silently → **fails the build** (exit 2) at the root Preflight stage. |
| **`preflight.py` scope** | Scripts + variables + platform gate → the same **plus registry shape**. |
| **Documentation** | `skills/code-review.md` (the G2 contract), `agent.md §12.11`, the `agent.md` / `agent.opt.md` preflight description, `pipelines/README.md`, `scripts/README.md`, `brownfield-discovery.md`, and the **Rex** and **Sam** buddy definitions now describe these behaviours. |

### Deprecated

| What | Status |
|---|---|
| **`--ai-client mock` as a CI option** | Not removed — still supported for **local** smoke tests, and via an explicit `--allow-mock` escape hatch. It is no longer a valid way to run a real gate. |

Nothing was removed in this release, and no project-owned content changed.

---

## Upgrade impact — v1.36.0

Three of the changes above turn a previously-silent problem into a hard failure. That is deliberate,
and it means a team that was *wrongly* green can go red on this update.

**Who is affected**

| You are affected if… | Impact |
|---|---|
| Your pipeline sets `aiClient: mock` | **G2 fails** until you switch to a real client |
| Your `§12.11` waiver or `§12.10` deferred-tests table has drifted | **Preflight fails** — blocks the whole pipeline |
| Your primary buddy is **Cody, Rex, Lex or Sam** | You should **re-run setup** to pick up updated buddy behaviour |
| None of the above | Nothing to do — pull and carry on |

### ⚠️ Action required

#### 1 · A pipeline wired to the mock reviewer now fails

**Symptom** — G2 stops with exit 2:

```
G2 REFUSED: --ai-client mock is not allowed in CI. The mock client only scans a handful of
regexes, so the gate would report success while reviewing almost nothing.
```

**Why** — `mock` is a local smoke-test client that matches a few regular expressions. Wired into CI it
produced a **permanently green** G2. It is now refused whenever CI is detected (`TF_BUILD` /
`BUILD_BUILDID` / `CI`).

**Fix (≈2 minutes)** — set the pipeline's `aiClient` parameter to `claude` (or `openai`) and make sure
the `aiApiKey` secret is mapped. Keep `--allow-mock` for deliberate **local** dry-runs only.

**Verify** — re-run the PR build; G2 should complete and write `review.json` with real findings.

#### 2 · A malformed waiver / deferred-tests table now fails Preflight

**Symptom** — the run stops at the **root Preflight stage**, before any gate:

```
MALFORMED REGISTRY: §12.11 waiver registry (framework/agent.md): missing a 'status' column …
PREFLIGHT FAILED — fix the above before the gates can run.
```

**Why** — a renamed column or a row missing a cell used to be skipped without a word, silently
shrinking the registry — a waiver quietly not applied, or an expired waiver quietly no longer blocking.

> This check runs at the **root stage**, so a malformed table blocks the *entire* pipeline, not just one
> gate. It is not the update breaking your build — it is the update surfacing something already broken.

**Fix (≈2 minutes)** — restore the table's header row and give every data row exactly one cell per
column. Required columns: `Rule`/`ID`, `Status`, `Expires` (waivers) · `Test ID`, `Owner`, `Expiry`
(deferred tests). Markdown stays the format — only its shape is validated.

**Verify** — run it locally before pushing:

```bash
python framework/pipelines/scripts/waiver-check.py --registry framework/agent.md
python framework/pipelines/scripts/preflight.py
```

#### 3 · Re-run setup if your primary buddy is Cody, Rex, Lex or Sam

**Why** — this release updates `skills/code-review.md`, `skills/scrum-metrics.md`,
`skills/brownfield-discovery.md`, and the **Rex** and **Sam** buddy definitions. Those files are
**inlined into each person's local, git-ignored config** at setup time, so a plain `git pull` will *not*
deliver them.

**Fix** — each affected team member re-runs setup in their checkout (the updater detects this and
prompts):

```bash
setup.bat            # or: python setup-project.py
```

Everything else in this release arrives via `git pull` and needs no re-run.

### Things to know (no action unless they fire)

- If G2 reports **"review incomplete"** on a very large PR, tune `G2_CHUNK_MAX_CHARS` (smaller batches)
  or `G2_MAX_TOKENS` (bigger budget) — don't route around it.
- The four **starter lesson files** are generic examples, not project history. Edit or delete them
  freely as your own lessons accumulate.
- `baseline-metrics.py` is a **reference implementation**: its OData `$select` / `$filter` clauses follow
  the default Agile process template and may need tuning to yours. Use `--local <fixture.json>` to
  compute offline.

  ```bash
  python framework/pipelines/scripts/baseline-metrics.py \
    --org <org> --project <project> --fte <n> --out baseline.json --markdown baseline.md
  ```

### How to upgrade

```bash
git pull                     # gate scripts, docs, new tooling
setup.bat                    # ONLY if your primary buddy is Cody, Rex, Lex or Sam (see item 3)
```

### How to verify

```bash
python framework/pipelines/scripts/preflight.py     # registries + scripts + variables
python -m pytest tests -q                           # if you run the pack's own suite
```

Then open a small PR and confirm G1/G2 complete as expected.

### Rollback

Project-owned content is untouched — your `agent.md §12`, `product-context.md`, `specs/`, and
accumulated lessons all survive. To roll back, pin the previous framework version
(`framework/VERSION` = `1.35.0`) and re-run setup.
