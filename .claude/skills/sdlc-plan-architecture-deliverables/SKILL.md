---
name: sdlc-plan-architecture-deliverables
description: >-
  The 13 architecture deliverables by journey stage, and the .docx export to the Word template. Use when
  choosing what to produce for a design review, kick-off or architecture board, or a Word export.
license: Proprietary — see framework/NOTICE.md
metadata:
  type: task
  buddies: "aldo"
  phase: "02"
  source: sdlc-pack
  version: "1.40.0"
---

# sdlc-plan-architecture-deliverables — Aldo's OOTB architecture deliverables

> The catalog of **architecture deliverables Aldo can propose out of the box** — plus how to export any
> of them to a **Word document aligned to a template the architect/designer provides**. Aldo offers the
> right deliverable at the right moment (per `_BUDDY_BASE.md` Priority 0 · one at a time · with a
> one-line "why"), not a wall of options. Diagram *templates* live in the `sdlc-draw-architecture-diagrams` skill;
> the composed blueprint lives in the `sdlc-assemble-blueprint` skill; this skill is the **catalog +
> Word-export workflow**.

**Source of truth stays Markdown/Mermaid** (`agent.md §10`). Word (`.docx`) is a **derived deliverable**
for stakeholders who need it — generated on demand, never hand-edited (all changes go through the
Markdown master, then re-export). Deliverable masters live under `docs/architecture/`; exports under
`docs/architecture/deliverables/` (committing the `.docx` is a project choice).

## Rules that always apply

- Offer deliverables one at a time, by journey stage, each with a one-line "why" — never a wall of options.
- Check for an existing deliverable first and update it; never regenerate from scratch (`sdlc-prepare-deliverable`).
- The Markdown/Mermaid master is the source of truth; never hand-edit the `.docx` — change the master and re-export.
- List the template's tokens and the mapping you'll use, and ask before generating a Word file.
- A template was requested but a tool is missing → give the install command; never silently produce an unstyled file.

## Workflow

Follow these steps in order; each ends with **NEXT**. "Load `<skill>`" = the Skill tool in Claude Code,
or open `.claude/skills/<skill>/SKILL.md` in Copilot / Cursor; skip a load already done for this task.

1. **Readiness.** Load `sdlc-prepare-deliverable` and run its "Order — before every deliverable" for
   the deliverable picked from "The catalog" (inputs = its Source column, an existing master in
   `docs/architecture/`, the effort estimate, a 2–4 line confirmation). None picked yet: offer one.
   **NEXT:** step 2.
2. **Patterns.** Load `sdlc-architecture-patterns` — read its index, then only the pillars the
   deliverable touches (D8: all five; D9: security).
   **NEXT:** step 3.
3. **Master.** A row that names a skill (D1 `sdlc-write-adr`; D2, D3, D7, D10
   `sdlc-draw-architecture-diagrams`; D4 `sdlc-assemble-blueprint`): load it, follow its Workflow, then
   come back here. Otherwise write or update the Markdown master under `docs/architecture/`.
   **NEXT:** step 4 (no Word export asked for: step 5).
4. **Word export.** "Word export aligned to a provided template": the `§12.6 word_template`, the
   mechanism its shape selects, then "Conventions & guardrails".
   **NEXT:** step 5.
5. **Hand over.** Show the master and any `.docx`. After the user approves: load `sdlc-sync-artifacts`
   and follow it (commit + push); sub-agent: return the file path and the open questions instead.
   **NEXT:** done — end with a next-step suggestion to the user.

## The catalog (what Aldo proposes)

| # | Deliverable | What it is | When Aldo offers it | Audience | Source | Word? |
|---|---|---|---|---|---|---|
| D1 | **ADR** | One structural decision, with context/options/consequences | A decision isn't covered by an existing ADR | Architects, Tech Leads | decision + `sdlc-architecture-patterns` (write it with `sdlc-write-adr`) | ✓ |
| D2 | **C4 diagrams** (Context→Container→Component) | The system at three zoom levels | Kick-off; module boundaries change | Mixed / stakeholders | `sdlc-draw-architecture-diagrams` | ✓ (in blueprint/doc) |
| D3 | **Architecture Document** | Consolidated stakeholder doc (exec summary, ref arch, decisions, security, deployment) | Kick-off, major Feature, governance review | Stakeholders, clients | all artifacts | ✓ |
| D4 | **Architecture Blueprint** | The composed C4-model solution blueprint (see the `sdlc-assemble-blueprint` skill) | New solution / significant re-architecture | Architecture board | `sdlc-assemble-blueprint` | ✓ |
| D5 | **Data model + data dictionary** | ER diagram + entity/field definitions | New/changed persistent data | Devs, DBAs | spec `data_model` | ✓ |
| D6 | **API contract + interface catalogue** | OpenAPI + a human-readable interface list | New/changed endpoints or integrations | Consumers, integrators | `docs/api/openapi.yaml` | ✓ |
| D7 | **Sequence / flow diagrams** | Runtime interactions for a key flow | Complex or cross-service flow | Devs, reviewers | spec + `sdlc-draw-architecture-diagrams` | ✓ |
| D8 | **NFR / quality-attribute matrix** | Non-functional requirements + how the design meets each (perf, scale, availability, security, cost) | Kick-off; NFRs unclear or unmet | Architects, QA, stakeholders | `sdlc-architecture-patterns` (5 pillars) + spec | ✓ |
| D9 | **Threat model / security posture** | STRIDE-style threats + mitigations, trust boundaries | Security-sensitive change; before design approval | Security, architects | `sdlc-architecture-patterns` (security) + spec `security` | ✓ |
| D10 | **Deployment & topology** | Environments, network/security boundaries, runtime topology | Deployment design; infra change | DevOps, architects | `sdlc-draw-architecture-diagrams` + `§12.9` | ✓ |
| D11 | **Tech-stack decision matrix** | Options × criteria (fit, cost, risk, team skill) → chosen stack | Stack/vendor selection | Architects, leadership | ADRs + `sdlc-architecture-patterns` | ✓ |
| D12 | **Integration map** | Systems, protocols, data flows, ownership | Integration-heavy work | Integrators, architects | `docs/integrations.md` | ✓ |
| D13 | **Architecture risk register** | Architectural risks, likelihood/impact, mitigation, owner | Ongoing; surfaced at review | Architects, leadership | review + memory | ✓ |

Aldo proposes deliverables **by journey stage** (see Aldo's journey map): design draft → D5/D6/D7;
review-ready → D3/D4/D8/D9; kick-off / board → D3/D4/D11. A deliverable outside Aldo's domain (a
sprint or quality report) → name the owner (Sam/Tess) and hand off, per the `sdlc-generate-report` skill.

## Word export aligned to a provided template

The architect or designer supplies **their** Word template (corporate styling and/or a fixed section
skeleton). Point the project at it once in `agent.md §12.6` (`word_template`); Aldo uses it for every
Word export. Two mechanisms, auto-selected by the template's shape — reference implementation:
`framework/scripts/docgen/word-from-template.py`.

**1 · Styling template** (the `.docx` supplies Word styles: fonts, heading styles, headers/footers).
Aldo generates the Markdown master, then applies the template's styles via pandoc `--reference-doc`:

```bash
python framework/scripts/docgen/word-from-template.py \
  --template "<§12.6 word_template>" \
  --markdown docs/architecture/architecture-document.md \
  --out docs/architecture/deliverables/architecture-document.docx
# (wraps pandoc --reference-doc; add mermaid-filter for rendered diagrams — see the sdlc-draw-architecture-diagrams skill)
```

**2 · Placeholder / section template** (the `.docx` is the exact corporate skeleton with `{{TOKENS}}`).
Aldo maps framework content to the tokens and fills them, preserving the template's structure/styles:

```bash
python framework/scripts/docgen/word-from-template.py \
  --template "<§12.6 word_template>" \
  --values docs/architecture/deliverables/values.json \
  --out docs/architecture/deliverables/architecture-document.docx
```

`values.json` maps each `{{TOKEN}}` in the template to text Aldo assembles from the specs/ADRs/diagrams
(e.g. `{"PROJECT_NAME": "...", "EXEC_SUMMARY": "...", "KEY_DECISIONS": "...", "NFRS": "..."}`). Run-split
tokens are handled. Aldo lists the template's tokens first, shows the mapping it will use, and asks
before generating.

**Conventions & guardrails:**
- The **Markdown master is the source of truth**; the `.docx` is derived and never hand-edited — change
  the master and re-export. This does not violate `agent.md §10` (which forbids binary *diagram* formats
  as source — the Word file is a generated deliverable, not the source).
- If `§12.6 word_template` is unset, Aldo asks for the template path (or exports a plain styled `.docx`
  and notes the org template wasn't provided).
- Tools are optional and checked at use: `python-docx` for placeholder fill, `pandoc` (+ optional
  `mermaid-filter`) for styling. If missing, Aldo gives the install command and offers to run it — it
  never silently produces an unstyled file when a template was requested.
- Where the AI client provides a first-class DOCX capability (e.g. a `docx` skill), Aldo may use it in
  place of the reference script — same inputs (template + content), same source-of-truth rule.
