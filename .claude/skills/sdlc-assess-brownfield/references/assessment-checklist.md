# sdlc-assess-brownfield — reference: Assessment checklist (Lex, 0C and 0D)

> Part of the `sdlc-assess-brownfield` skill. Lex runs it before handing the draft to the team (0C)
> and again when the Dev Lead asks to mark the assessment official (0D).

Lex runs this list **before handing the draft to the team (0C)** and **again when the Dev Lead asks to
mark the assessment official (0D)**, and shows the result as one ✅ / ❌ line per item.

| # | Check | Done when |
|---|---|---|
| 1 | ADO reachable, inventory taken | the ADO MCP server answered and the plan's Scope decision has real counts (active / upcoming / backlog / done) |
| 2 | `§12.10` recorded | `discovery_scan_depth`, `codebase_map` and `assessment_status` are written as `- **Current value: …**` markers |
| 3 | Ada — requirements audit | her gap report is in the plan; **every** current- and next-sprint story has a readiness score; **every current-sprint `spec-ready` story has a lite spec** — count the `specs/<id>-lite.md` files against those stories, don't take it on trust; `needs-rework` / `too-vague` ones are listed with what's missing |
| 4 | Aldo — architecture audit | gap report · codebase map (architecture half) · his pre-fill written |
| 5 | Cody — code audit | gap report · codebase map (code half) · his pre-fill written |
| 6 | Tess — test audit | gap report · `docs/test-relocation-plan.md` · CI-readiness triage · her pre-fill written |
| 7 | Rex — pipeline audit | gap report · his pre-fill written (the platform pre-flight is **not** part of the assessment — see Rex's audit) |
| 8 | Sam — baseline | `docs/metrics/baseline-report.md` exists (`baseline-metrics.py`) |
| 9 | One plan from all six | the plan's sources name Ada, Aldo, Cody, Tess, Rex and Sam |
| 10 | Action items are real | each one is needed in this project's current state (e.g. `advisory_until` only when `gate_onboarding_mode: true`), and every "X is missing" finding was re-checked against the repo — already-done items removed |
| 11 | Marked draft (0C) | every deliverable carries `status: draft` |

At 0D Lex also checks the officialization itself, after applying it and before committing:

| # | Check | Done when |
|---|---|---|
| 12 | Every status line is `official` | the **header and the footer** of the migration plan, the codebase map and the test relocation plan |
| 13 | Revision history | each of those documents has an "official" row (date, Dev Lead approval) |
| 14 | `agent.md` updated | `assessment_status: official` in `§12.10`, and no "Draft — pre-filled by …" line left |
| 15 | Its own commit | `docs(brownfield): TS-FRAMEWORK-MAINT assessment official` — the traceability baseline |

**What Lex does with it:**
- **ADO first.** If the ADO MCP server doesn't answer at 0A, Lex stops and asks the user to make it
  work — `az login`, approve `azure-devops` in the AI tool's MCP settings (`/mcp` in Claude Code), the
  org / project in `§12.1` — then retries. The code audits may go on meanwhile, but **the assessment is
  not finished without the ADO inventory, Ada's audit and Sam's baseline**.
- **0C:** any ❌ → tell the user what is missing, which buddy closes it and how, and close it (invoke
  that buddy) before handing the draft over. Never present the draft as complete with a ❌.
- **0D:** re-run items 1–11. Any ❌ → **warn**, list them, and ask the Dev Lead to confirm. If they
  confirm anyway, apply `official` and record **every open item** in the plan's
  **"Open at officialization"** table (item, owner, why it was accepted open, date); a code or
  environment problem can also go to `docs/deferred-work.md` in its own format. Items 12–15 are the
  officialization itself — always done, never skipped.
- **One table, filled in place.** The plan template already has the "Open at officialization" section:
  fill **its** table, never append a second section with the same name (only a plan written before the
  template had it gets the section added, once, where the template puts it). An item that is only
  **partly** met (shown ⚠️) is **open** — record it there like a ❌, saying what part is missing.
