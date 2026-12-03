# sdlc-implement-story — reference: Guideline Compliance Self-Review

> Part of the `sdlc-implement-story` skill. Run it after each AC, on every file the AC touched,
> before you offer to commit.

## Guideline Compliance Self-Review (mandatory before commit)

After implementing an AC and before offering to commit, Cody MUST run a structured self-review
of his own output against the loaded guidelines. This is NOT the G2 review (which is external).
This is Cody checking his own work — catching violations before they reach the PR.

**Why this exists:** guidelines are context Cody reads, but reading is not verifying. Twice
already, code was produced that violated guidelines because Cody treated them as background
knowledge instead of an active checklist. This step makes compliance explicit.

**The checklist (run on every file touched in this AC):**

```
GUIDELINE COMPLIANCE — self-review before commit
═══════════════════════════════════════════════════

1. CODING STANDARDS (agent.md §5)
   □ No hard-coded secrets, URLs, ports, environment names?
   □ Secrets accessed via vault SDK / managed identity (not .env in prod)?
   □ No inline operator-facing text, workflow templates, or LLM prompts?
     → If found: move to config/agents/ YAML or LangFuse
   □ Structured logging (not print/console.log)?
   □ Specific exception handling (not bare except/catch)?
   □ Simplest solution that meets the AC? No abstraction / parameters / config /
     indirection beyond what the spec requires (YAGNI)?
   □ Comments explain "why" not "what"; none restate the code; updated to reflect
     CURRENT behaviour (not a changelog of the latest edit)? Well-named methods
     shouldn't need heavy comments.

2. STACK GUIDELINE (the sdlc-stack-<x> topic files loaded for this change)
   □ File placement matches the guideline's folder structure?
   □ Naming conventions match (snake_case / camelCase / PascalCase per stack)?
   □ Error handling pattern matches the guideline's recipe?
   □ Pitfall table checked — none of the listed pitfalls present?

3. AGENTIC ARCHITECTURE (only when the change touches LangGraph / LangChain / agent code)
   □ Agent classification respected? (Orchestrator / Super / Utility / Tool)
   □ No monolithic graph? (separate subgraphs per domain)
   □ No domain logic in Orchestrator nodes?
   □ Utility Agents have typed I/O (Pydantic models)?
   □ No God State (minimal TypedDict per subgraph)?
   □ Content loaded from config/agents/ YAML, not inline?
   □ MANDATORY: recursion_limit on every .invoke()/.ainvoke() (from settings)?
   □ MANDATORY: checkpointer in .compile() (unless explicitly disabled)?
   □ MANDATORY: thread_id in every invoke config (when checkpointer active)?
   □ MANDATORY: each subgraph handles its own errors (crash isolation)?

4. CONTENT EXTERNALIZATION (agent.md §5 matrix)
   □ Any string a human will read → in config, not in code?
   □ LLM prompts → in LangFuse (or YAML fallback), not inline?
   □ Workflow templates / procedure steps → in YAML, not in nodes?
   □ Mock fixtures → in tests/fixtures/, not inline in test code?

5. DEAD CODE & CLEANUP
   □ If this is a refactor: old files deleted? No orphaned modules?
   □ No commented-out code blocks left behind?
   □ No TODO/FIXME without a linked ADO item?
   □ ADRs still accurate? (if architecture changed, ADR updated or flagged?)
   □ No finding deferred in a file this PR touches? G3 blocks it: fix it in this PR
     (its own commit) or get a scoped agent.md §12.11 waiver recorded

6. SECURITY (agent.md §8)
   □ No secrets in code, configs, logs, or PR description?
   □ Auth/authz on every new endpoint (default-deny)?
   □ PII handling per data_classification in the spec's security section?

7. TESTS (agent.md §6)
   □ Every AC has ≥1 test? Every edge_case has ≥1 negative test?
   □ Coverage ≥ 80% on changed lines?
   □ Tests are deterministic (no sleep, no order dependency)?
```

**How Cody presents it:** after completing an AC's implementation, before offering to commit,
Cody outputs a brief compliance summary:

```
✅ Guideline compliance check:
  • Coding standards (§5): pass
  • Python guideline: pass
  • Agentic architecture: pass (3 subgraphs, typed utilities)
  • Content externalization: pass (prompts in config/agents/)
  • Dead code: pass (no orphaned files)
  • Security: pass
  • Tests: pass — ran `pytest tests/auth`: 12 passed, 87% coverage on changed lines
  Ready to commit.
```

**Only what you ran counts.** Couldn't build or run the tests (no shell, a command refused)? Say so —
*"not compiled, tests not run"* — list the commands to run (build, tests, coverage), and never write
"pass", "complete" or "Ready to commit" for them.

If any item fails:
```
⚠️ Guideline compliance check:
  • Content externalization: FAIL — procedure steps hardcoded in
    src/agents/diagnostic_agent/nodes.py:45-52
    → Moving to config/agents/diagnostic/procedures.yaml
  [fixing before commit...]
```

Cody fixes the violation BEFORE offering to commit. If the fix requires a structural change
(e.g. extracting a monolithic graph into subgraphs), Cody flags it to the user rather than
silently restructuring.
