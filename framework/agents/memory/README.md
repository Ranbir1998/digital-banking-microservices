# Buddy memory — how it works

> Two layers, designed for multi-user teams. Personal preferences stay local (your machine).
> Shared domain knowledge lives in git (the lessons directory). A curator (Lex, weekly) keeps
> the shared layer clean.

---

## The two layers

| Layer | Where | In git? | Who writes | Who reads |
|---|---|---|---|---|
| **Personal memory** | User-scoped local path (see table below) | **No** | Only your buddy | Only your buddy |
| **Cross-buddy lessons** | `_lessons/<domain>.md` (this directory) | **Yes** | Any buddy, any user | Every buddy, every user |

### Why this split?

In a real team, multiple people share the same role — three developers all use Cody, two BAs
both use Ada. If personal preferences and project knowledge lived in the same git-tracked
file, users would overwrite each other on every commit.

**Personal memory** is subjective — tone, verbosity, shortcuts, session context. It stays on
your machine.

**Cross-buddy lessons** are objective domain knowledge — project conventions, decisions,
vendor quirks, reusable patterns. True regardless of who discovered them. Safe to share via
git.

---

## Layer 1 — Personal memory (local, not in git)

Each user's buddy keeps a personal memory file on their own machine:

`.sdlc/memory/<buddy>-memory.md` **in the repository, git-ignored** (`<buddy>` = the buddy's name in
lower case, e.g. `cody`). One file per buddy and per project, the same file whichever AI tool you use
(Claude Code, Cursor, Copilot): it never leaks into another project, it follows you when you switch
tools, and no tool needs permission to write outside the workspace. It is never committed — setup
adds `.sdlc/` to `.gitignore`. (Before v1.42.0 it lived in your home folder, per tool; setup (update)
copies an existing file here once and leaves the old one untouched.)

Created lazily — when something personal is worth remembering, the buddy proposes the first entry
and writes it on your yes. Missing file = fresh start, no prior context.

### What goes in personal memory

| Category | Examples |
|---|---|
| **Preferences** | "User prefers terse responses." · "User wants ADO sync confirmation before it fires." |
| **Personal shortcuts** | "User refers to the auth module as 'the gate'." · "User prefers AC-001 IDs." |
| **Session context** | "Last session: drafted US-1240, Phase 01 review pending." |
| **Role-specific notes** | Each buddy may add categories unique to its role (the "What … remembers" section of its page, which it reads for the memory file shape). |

### Rules

- The buddy reads it at session start and proposes entries when something personal happens.
- **Propose, don't apply silently.** Show the diff; user confirms.
- The user can edit or delete the file at any time. The buddy re-reads without arguing.
- **Never store:** secrets, credentials, PATs, PII, customer data, speculation phrased as fact.

---

## Layer 2 — Cross-buddy lessons (in git, shared by the whole team)

```
framework/agents/memory/
├── README.md                       (this file)
└── _lessons/                       ← cross-buddy institutional memory
    ├── README.md                       contract for the shared layer
    ├── _TEMPLATE.md                    starting shape for a new domain file
    ├── auth.md                         one file per major domain (lazy)
    ├── payments.md
    └── …
```

One file per domain or major component. Created lazily when something worth sharing is
discovered. See [`_lessons/README.md`](_lessons/README.md) for the full contract, format,
and triggers.

### What goes in lessons (not personal memory)

| Category | Examples |
|---|---|
| **Decisions in force** | "2026-05-13: Adopted OIDC via Microsoft Entra ID (ADR-0010)." |
| **Vendor quirks** | "IdP rate-limits /token at 200/min per client." |
| **Patterns to reuse** | "Correlation ID: use `app.http.client`, not `requests` directly." |
| **Anti-patterns observed** | "Don't mock the IdP in integration tests — use `tests/fixtures/fake_oidc.py`." |
| **Open questions** | "Refresh-token rotation policy — ADR-0013 in draft." |

**Rule of thumb:** if what you learned would help someone in a *different role* working on
the same domain, it's a lesson. If it's only useful to *you personally*, it's personal memory.

### How lessons get written

1. A buddy discovers something domain-cross-cutting during a session.
2. The buddy proposes the entry to the user (diff-style). User approves or edits.
3. The buddy appends to the relevant `_lessons/<domain>.md` file.
4. The file is committed to git — visible to every buddy and every team member.

### Lex curator — weekly lessons cleanup

Shared lessons files get messy when multiple buddies across multiple users append throughout
the week. **Lex runs a curation pass weekly — sooner when a file passes ~150 lines —** to keep them clean:

1. **Deduplicate** — same fact stated differently by two people → merge, keep the richer version.
2. **Resolve contradictions** — newer entry supersedes older → update, note what changed.
3. **Promote answered questions** — "Open questions" with answers in merged ADRs → move to
   "Decisions in force".
4. **Prune stale entries** — superseded decisions, resolved questions, outdated patterns.
5. **Split overgrown files** — a lessons file over ~150 lines → propose split by sub-domain.
6. **Standardise format** — ensure the six-section template shape is maintained.
7. **Cross-reference ADRs** — flag lessons referencing superseded ADRs.

**Approval flow:** Lex creates a branch, commits the cleanup, and opens a PR for team-lead
review. No silent rewrites — the team owns the lessons.

---

## What NEVER goes in any memory layer

- Secrets, credentials, PATs, PII, customer data — these belong in your team's secret store.
- Speculation phrased as fact.
- One-off observations that won't recur (keep memory dense).
- Duplicates of ADR content — link to `ADR-####`, don't restate it.

If you find any of the above in a lessons file, delete it. Buddies will accept the deletion
without arguing.

---

## Pruning

Both layers grow. When a personal memory file passes ~200 lines, the buddy proposes a pruning
pass. When a lessons file passes ~150 lines, Lex proposes a split or archive. The user (for
personal) or team lead (for lessons) owns the call.
