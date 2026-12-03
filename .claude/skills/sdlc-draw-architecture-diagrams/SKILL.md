---
name: sdlc-draw-architecture-diagrams
description: >-
  Mermaid diagrams (ER, sequence, C4, reference, deployment, agent orchestration) and the Architecture
  Document. Use after the Phase 02 design fields, when an ADR changes boundaries, or when asked for a
  diagram.
license: Proprietary — see framework/NOTICE.md
metadata:
  type: task
  buddies: "aldo"
  phase: "02"
  source: sdlc-pack
  version: "1.40.0"
---

# sdlc-draw-architecture-diagrams — Mermaid diagrams and the Architecture Document

> Workflow for Aldo when generating architecture diagrams. User selects which
> diagram types they need; Aldo produces Mermaid code blocks inline in specs,
> ADRs, or `docs/architecture/`.

## Rules that always apply

- Mermaid only, self-contained (no external refs, no `click`), at most 20 nodes per diagram; validate the syntax before writing.
- Generate only the diagrams the user picked from the menu (an explicit request skips the menu).
- Every node and edge is a real component or interaction; names match the codebase and the spec.
- An existing diagram or document: read it in full, show what changes, update only after approval — never regenerate from scratch.
- Every standalone file gets a Revision History row per update (append-only) and the source / last-updated footer.
- Never edit the DOCX by hand: change the Markdown master and re-export.

## Workflow

Follow these steps in order; each ends with **NEXT**. "Load `<skill>`" = the Skill tool in Claude Code,
or open `.claude/skills/<skill>/SKILL.md` in Copilot / Cursor; skip a load already done for this task.

1. **Readiness.** Load `sdlc-prepare-deliverable` and run its "Order — before every deliverable" for
   the diagrams picked (inputs, an existing diagram or document, the effort estimate, a 2–4 line
   confirmation). None picked yet: offer the menu first ("When Aldo offers the menu").
   **NEXT:** step 2.
2. **Patterns.** Load `sdlc-architecture-patterns` — read its index, then only the pillars the picked
   diagrams touch. Agent orchestration: also `sdlc-stack-agentic-ai`, its orchestration topic.
   **NEXT:** step 3.
3. **Draw.** An existing file: "Updating existing diagrams and documents" first. Then each pick's
   template and generation rules ("Mermaid templates"), placed per "Placement rules".
   **NEXT:** step 4.
4. **Validate.** Check every diagram against "Quality rules for all diagrams" before you write it.
   **NEXT:** step 5 (a DOCX is asked for: "DOCX export" first, from the Markdown master).
5. **Hand over.** Show what changed. After the user approves: load `sdlc-sync-artifacts` and follow it
   for the files in "Artifact sync after diagram generation"; sub-agent: return the file path and the
   open questions instead. The spec's Phase 02 is complete: load `sdlc-hand-off`.
   **NEXT:** done — end with a next-step suggestion to the user.

## Goal

Give every spec and ADR a visual companion that reviewers can scan in seconds.
Diagrams are Mermaid — renderable in MkDocs, GitHub/ADO markdown, and any editor
with a Mermaid extension. No external tooling required.

## Diagram catalogue

Aldo offers the user a numbered menu. The user picks one or more; Aldo generates
only what was requested.

| # | Diagram type | Mermaid kind | Typical home | When to offer |
|---|---|---|---|---|
| 1 | **Data model (ER)** | `erDiagram` | Inline in the spec's `data_model` section | Spec has ≥ 2 entities with relationships |
| 2 | **API flow (sequence)** | `sequenceDiagram` | Inline in the spec's `api_contract` section | Spec has multi-step API interactions (auth + call + callback, multi-service flow, etc.) |
| 3 | **Component interaction (C4)** | `C4Component` or `flowchart` | Inline in the ADR body | ADR introduces or changes module boundaries |
| 4 | **Reference architecture** | `flowchart` with subgraphs | `docs/architecture/reference-architecture.md` | Project kick-off or major Feature-level redesign |
| 5 | **Deployment topology** | `flowchart` with subgraphs | `docs/architecture/deployment.md` | New service, infra change, or Rex asks for a deploy diagram |
| 6 | **Agent orchestration** | `flowchart` with subgraphs | `docs/architecture/agent-orchestration.md` | The design has agent code (LangGraph, LangChain, Semantic Kernel, etc.) |
| 7 | **Architecture Document** | all of the above (embedded) | `docs/architecture/architecture-document.md` | Project kick-off, milestone review, or stakeholder request for a consolidated architecture view |

### When Aldo offers the menu

- **During Phase 02 completion** — after filling data_model and api_contract,
  Aldo checks whether diagram triggers apply and says:

  > "I can generate architecture diagrams for this spec. Which do you need?"
  > 1. Data model (ER)
  > 2. API flow (sequence)
  > 3. Component interaction (C4)
  > 4. Reference architecture
  > 5. Deployment topology
  > 6. Agent orchestration
  > 7. Architecture Document (consolidated)
  >
  > "Pick numbers (e.g. 1,2) or 'skip'."

- **During ADR drafting** — Aldo offers diagram 3 (component interaction) if the
  ADR changes module boundaries.
- **On explicit request** — "Aldo, generate the deployment diagram" skips the
  menu.
- **Architecture Document** — Aldo offers option 7 when: the project has at
  least one accepted ADR and `agent.md §12` is filled, or the user explicitly
  asks for a consolidated architecture view.

### Placement rules

| Diagram | Placement |
|---|---|
| Data model ER | Appended to `### data_model` in the spec, inside a ```` ```mermaid ```` fence |
| API flow sequence | Appended to `### api_contract` in the spec |
| Component interaction | Inside the ADR body, after the "Decision" section |
| Reference architecture | Standalone file: `docs/architecture/reference-architecture.md` |
| Deployment topology | Standalone file: `docs/architecture/deployment.md` |
| Agent orchestration | Standalone file: `docs/architecture/agent-orchestration.md` |
| Architecture Document | Standalone file: `docs/architecture/architecture-document.md` (Markdown master) + optional DOCX export |

Standalone files get a `# Title` + context paragraph + the Mermaid block + a
"Last updated" footer with spec/ADR cross-reference.

## Mermaid templates

Each template is an asset file. Open only the one for the diagram you are generating, copy its
block, replace the example nodes with the project's real components, then apply the generation rules
listed here.

### 1. Data model (ER)

Template: [assets/data-model-er.md](assets/data-model-er.md) — read it when generating an ER diagram; copy its block, then apply the
generation rules.

**Generation rules:**
- One entity block per `data_model.entities` entry.
- Show PK, FK, nullability, constraints as field comments.
- Relationship cardinality from the spec's constraints and foreign keys.
- Keep field order: PK first, then FKs, then data fields, then timestamps.

### 2. API flow (sequence)

Template: [assets/api-flow-sequence.md](assets/api-flow-sequence.md) — read it when generating a sequence diagram; copy its block, then apply the
generation rules.

**Generation rules:**
- One participant per service/component in the `api_contract` + `dependencies`.
- Number interactions (`autonumber`).
- Show auth validation as a self-call on the gateway.
- Error paths: add `alt/else` blocks for each `edge_case` that involves a multi-step failure.
- Keep the happy path first, then append error alternatives.

### 3. Component interaction (C4-style)

Template: [assets/component-interaction-c4.md](assets/component-interaction-c4.md) — read it when generating a component interaction diagram; copy its block, then apply the
generation rules.

**Generation rules:**
- Group by system boundary, external, and data stores.
- Label each node with name + technology in italics.
- Use subgraphs for logical grouping (per the ADR's module boundaries).
- Arrow labels: protocol or communication style (REST, async, gRPC).
- Data stores use cylinder `[("...")]` or queue `[["..."]]` shapes.

### 4. Reference architecture

Template: [assets/reference-architecture.md](assets/reference-architecture.md) — read it when generating the reference architecture; copy its block, then apply the
generation rules.

**Generation rules:**
- Draw from `product-context.md` (vision, tech stack) + `agent.md §12` (project config).
- One subgraph per architectural tier: clients, gateway, services, data, horizontal.
- Replace placeholder service names with actual project services.
- Dotted lines for observability/cross-cutting concerns.
- This is a living diagram — update when major Features land.

### 5. Deployment topology

Template: [assets/deployment-topology.md](assets/deployment-topology.md) — read it when generating a deployment topology; copy its block, then apply the
generation rules.

**Generation rules:**
- Subgraphs match the actual Azure/AWS/GCP resource hierarchy.
- Show replicas, managed services, and networking boundaries.
- Include Key Vault / Secrets Manager and observability.
- Label connections: protocol, port, or purpose where non-obvious.
- Rex (DevOps buddy) references this diagram for pipeline design.

### 6. Agent orchestration

Template: [assets/agent-orchestration.md](assets/agent-orchestration.md) — read it when generating an agent orchestration diagram; copy its block, then apply the
generation rules.

**Generation rules:**
- Map from the project's agent architecture (LangGraph graph, Semantic Kernel
  planner, etc.).
- Show agent nodes, tool/skill connections, and state management.
- Use `product-context.md` for the specific LLM provider and vector DB.
- Highlight the orchestration pattern: router, supervisor, hierarchical, or
  sequential.
- Only offered when the design has LangGraph / LangChain / agent code (or `agent.md §12.2` `stack`
  lists `agentic-ai`).

### 7. Architecture Document

The Architecture Document is a **consolidated, stakeholder-ready** document that
pulls together all architecture decisions, diagrams, and rationale into a single
deliverable. It lives as a Markdown master and can be exported to DOCX.

**Markdown master location:** `docs/architecture/architecture-document.md`

#### Template

Template: [assets/architecture-document.md](assets/architecture-document.md) — read it when creating or
updating the Architecture Document; copy it to the Markdown master location above and fill it per the
generation rules below. Sections: 1 Executive Summary · 2 Reference Architecture · 3 Deployment & Network
Architecture · 4 Security Posture · 5 Integration Points · 6 ADR References · 7 Tech Stack Rationale · Revision History.

#### Generation rules

1. **Sources to read** (in order):
   - `product-context.md` — project vision, personas, glossary, key flows
   - `framework/agent.md §12` — tech stack, infra, security, deployment config
   - `docs/adr/*.md` — all accepted ADRs
   - `docs/architecture/*.md` — any existing diagrams (items 1–6)
   - Approved specs — for integration points, data models, API contracts

2. **Assembly workflow:**
   - Start from the template ([assets/architecture-document.md](assets/architecture-document.md)).
   - Replace every `{placeholder}` with project-specific content drawn from the
     sources listed above.
   - Embed existing diagrams inline (copy the Mermaid blocks from items 1–6
     rather than duplicating them — if the diagram file exists, reference it; if
     it doesn't exist yet, generate it fresh).
   - For sections where no source data exists yet, write: *"To be completed when
     [source] is available."* — never leave a raw placeholder in a committed file.
   - Remove the `%% Replace this placeholder` comments when inserting real diagrams.

3. **Living document rules:**
   - The Architecture Document is updated whenever a new ADR is accepted, a major
     Feature spec reaches `design_approved`, or infrastructure changes land.
   - When updating, Aldo shows the diff for each changed section — never silently
     overwrites.
   - The `Last updated` date and `Source specs` list in the frontmatter are always
     refreshed.

4. **Quality gates:**
   - Every section must have at least a summary paragraph — tables alone are not
     enough.
   - Every Mermaid diagram must render (Aldo validates syntax before writing).
   - Cross-references to ADRs and specs must use actual IDs, not placeholders.
   - The document must be reviewable standalone — a reader who has never seen the
     codebase should understand the architecture from this document alone.

#### DOCX export

The Markdown master is the source of truth. DOCX is a derived format for
stakeholders who need Word documents (governance reviews, client deliverables).

**Export command (pandoc):**

```bash
pandoc docs/architecture/architecture-document.md \
  -o docs/architecture/architecture-document.docx \
  --from markdown \
  --to docx \
  --toc \
  --toc-depth=2 \
  --metadata title="Architecture Document" \
  --resource-path=docs/architecture
```

**With Mermaid diagram rendering** (requires `mermaid-filter` or `mermaid-cli`):

```bash
# Option A: mermaid-filter (npm install -g mermaid-filter)
pandoc docs/architecture/architecture-document.md \
  -o docs/architecture/architecture-document.docx \
  --from markdown \
  --to docx \
  --toc \
  --toc-depth=2 \
  --filter mermaid-filter \
  --metadata title="Architecture Document" \
  --resource-path=docs/architecture

# Option B: pre-render diagrams with mermaid-cli then convert
# (npm install -g @mermaid-js/mermaid-cli)
mmdc -i docs/architecture/architecture-document.md \
     -o docs/architecture/architecture-document-rendered.md \
     -e png
pandoc docs/architecture/architecture-document-rendered.md \
  -o docs/architecture/architecture-document.docx \
  --from markdown \
  --to docx \
  --toc \
  --toc-depth=2 \
  --metadata title="Architecture Document" \
  --resource-path=docs/architecture
```

**Notes:**
- If pandoc or mermaid-filter is not installed, Aldo tells the user the install
  commands (`pip install pandoc` / `npm install -g mermaid-filter`) and offers to
  run them.
- Without mermaid-filter, diagrams appear as code blocks in the DOCX — still
  readable, but not rendered as images.
- The DOCX is **never** edited directly. All changes go through the Markdown
  master, then re-export.
- Commit both `.md` and `.docx` so reviewers can access either format.

## Quality rules for all diagrams

1. **Self-contained** — every diagram must render without external references.
   No `click` callbacks, no external CSS classes.
2. **Consistent naming** — node names match the codebase: service names from
   `agent.md §12`, entity names from the spec's `data_model`.
3. **Not decorative** — every node and edge must correspond to a real component
   or interaction. No placeholder boxes to "fill the diagram".
4. **Size limit** — max 20 nodes per diagram. If the architecture is larger,
   split into multiple focused diagrams (e.g. one per bounded context).
5. **Validate syntax** — Aldo verifies the Mermaid block renders by checking
   syntax rules (matching brackets, valid relationship operators, no unsupported
   keywords).
6. **Cross-reference** — standalone diagrams in `docs/architecture/` include a
   footer: `> Source: specs/US-####.md | ADR-NNNN | Last updated: YYYY-MM-DD`

## Updating existing diagrams and documents

> **Mandatory: check before creating.** Per the `sdlc-prepare-deliverable` skill (Existing artifact
> check), Aldo MUST read any existing artifact before producing output. Never
> regenerate from scratch — always review and update incrementally.

When a subsequent spec or ADR changes the architecture:

1. Aldo reads the existing artifact from its location **in full**.
2. Reviews each section against current inputs (new spec, updated ADR, changed §12).
3. Identifies what's changed, what's still accurate, and what's newly needed.
4. Shows the user a summary: "I'm updating the reference architecture — adding
   the Notification Service. Here's what changes and what stays."
5. Updates only after user approval.
6. Adds a new row to the **Revision History** table (date, author, what changed and why).
7. Appends to the diagram's/document's footer with the new spec/ADR reference.
8. Updates the `Last updated` date in the frontmatter.

## Artifact sync after diagram generation

After generating or updating diagrams and the user approves, offer to commit and push:

- `specs/<level>-####.md` — if diagrams were inlined in the spec
- `docs/architecture/*.md` — standalone diagram files (including `architecture-document.md`)
- `docs/architecture/architecture-document.docx` — if DOCX export was generated
- `docs/adr/####-*.md` — if a C4 diagram was added to an ADR

Follow the `sdlc-sync-artifacts` skill (Artifact sync). Diagrams are a visual companion the whole
team needs — don't leave them local.
