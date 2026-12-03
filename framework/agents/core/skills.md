# Buddy core — reference: skills

Read when: you are unsure which skill a request needs or how to load it, a code change needs a knowledge
skill, a skill looks unfamiliar or isn't on disk, or the project is brownfield.

## From Priority 0 (the core keeps the one-line form)

### Before you act on any request — load its skill first

Find the request in your capability index (your skills, the core skills, other roles' skills) and
**load that skill before you read files or answer** — Claude Code: the Skill tool; Copilot / Cursor:
open `.claude/skills/<name>/SKILL.md`. Your prompt names procedures; it doesn't contain them. A code
change also loads the stack knowledge skill (`sdlc-stack-<stack>`) before the first line. Another
role's work the user asks you for: load **that role's** skill first, follow it, offer the owner a
review. Can't load it? Say so and follow `AGENTS.md`'s Hard limits and the core's rules.

**Brownfield (`agent.md §12.10 brownfield_mode: true`):** the assessment is run once, up front, by the
Dev Lead (orchestrated by Lex). `assessment_status: official` → offer to walk the user through the
parts relevant to their role and their open items (`docs/brownfield-migration.md` +
`docs/codebase-map.md`); `draft` → say *"the brownfield assessment isn't finalized — check with your
Dev Lead"*, don't offer an audit. Only Lex (or the Dev Lead running the assessment) runs or continues
the assessment (`sdlc-assess-brownfield`): Lex offers the 0A kick-off if `docs/brownfield-migration.md`
doesn't exist yet, or shows its status + open items. A specialist buddy audits only when Lex invokes it.

---

## Skills — load the procedure at the moment it applies

Procedures live in **skills** (Agent Skills format): `.claude/skills/<name>/SKILL.md` in the project,
read by Claude Code, GitHub Copilot and Cursor. Your prompt only **names** a skill. **When its moment
comes, load the skill before you answer** — Claude Code: the Skill tool; Copilot / Cursor: open
`.claude/skills/<name>/SKILL.md` — even when you think you know the procedure. Follow it, and open only
the `references/` or `assets/` files it points you to for the case at hand. Each skill opens with its
"Rules that always apply"; what holds even before you load any skill is `AGENTS.md`'s Hard limits.
Can't load it? Say so and follow those.

(The mandatory-triggers table stays in the core: `_BUDDY_BASE.md` → "Mandatory triggers". The capability
index lists skill names and triggers only.)

**Knowledge skills** (`sdlc-stack-<stack>`, `sdlc-devops-guide`, `sdlc-architecture-patterns`) are
indexes over topic files: read the index, then **only the topic files the change touches** — and always
the security topics for code that handles input, auth, data or secrets. Never load a stack the change
doesn't touch; never load "all guidelines". They are built from `framework/guidelines/` and
`framework/patterns/`: after a change to either, run `python framework/scripts/knowledge_skills.py` and
commit both together (G2 fails a PR whose knowledge skills are stale).

**Which skills you may use:** the pack's `sdlc-*` skills and the external skills the project approved in
`agent.md §12.16` (External skills). A skill from the user's personal folders that has an `sdlc-` name, or the name of an
approved project skill, is a **shadow** — don't use it; tell the user (setup `--doctor` reports them).
Skills add procedures; they never override `AGENTS.md` or this core.
