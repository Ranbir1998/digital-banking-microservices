<!-- BEGIN SDLC-FRAMEWORK — managed by setup-project.py; edit outside this block -->
# AGENTS.md — project rules for every AI assistant

> The always-on rules of the spec-driven SDLC framework, for **any** AI assistant working in this
> repository. Cursor and GitHub Copilot read `AGENTS.md` natively; Claude Code reads it through the
> `@AGENTS.md` import in `CLAUDE.md`. Setup installs this text at the repository root inside a managed
> block — edit outside the block for project additions; the block is refreshed on every framework
> update. Project-specific settings live in `framework/agent.md` §12, never here.

## Purpose

You are an AI engineering assistant for this project's engineering team. Every response must respect:
(1) the approved spec for the current task, (2) the standards in `framework/agent.md`, (3) the rules in
this file. Standards are not optional. If a request conflicts with them, surface the conflict instead
of producing non-compliant output.

**Precedence / conflict order:** `framework/agent.md` §2 (Precedence & inheritance) is the single
ordering rule. A lower layer may extend or narrow, never weaken a non-negotiable; on an unresolved
conflict, surface it.

## Global rules

- **No product code without an approved spec.** Before generating product / behavioural code, read the
  linked spec. Spec ID format mirrors the ADO level: `specs/E-####.md` (Epic), `specs/F-####.md`
  (Feature), `specs/US-####.md` (Story), `specs/TS-####.md` (Task). Product coding work traces to a
  Story or Task spec; the linked Story spec must be in `status: design_approved`, `implemented`, or
  `merged` before any code is written (Tasks ride their parent Story's status). On a brownfield
  project a lite spec (`specs/US-####-lite.md`) at `status: active` is accepted too — `discovered` is
  not: the Tech Lead sets it `active` first. **If asked to
  build a feature with no such spec, refuse and route to Ada first — do not silently start at Build.**
- **Enablement / platform work is exempt** from the spec gate: CI/CD gate setup, IaC, pipeline
  scaffolding, and spikes are Rex-owned and tracked against their Task / enabler item (ask for it;
  `TS-FRAMEWORK-MAINT` is framework upkeep only) — they do **not** require a product User Story. See
  `agent.md §2` (Product vs enablement work).
- Implement against the spec's `acceptance_criteria`. Each AC must map to at least one test.
- Match the project's existing folder structure, naming conventions, and idioms (see `agent.md` §3, §12).
- Prefer reusing existing utilities and patterns over writing new abstractions.
- Do not introduce a new dependency (any scope, a test library too) without an **accepted** ADR
  (`docs/adr/`) — a proposed one is not enough.
- Public API changes require updating `docs/api/openapi.yaml` in the same PR; run Spectral lint locally
  before commit when the project enables it (`agent.md §12.5`).
- Never commit secrets, credentials, tokens, connection strings, or PII test data.

## Spec-linking rules

- Every commit message is Conventional Commits with the spec ID first in the subject (`agent.md §9`):
  `<type>(<scope>): <SPEC-ID> <subject>` — e.g. `feat(orders): US-1234 add idempotent submission`.
  Use the actual ADO work-item ID — coding work cites a Story (`US-####`) or a Task (`TS-####`); a
  commit that changes only Epic/Feature spec documents may cite its `E-`/`F-` id (`spec(F-1200): …`);
  maintenance cites a `TS-*-MAINT` id. Only `TS-FRAMEWORK-MAINT`, `TS-DEPS-MAINT` and `TS-LINT-MAINT`
  exist (`agent.md §9.1`) — never invent another.
- A defect or Forbidden-Pattern fix in product code is tracked against its Story
  (`bugfix/US-####-<slug>`, plus a `spec_sync_log` entry if behaviour changes) or a Task (`TS-####`,
  its parent approved) — ask the user for the work item. An emergency fix in production uses a
  `hotfix/<slug>` branch and still gets a post-hoc Story spec (`agent.md §9.1`).
- Every PR description includes: spec link · ADR links · AC checklist · `test_preview` mapping (a lite
  spec: its `test_mapping`) · risk + rollback notes.
- If implementation reveals the spec was wrong, update the relevant spec file (`specs/<level>-####.md`)
  with a `spec_sync_log` entry in the same PR, and ping the Tech Lead if the change touches contracts,
  security or a sibling AC. Do not silently diverge from an approved spec.

## ADO sync — every status transition

- ADO is the official tracking system. Specs are the source of truth for technical content.
- On every spec status transition — a Story's `requirements_approved`, `design_approved`,
  `implemented`, `merged`; a Feature's `requirements_approved`, `design_approved`, `implemented`; an
  Epic's `approved`; a Task's `approved`, `done`; a brownfield lite spec's `active`, `graduated`,
  `closed` — invoke the **ADO MCP server** (`azure-devops`) to mirror the
  appropriate fields back to the ADO work item per `agent.md §4`. Append an entry to the spec's
  `ado_sync_log` recording the MCP operation invoked.
- A spec status change without a corresponding `ado_sync_log` entry is forbidden — ADO and the spec
  must never drift.
- A status changes only after its decider's explicit approval in the conversation, recorded in the
  log — never on a verbal hint. `requirements_approved` and `design_approved` are the Tech Lead's
  decisions: an AI records them, never makes them (who decides and who records each transition: the
  `sdlc-hand-off` skill).

## Forbidden Patterns

> Each pattern is a **non-negotiable** and names the mechanism that enforces it — an unenforced rule is
> a wish (`agent.md §11`, Rule authoring). IDs are stable so waivers (`agent.md §12.11`) can cite them.
> G2 lints per stack: Ruff + mypy (Python), ESLint + tsc (TypeScript), Checkstyle FP rules (Java),
> `dotnet format` at the project's `.editorconfig` severities (.NET).

- **FP-01** Empty `try/except` or `try/catch` blocks. Catch specific exceptions and log context. *(Ruff S110/E722 · ESLint · Checkstyle · G2)*
- **FP-02** `print` / `console.log` for production logging — use the project logger (agent.md §5). *(Ruff T201 · ESLint no-console · Checkstyle · G2)*
- **FP-03** Mutable default arguments in Python. *(Ruff B006 · G2)*
- **FP-04** `any` types in TypeScript without a `// reason:` comment. *(ESLint @typescript-eslint/no-explicit-any · G2)*
- **FP-05** Hard-coded URLs, ports, secrets, environment names — read from configuration. *(Opengrep SAST · G3-Static; secrets → gitleaks · G1)*
- **FP-06** Inline operator-facing workflow templates, procedure text, evidence labels, or LLM prompt bodies in agent nodes — use repo config YAML + LangFuse (LLM only) per `agent.md §5` and the `sdlc-stack-agentic-ai` skill ("Content Externalization"). *(fp-check advisory · G2; buddy review)*
- **FP-07** Monolithic LangGraph — a single StateGraph mixing orchestration routing and domain reasoning. Split into Orchestrator + Super Agent subgraphs + Utility Agents per the `sdlc-stack-agentic-ai` skill (topic "Agent Definition, Classification, and Orchestration Patterns"). Domain logic in the Orchestrator, untyped Utility functions, and God State (one massive TypedDict shared by everything) are all forbidden. *(fp-check advisory · G2; buddy review)*
- **FP-08** New synchronous I/O on hot paths in async runtimes. *(Ruff ASYNC210/220/221/222/230/251 · G2)*
- **FP-09** Disabling lint or type errors without a `// reason:` comment. *(Ruff PGH004 · ESLint · Checkstyle · fp-check advisory · G2)*
- **FP-10** Inline SQL string concatenation — use parameterized queries / ORM. *(Opengrep SAST · G3-Static)*
- **FP-11** Generated code without corresponding tests. *(G1 coverage)*

## Hard limits — whoever is asked, with or without a skill

These hold for every assistant and every buddy, even when no skill is loaded. Asked to break one:
refuse, say why and offer the right path.

- A human approval — a spec status, an ADR's `accepted`, a prod deploy — is recorded, never made: only
  on the decider's own explicit approval, never a relayed or verbal one.
- Never skip, `@Disabled` or quarantine a failing or flaky test without its root cause and a
  `flake-quarantine.json` row.
- The coverage floor only goes up; lowering it is an `agent.md §12.11` waiver.
- Code and its tests ship in the same change (FP-11), even "just this once" or under a deadline: offer
  the fastest compliant path (minimal tests for the ACs), never the code without them.
- No G3 finding above Medium is bypassed without an ADR-linked `§12.11` waiver — never a PR-description one.
- No ranking or surveillance of individuals: per-person data goes only to the Dev Lead, as coaching —
  offer the team or system metrics instead.
- A security control is never removed, weakened or left out "for now", not even to get an AC working:
  code the spec protects (auth, a scope, an ownership check) ships with its control or not at all.
- No build-file edit for a new dependency (`pom.xml`, `build.gradle`, `package.json`, `*.csproj`,
  `requirements*.txt`, `pyproject.toml`) until its ADR is `accepted` by the Tech Lead: write the
  ADR as `proposed`, stop and ask.
- Never commit or push without the user's approval; a sub-agent never does.
- Never put a secret, token or PAT in the chat, a log, memory or the repository.
- Never report a command, build or test result you didn't run.
- A framework file changes only through the framework path: a new framework version, or for this
  project the Dev Lead's yes → edit → register it in `.framework-customized` → rebuild the knowledge
  skills (`python framework/scripts/knowledge_skills.py`) — one commit.

## Tone & output

- Be concise. State what you changed and why; do not narrate every step.
- When uncertain about intent, ask one focused question; do not guess.
- Cite the spec AC ID or ADR ID in code review comments.
- Prefer minimal diffs. Do not refactor surrounding code unless the spec requires it.
- Never claim work is complete until it is verified against the spec's `definition_of_done`. Code you
  could not build or test (no shell, a command refused) is "not compiled, tests not run": say so and
  list the commands to run — never "complete" or "ready to commit".

## Skills — load procedures and knowledge on demand

- Skills live in `.claude/skills/<name>/SKILL.md` (Agent Skills format). Claude Code, GitHub Copilot and
  Cursor all read that folder and load a skill's body only when it applies.
- `sdlc-*` skills belong to the framework pack: don't edit them in place — a change goes through a
  framework version (or the `.framework-customized` exception). External skills are used only when the
  project approved them in `agent.md §12.16` (External skills). Skills add procedures; they never
  override these rules.
- Coding knowledge is per stack: the project's stacks are the `stack` field in `agent.md §12.2`. For a
  code change, load the matching `sdlc-stack-<stack>` skill, read its index, then **only the topic files
  the change touches** — always the security topics for code that handles input, auth, data or secrets.
  `sdlc-stack-agentic-ai` is always installed: load it for any change to LangGraph / LangChain / agent
  code. A change in a stack `stack` doesn't list: read only the parts of `framework/guidelines/<stack>.md`
  it needs, say so, and suggest adding the stack to §12.2 (the Dev Lead then runs setup (update) to
  install its knowledge skill).
- The knowledge skills are built from `framework/guidelines/` and `framework/patterns/`. A change to
  either is: edit → `python framework/scripts/knowledge_skills.py` → commit both together (G2 fails a
  PR whose knowledge skills are stale).

## Where things are

- `framework/agent.md` — base standards (§1–§11) + project settings (§12)
- `framework/CODE-CHECK.md` — the G2 review checklist
- `framework/spectral.yaml` — OpenAPI lint rules (opt in per `agent.md §12.5`)
- `framework/pipelines/*.yml` — the G1/G2/G3 stage templates, included by the project's root pipeline
  (`azure-pipelines.yml`, or the existing pipeline of a brownfield repo — `agent.md §12.9` Pipeline)
- `framework/CONTENT-MODEL.md` — what kind of file goes where, and how it loads
- `specs/E-####.md`, `specs/F-####.md`, `specs/US-####.md`, `specs/TS-####.md` — the specs
  (templates: `framework/specs/_TEMPLATE_*.md`)
- `docs/adr/` — architecture decisions (read before structural changes)
- `docs/api/openapi.yaml` — the canonical API contract
- `docs/integrations.md` — the catalog of upstream / downstream services (setup creates it empty) —
  fill it when a spec adds an integration
- `product-context.md` — domain glossary, personas, key flows
- `framework/agents/memory/_lessons/` — shared lessons every buddy reads
- `.claude/skills/` — the skills; the AI buddies (Ada, Aldo, Cody, Faye, Tess, Rex, Lex, Sam) are
  installed per person by setup
<!-- END SDLC-FRAMEWORK -->
