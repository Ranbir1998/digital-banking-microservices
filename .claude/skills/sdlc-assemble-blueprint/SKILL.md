---
name: sdlc-assemble-blueprint
description: >-
  Assembles the C4 architecture blueprint (docs/architecture/blueprint.md) from existing artifacts.
  Use at kick-off, for a major re-architecture or new service, before an architecture board, or when
  asked for one.
license: Proprietary — see framework/NOTICE.md
metadata:
  type: task
  buddies: "aldo"
  phase: "02"
  source: sdlc-pack
  version: "1.40.0"
---

# sdlc-assemble-blueprint — Architecture blueprint

> How Aldo assembles an **architecture blueprint**: a single, board-ready view of the whole solution,
> built by *composing* artifacts that already exist (C4 diagrams, ADRs, NFRs, integration + deployment)
> rather than inventing new ones. The blueprint is deliverable **D4** in the `sdlc-plan-architecture-deliverables` skill;
> individual Mermaid templates come from the `sdlc-draw-architecture-diagrams` skill; the five quality pillars come
> from the `sdlc-architecture-patterns` skill. Master is Markdown/Mermaid (`agent.md §10`); export to Word via the deliverables
> workflow.

## Rules that always apply

- Gather, don't invent: compose existing artifacts; a section with no source → say so and offer to create that artifact first.
- Nothing decorative, no placeholders: every node, row and reference is real (`ADR-NNNN`, `US-####`).
- The NFR matrix covers all five pillars, or says why one is out of scope.
- Every Mermaid block must render; at most 20 nodes per diagram (split larger ones).
- The blueprint is not an approval: `design_approved` stays the Tech Lead's decision.

## Workflow

Follow these steps in order; each ends with **NEXT**. "Load `<skill>`" = the Skill tool in Claude Code,
or open `.claude/skills/<skill>/SKILL.md` in Copilot / Cursor; skip a load already done for this task.

1. **Readiness.** Load `sdlc-prepare-deliverable` and run its "Order — before every deliverable" for
   the blueprint (inputs, an existing `docs/architecture/blueprint.md`, the effort estimate, a 2–4 line
   confirmation). Inputs = the artifacts each section of "Structure (the section skeleton)" composes.
   **NEXT:** step 2.
2. **Patterns.** Load `sdlc-architecture-patterns` — read its index for the five pillars (the NFR
   matrix), then only the pattern files the design applies.
   **NEXT:** step 3.
3. **Gather.** "How Aldo assembles it" 1, section by section (a missing artifact: its D-number in
   `sdlc-plan-architecture-deliverables`).
   **NEXT:** step 4.
4. **Compose and validate.** "How Aldo assembles it" 2–4 over "Structure (the section skeleton)",
   held to "Guardrails".
   **NEXT:** step 5 (a Word export is asked for: "How Aldo assembles it" 5 first).
5. **Hand over.** Show the blueprint and the gaps it names. After the user approves: load
   `sdlc-sync-artifacts` and follow it (commit + push); sub-agent: return the file path and the open
   questions instead.
   **NEXT:** done — end with a next-step suggestion to the user.

## What a blueprint is (and isn't)

- **Is:** the C4-model-driven solution overview — how the system is structured, why, and how it meets
  its non-functionals — readable standalone by someone who has never seen the code.
- **Isn't:** a dump of every diagram. It's a *curated composition* with a narrative. Detail lives in the
  ADRs and the Architecture Document (D3); the blueprint links to them.

Offer it at: project kick-off, a significant re-architecture, a new bounded context/service, or ahead
of an architecture-board / governance review.

## Structure (the section skeleton)

Master file: `docs/architecture/blueprint.md`. Sections:

1. **Context & drivers** — the problem, business drivers, constraints (`§12.6` key constraints), and the
   quality attributes that dominate (from §5 below). One paragraph + the C4 **Context** diagram.
2. **C4 model** — the three zoom levels, each a Mermaid diagram from the `sdlc-draw-architecture-diagrams` skill:
   - **Context** — the system, its users, and external systems.
   - **Container** — apps/services/datastores and how they talk.
   - **Component** — the internals of the container(s) that matter most (not all).
   Stop at Component unless a code-level view earns its keep; ≤ 20 nodes per diagram (split if larger).
3. **Reference architecture** — the target-state technical architecture (layers, patterns applied),
   cross-referencing the `sdlc-architecture-patterns` patterns used.
4. **Data architecture** — key entities (ER), ownership, flow, classification (ties to D5 + spec
   `data_model` + `security` data classification).
5. **Quality-attribute (NFR) matrix** — for each of the five pillars (the `sdlc-architecture-patterns` skill: reliability,
   security, cost-optimization, operational-excellence, performance-efficiency): the target, the design
   decision that meets it, and how it's verified. This is the spine — a blueprint with no NFR story is
   just diagrams.
6. **Integration & interfaces** — external/internal integrations, protocols, contracts (links D6/D12).
7. **Deployment & topology** — environments, runtime topology, network/security boundaries (D10 + `§12.9`).
8. **Security & threat-model summary** — trust boundaries + top STRIDE threats and mitigations (links D9).
9. **Key decisions (ADR index)** — a table of the ADRs that shaped this blueprint (id · decision · status),
   linking `docs/adr/`. The blueprint *summarises*; the ADRs hold the reasoning.
10. **Risks, assumptions & evolution** — architectural risks (link D13), explicit assumptions, and the
    intended evolution/roadmap (what's deliberately deferred).

## How Aldo assembles it

1. **Gather, don't invent.** Pull existing C4 diagrams, ADRs, NFRs, integration/deployment views, and
   spec fields. Only draft what's genuinely missing — and when a section has no source, say so and offer
   to create that underlying artifact first (e.g. "there's no threat model yet — draft D9 before §8?").
2. **Compose with a narrative.** Every section opens with a summary paragraph; diagrams illustrate the
   prose, they don't replace it. Cross-reference real IDs (ADR-NNNN, US-####), never placeholders.
3. **Validate.** Every Mermaid block must render (syntax-check per the `sdlc-draw-architecture-diagrams` quality
   rules); every ADR/spec reference must resolve; the NFR matrix must cover all five pillars or state
   why one is out of scope.
4. **Keep it current.** The blueprint is living — regenerate on a structural change; footer each master
   with `> Last updated: YYYY-MM-DD · Sources: <spec/ADR ids>`.
5. **Export on request** — to Word aligned to the architect's template via
   the `sdlc-plan-architecture-deliverables` skill (styling or placeholder mode). For a placeholder template,
   map the ten sections above to the template's `{{TOKENS}}`.

## Guardrails

- **No decorative content** — every node, row, and decision must correspond to something real
  (mirrors the diagram quality rules). No boxes "to fill the page".
- **Blueprint ≠ approval.** Producing the blueprint doesn't move a spec to `design_approved` — that's
  the human Design gate (Aldo/Tech Lead). The blueprint informs it.
- **Right altitude.** If the reader needs the code to understand it, it's too detailed; if they can't
  tell how a quality attribute is met, it's too shallow.
