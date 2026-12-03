# product-context.md

> Project-specific. Loaded into AI context alongside `agent.md §12`.
> Captures the **what & why** of this product so AI doesn't have to infer it.
> Replace placeholders. Keep it short — link out for depth.

---

## Product Vision
One paragraph. What this product does, who it's for, what it makes possible that wasn't before.
Avoid marketing language; write it so a new engineer can recite it back in their own words.

## Personas
| Persona | Role / context | What they need from us |
|---|---|---|
| `<name>` | `<role>` | `<core need>` |
| `<name>` | `<role>` | `<core need>` |

## Domain Glossary
Define every term that has a non-obvious meaning in this product. Add entries as new terms appear.

| Term | Meaning | Notes |
|---|---|---|
| `<term>` | `<one-line definition>` | `<gotchas, synonyms, anti-synonyms>` |

## Key Flows
The 3–7 user-visible flows that define this product. For each, link the spec(s) that govern it.

1. **`<flow name>`** — `<one line>`. Specs: `US-####`, `US-####`.
2. **`<flow name>`** — `<one line>`. Specs: `US-####`.

## Non-Goals
What this product explicitly does **not** do. Helps AI and humans avoid scope creep.

- `<thing we don't do, and why>`
- `<thing we don't do, and why>`

## External Systems
Upstream/downstream services this product depends on or is depended on by.
Detailed contracts live in `docs/integrations.md`; this section is the at-a-glance map.

| System | Direction | Contract location | Owner |
|---|---|---|---|
| `<name>` | upstream / downstream | `docs/api/openapi.yaml#<path>` or external | `<team>` |

## Codebase Patterns
The 3–7 architectural patterns the AI must reuse when generating code in this project. Each
entry names the pattern, points to a canonical example in this repo, and (where applicable)
links the ADR that ratified it. Implements proposal slide 10 — *existing codebase patterns* in
the AI product-context bundle.

| Pattern | Canonical example | ADR | When to use |
|---|---|---|---|
| `<e.g. Circuit breaker for Payments API>` | `<path/to/example>` | `docs/adr/NNNN-*.md` | `<one line>` |
| `<e.g. Cache-aside for product catalogue>` | `<path/to/example>` | `docs/adr/NNNN-*.md` | `<one line>` |
| `<e.g. Event-driven for order fulfilment>` | `<path/to/example>` | `docs/adr/NNNN-*.md` | `<one line>` |

## Cross-project Components
Components and shared libraries this project either consumes from, or publishes to, the
org-wide registry. The authoritative list lives in `agent.md §12.8`; this section is the
human-readable summary that loads into AI context. Implements proposal slide 10 —
*cross-project component registry*.

| Component | We consume / publish | Source repo | Version | Notes |
|---|---|---|---|---|
| `<name>` | consume | `<repo>` | `^<x.y>` | `<one line>` |
| `<name>` | publish | this repo | `<x.y>` | `<one line>` |

> Before introducing a new abstraction, check this section and `agent.md §12.8` first. The
> AI's cross-project pattern check (G2 — see the `sdlc-review-code` skill, step 4) blocks PRs that
> reinvent a component already listed here.
