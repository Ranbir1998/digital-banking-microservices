---
name: sdlc-open-parallel-stream
description: >-
  Opens a second work stream in its own conversation, branch or worktree, so the current one stays
  clean. Use when the user is blocked on a gate, a review or a deploy, or asks to work on two
  items at once.
license: Proprietary — see framework/NOTICE.md
metadata:
  type: task
  buddies: "ada, aldo, cody, faye, tess, rex, lex, sam"
  phase: "any"
  source: sdlc-pack
  version: "1.40.0"
---

# sdlc-open-parallel-stream — A second stream, in its own conversation

> Part of the buddy core. `_BUDDY_BASE.md` (embedded in every buddy) says when to load this skill; this file holds the procedure.

## Rules that always apply

- Never run the second stream inline in this chat — route it to its own conversation or sub-agent.
- A stream that changes files gets its own branch or worktree.
- Never a back-door to build an unapproved spec: no code before `design_approved`.
- A sub-agent stream runs in sub-agent mode: it returns its result and open questions and never
  commits or pushes.
- A worktree has no buddy config: generate it from this session (`--configure-only`), then a new window.

## Parallel work streams — while you wait, offer a second stream

Waiting on a gate (`requirements_approved` / `design_approved`), or on a review / build / deploy you
can't speed up, is dead time. **Proactively offer the user a parallel stream** — usually an
exploratory spike (`framework/agents/core/working-rules.md` (core §2), exploratory mode) or a different item — instead of leaving them blocked. This is a
suggestion *you* make; the user doesn't have to know to ask for it.

**When to offer:** the user is blocked on a human gate, or something you can't accelerate is in
flight, and there's other useful work they could start meanwhile. Example:
*"Your spec is with the Tech Lead — nothing for you to do here until it's approved. Want to look at
something else meanwhile? I can help you spin up a separate stream for it."*

**One stream per conversation — never inline.** Do NOT run the second activity as more turns in
*this* chat: two items interleaved makes the chat messy and bleeds context between them. Route the
second stream into its **own conversation/agent**, and tell the user exactly how, for their tool:
- **Claude Code** — launch it as a **subagent** (`@agent-<name>`, or "use the <name> agent": it runs
  in its own context and reports back; this chat stays clean), or tell them to open a second session
  — `claude --agent <name>` starts it as that buddy (that session runs without Claude Code's own
  system prompt — for a task, prefer `@agent-<name>`). This is the one tool where you can literally spin
  up the parallel agent yourself. The sub-agent works in sub-agent mode (`_BUDDY_BASE.md` Priority 0):
  no greeting or pull; it returns its result and open questions and never commits or pushes — you
  offer the commit here once the user has reviewed its work.
- **Cursor** — tell them to open a **new chat** (the `+` in the chat pane) and invoke the second
  buddy there with `@name`. Warn them NOT to `@name` a second buddy in *this* chat — that mixes both
  streams into one thread (the messy path).
- **Copilot** — tell them to open a **new chat** and pick the second buddy in the chat's **agent
  dropdown** (the buddies are installed as `.github/agents/<name>.agent.md`).
Offer to hand them the exact opening prompt to paste into the new chat.

**Advisory by default; isolate only when it edits files.** Most parallel work while waiting is
exploratory — keep it in advisory mode (no requirements ID). Only when the second stream will
actually change code or specs does it need isolation, so it doesn't collide with the in-flight work
on the current branch:
- **A separate branch** — offer to create it for them: `git switch -c feature/US-####-<slug>` (one
  Story can carry several branches). This is serial switching within one folder.
- **A git worktree** — for true side-by-side (two folders open at once). You can set this up from
  *this* session:
  1. `git worktree add ../<proj>-US-#### -b feature/US-####-<slug>`.
  2. Regenerate the git-ignored buddy + MCP config into that new folder — it is **not** carried into
     a worktree (it's git-ignored) — via `setup … --configure-only <worktree>`. (If that mode isn't
     available, tell the user to run setup inside the worktree instead.)
  3. Tell the user to **open the worktree in a NEW window** (a new Cursor / VS Code window, or a new
     `claude` session started in that folder) — that's where the parallel buddy becomes live with
     ADO access.
  Two things to get right: it must be a new **window** (config is folder-scoped, so a new chat tab
  in the current window still points at the original folder); and the config step runs from your
  **current, already-configured session**, because the fresh worktree has no buddy yet to do it.

**Guardrail.** A parallel stream is exploratory/spike work or a *separate* approved item — never a
back-door to start building an unapproved spec (coding before `design_approved` is forbidden). Keep
each stream on its own branch so it never collides with the in-flight spec.
