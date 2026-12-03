# sdlc-implement-story — reference: Agentic architecture pre-flight

> Part of the `sdlc-implement-story` skill. Run before the first line of LangGraph / LangChain / agent
> code — whether or not `stack` in `agent.md §12.2` lists `agentic-ai`. Skip it when the change touches
> no agent code.

**Mandatory check — run before the first line of graph code:**

```
1. Does an ADR exist that defines the orchestration pattern?
   (Workflow / Dynamic / Collaborative — per the sdlc-stack-agentic-ai skill, §Orchestration Styles)
   ├─ YES → read it, code against it
   └─ NO  → STOP. Tell Aldo to draft one. Do not design the graph structure in code.

2. Does the ADR classify each agent?
   (Orchestrator / Super Agent / Utility Agent / Tool — per the sdlc-stack-agentic-ai skill, §Agent Types)
   ├─ YES → each classification maps to a separate subgraph or module
   └─ NO  → STOP. The ADR is incomplete — Aldo must add agent classification.

3. Anti-pattern gate — the design must NOT have:
   ├─ A single monolithic graph that owns routing, domain logic, and session state
   │  → Split: Orchestrator graph + Super Agent subgraphs + Utility Agent modules
   ├─ Domain reasoning in flat nodes (root-cause analysis, troubleshooting, ranking)
   │  → Move to Super Agent subgraphs that maintain domain context
   ├─ Utility functions instead of typed-I/O agents (plain async functions with no contract)
   │  → Convert to Utility Agents with Pydantic input/output, retries, error taxonomy
   ├─ Everything in one graph (a crash in one domain takes down unrelated domains)
   │  → Separate subgraphs per domain; Orchestrator routes between them
   └─ No reuse boundary (same logic re-invoked inside monolithic state)
     → Extract to reusable Utility Agents callable by multiple Super Agents
```

**If any anti-pattern is present in the spec's proposed architecture:**
1. Flag it to the user with the specific violation and the `sdlc-stack-agentic-ai` skill reference.
2. Suggest the structural fix (which agent type, which subgraph boundary).
3. Do NOT proceed to code until the decomposition is clean.

**File structure for agentic projects** (extends `agent.md §12.3`):
```
src/agents/
  orchestrator/          # Orchestrator graph — routing, guards, session management
    graph.py             # StateGraph definition (edges, conditions)
    state.py             # Orchestrator-level TypedDict state
  <domain>_agent/        # One Super Agent per domain (e.g. diagnostic_agent/, ranking_agent/)
    graph.py             # Subgraph — domain reasoning, sequences Utilities
    state.py             # Domain-specific state (extends or narrows orchestrator state)
    nodes.py             # Domain nodes — thin, delegate to Utilities
  utilities/             # Reusable Utility Agents (typed I/O, no domain logic)
    context_builder.py   # Utility: gather + assemble context
    evidence_assembler.py
    llm_caller.py        # Utility: wraps LLM with retry, fallback, Langfuse trace
  tools/                 # Pure tools (API wrappers, DB queries, file I/O)
config/agents/           # Workflow templates, prompts (YAML — per content externalization rules)
```

Each subgraph is independently testable. The Orchestrator imports subgraphs but never reaches
into their internal nodes. Utility Agents are imported by Super Agents, never by the Orchestrator
directly (unless for a cross-cutting concern like context gathering).
