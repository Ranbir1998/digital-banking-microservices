# Cross-buddy lessons — the institutional memory layer

> Project-scoped knowledge **every buddy reads at session start**. One file per domain.
> Buddies append when something domain-cross-cutting is learned; every other buddy benefits
> on its next session. This is the institutional memory the personal memory layer can't carry.
>
> **Multi-user safe.** This is the only memory layer committed to git. It stores objective
> domain knowledge (decisions, vendor quirks, patterns) — not personal preferences. Multiple
> users and buddies can append safely. **Lex curates weekly** — deduplicating, resolving
> contradictions, pruning stale entries — and opens a PR for team-lead review.

---

## Why this exists

Per-buddy memory (`<buddy>-memory.md`) holds what each buddy uniquely learns — Ada's persona
shorthand, Cody's project idioms, Tess's known flakes. But some things every buddy needs to
know:

- The auth module's quirks (Ada drafts auth specs · Aldo designs auth ADRs · Cody implements
  auth code · Tess tests auth flows · Rex deploys auth scanners).
- A decision the Architect made about session storage that affects everyone downstream.
- A vendor's API gotcha that bit Cody once and will bite Tess if it isn't surfaced.

Without a shared layer, every buddy re-learns the same domain reality. Each session burns
context re-discovering what another buddy already worked out.

This directory is that shared layer.

---

## File layout

```
framework/agents/memory/_lessons/
├── README.md                    ← this file
├── _TEMPLATE.md                 ← starting shape for a new domain
├── auth.md                      ← one per major domain (lazy — create when needed)
├── payments.md
├── data-pipelines.md
├── ui.md
├── infrastructure.md
└── …
```

> **Starter lessons ship with the framework.** `coding-standards.md`, `code-review.md`, `ci-gates.md`,
> `infrastructure.md` and `specs-and-requirements.md` arrive pre-filled with generic entries drawn from
> the framework's own rules, so the memory layer is useful on day one and the file shape is obvious.
> Each carries a **STARTER LESSON** banner. They are *not* project history — edit them freely, delete
> any line that isn't true here, and remove a whole file if it adds no value: setup installs them once
> and an update never restores or overwrites them. Your real lessons should displace them.

One file per domain or major component. Buddies read the directory at session start; on
domain matches (Story summary mentions "auth"; ADR title contains "payments"; etc.) they
load the relevant file. Files stay small — they're domain *crystallisations*, not catch-all
notes.

---

## What goes in a lesson file

Each file uses the same six-section shape — keeps the format predictable so any buddy can
parse any file.

```markdown
# Lessons — <domain or component name>

_Last meaningful update: 2026-05-13_

## Decisions in force
- 2026-04-15 — Adopted OIDC via Microsoft Entra ID (ADR-0010). Token format: id_token (JWT).
  Session: server-side, redis. Replaces ADR-0007 (cookie-based).
- 2026-05-02 — Session storage moved to redis cluster mode in prod-eu only (ADR-0011).

## Vendor quirks
- IdP rate-limits the /token endpoint at 200/min per client. AC-3 (unexpected error)
  fires more often than spec'd if we exceed.
- Entra ID `access_denied` reason field is freeform — don't pattern-match; treat as
  opaque string and log.

## Patterns to reuse
- Correlation ID propagation: use `app.http.client`, not `requests` directly.
- Audit logging on every callback (success + failure) — schema in `app/audit/schema.py`.
- Error class: `AppError(code=, status=)` — never bare exceptions.

## Anti-patterns observed
- Three Stories tried mocking the IdP in integration tests; flaky. Use a real fake-OIDC
  fixture (tests/fixtures/fake_oidc.py).
- TODO comments referencing ADR decisions that have since landed — clean up at
  spec-sync time, don't leave them.

## Open questions
- Refresh-token rotation policy — proposed in ADR-0013 (draft).
- Multi-tenant identity mapping — no decision yet; Sofia investigating.

## Operational guardrails
- 2026-06-07 — BEFORE modifying any PR (PATCH/PUT/amend): check PR state first —
  verify status != "completed". PRs can be merged between turns by teammates.
  Learned: Rex tried to PATCH PR #5809 after it was already merged → TF401181.
  Affects: Rex, Cody, any buddy using az repos pr commands.
  By: giulia (Rex)
```

The shape isn't rigid — add more sections if a domain needs them. But keep the **six
default headings** as a baseline so buddies can locate the section they need.

---

## When to write a lesson

A lesson is worth recording when:

1. **It's domain-cross-cutting.** Affects more than one role's work.
2. **It's non-obvious.** Couldn't be inferred from the spec or the code alone.
3. **It will recur.** A one-off observation doesn't earn a line; a pattern does.
4. **It changes how future work should be done.** A decision, a quirk, a reusable pattern,
   an anti-pattern.

If a buddy's about to write a lesson, it should **propose the entry to the user first**
(diff-style). Memory edits land only after explicit OK — the user owns the lessons file. This is one
instance of the general **proactive improvement loop** every buddy runs
(`framework/agents/core/improvement-and-deferred.md` → "Proactive improvement loop"): notice → classify →
propose → ask → route. A lesson is the *project-knowledge*
branch of that loop; a change to a rule, guideline, or buddy prompt is the *framework* branch and is
routed to Sam's Process Improvement Report instead (see `agent.md §2.1` for who owns which file). When a
project lesson also shows a framework gap, write both: the lesson, and its `Framework impact:` line —
that is how the gap reaches the framework.

---

## When NOT to write a lesson

- Personal preferences (those live in the buddy's own memory file).
- Speculation phrased as fact.
- Anything sensitive (PII, customer data, credentials — same rules as personal memory).
- Notes that duplicate the ADR registry — link to ADR-####, don't restate it.

---

## When to promote an error to a shared guardrail

An error starts in **personal memory** (the buddy that made the mistake). It gets
promoted to the shared `_lessons/` **Operational guardrails** section when:

1. **Cross-cutting.** The error could happen to OTHER buddies or OTHER users.
   Example: "Check PR state before PATCH" affects Rex, Cody, any buddy using `az repos`.
2. **Tool/API behavior.** The error reveals non-obvious behavior of an external tool.
   Example: "ADO PATCH returns TF401181 on completed PRs — it doesn't just no-op."
3. **Race condition.** The error is caused by concurrent activity (teammates, CI, etc.).
   Example: "PRs can be merged between turns — always verify state before modifying."

**Don't promote when:**
- The error was a one-off typo or misunderstanding (not a systemic risk).
- The error is buddy-specific and wouldn't affect other buddies.
- The error is already prevented by a pipeline gate (CI catches it automatically).

**Format for shared guardrails:**
```
- <date> — BEFORE <action type>: <specific check to perform>.
  Learned: <what went wrong, who hit it, error message>.
  Affects: <which buddies/roles would hit this>.
  By: <person> (<buddy>)
  Framework impact: <optional — what the framework should change>
```

**Escalation to permanent framework rule (via Sam):**

When the same guardrail in **≥ 3 `_lessons/` entries from ≥ 2 contributors** (their `By:` lines) appear,
Sam's Process Improvement Report flags it as a 🤖 Buddy/Framework action:
the guardrail gets promoted to a permanent rule in the buddy's system prompt. Only the shared,
attributed lessons count — personal memory is one person's, on one machine, and Sam can't see it.
This is how the framework self-improves from real errors.

---

## How buddies use lessons

| Phase | Who reads | What they pull |
|---|---|---|
| **Phase 01** (Ada drafting) | Ada | "Decisions in force" + "Patterns to reuse" — to align summary + ACs with established posture. "Operational guardrails" — to avoid known spec-writing pitfalls. |
| **Phase 01** (Faye designing) | Faye | "Patterns to reuse" — design system conventions. "Vendor quirks" — Figma/tool constraints. "Operational guardrails" — to avoid known design handoff errors. |
| **Phase 02** (Aldo designing) | Aldo | All sections — especially "Open questions" (decisions to make) and "Vendor quirks" (constraints to honour). "Operational guardrails" — to avoid known architectural errors. |
| **Phase 03** (Cody implementing) | Cody | "Patterns to reuse" + "Anti-patterns" + "Vendor quirks" — to match existing idioms. "Operational guardrails" — to avoid known PR/CI/tool errors. |
| **Phase 04** (Tess testing) | Tess | "Vendor quirks" + "Anti-patterns" — to design tests that catch the right failures. "Operational guardrails" — to avoid known test infrastructure errors. |
| **Phase 05** (Rex shipping) | Rex | "Decisions in force" — for the release-note narrative. "Operational guardrails" — to avoid known deployment/PR/pipeline errors. |
| **Anytime** (Lex digesting) | Lex | "Open questions" + "Decisions in force" — to surface unresolved items. Curates "Operational guardrails" — deduplicates, retires resolved ones. |
| **Cross-phase** (Sam analysing) | Sam | ALL sections — especially "Operational guardrails" to detect error patterns across buddies. A guardrail in ≥ 3 entries from ≥ 2 contributors → candidate for a permanent framework rule; every `Framework impact:` line → a 🤖 Framework action. |

---

## In-session self-improvement

When a buddy proposes appending to a lessons file during a session, it also checks whether
existing entries are stale, contradicted by the new entry, or duplicated. Proposes the
cleanup; user approves; file evolves cleanly.

## Lex curator — weekly cleanup

When multiple buddies across multiple users append to lessons throughout the week, files get
messy. **Lex runs a curation pass weekly — sooner when a file passes ~150 lines —** (invoked as `"Lex, curate lessons"`):

1. **Deduplicate** — same fact stated differently by two contributors → merge, keep the
   richer version, attribute both.
2. **Resolve contradictions** — newer entry supersedes older → update, note what changed.
3. **Promote answered questions** — "Open questions" with answers in merged ADRs → move to
   "Decisions in force".
4. **Prune stale entries** — superseded >90 days, resolved questions, patterns that no longer
   apply.
5. **Split overgrown files** — a lessons file over ~150 lines → propose split by sub-domain (a personal
   memory file's threshold is ~200 lines: the buddy's own pruning, not Lex's).
6. **Standardise format** — ensure the six-section template shape is maintained.
7. **Cross-reference ADRs** — flag lessons referencing superseded ADRs.

**Approval flow:** Lex creates a branch, commits the cleanup, and opens a PR. A team lead
reviews and merges. No silent rewrites — the team owns the lessons.

---

## Difference from `docs/adr/`

ADRs are formal architecture decisions — single-shot, dated, signed. Once written, they
rarely change.

Lessons are **operational distillations** of how the team works in a domain — they capture
patterns, quirks, and the *practical consequences* of decisions ADRs may have already
formalised. Lessons reference ADRs but don't replace them. ADRs say *what was decided*;
lessons say *what working in this domain actually feels like*.
