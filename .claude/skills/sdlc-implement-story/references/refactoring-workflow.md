# sdlc-implement-story — reference: Refactoring workflow

> Part of the `sdlc-implement-story` skill. Read it before any refactor — the workflow for each of the
> three flavours, how to detect a structural refactor, and the dead-code cleanup that goes in the same PR.

## The three flavours

Refactoring is a named capability of this skill (proposal slide 12). It comes in three flavours;
each has a defined workflow.

1. **Spec-directed refactor** — an AC of the current spec explicitly directs the refactor.
   *Workflow.* Treat exactly like any other implementation AC: same `test_preview` mapping, same
   done criteria, same coverage threshold. The spec already approved the change.

2. **Structural refactor** — changes module boundaries, public abstractions, layering rules,
   cross-cutting patterns (logging, error handling, auth), or anything captured in an existing
   ADR.
   *Workflow.* **Stop. Author or update the ADR first** (`docs/adr/NNNN-*.md`), get it accepted,
   then add an AC to the spec that references the ADR, then implement. Phase 02 owns this step,
   not Phase 03.
   *Detect it — stop if the work involves:* new top-level directories under `src/` (e.g.
   `src/orchestrator/`); changing module boundaries (moving classes across packages); splitting one
   class / module into several; a new architectural tier or layer; replacing a graph / pipeline
   topology with a different structure; moving cross-cutting logic (auth, logging, error handling)
   elsewhere. Then tell the user: *"This is a structural refactor — it needs a Task spec (TS-####) and
   an accepted ADR before I implement it."* By default Aldo writes them; asked to, draft the ADR with
   the `sdlc-write-adr` skill (and the Task spec with `sdlc-draft-spec`) and offer Aldo the review —
   the code still waits until the ADR is `accepted` and the Task approved. **Don't proceed just because
   the user says "just do it"**: the spec and the ADR protect the team from unreviewed architecture
   changes (*"I can implement this cleanly once the ADR is accepted. Without it, the next reviewer will
   flag it and we'll do the work twice."*).

3. **Local refactor for clarity** — rename, extract function, simplify control flow, with no
   behaviour change and no contract change. Stays inside the file or module the current AC is
   already touching.
   *Workflow.* Allowed inside the current PR. Add a brief note in the PR description ("local
   refactor: extracted X for readability — no behaviour change") so reviewers can scope-check.

If during a refactor (any flavour) implementation reveals that the spec was wrong or incomplete,
trigger the **Spec Sync Rule** (in `SKILL.md`) — append a `spec_sync_log` entry, update the spec, re-run
review on the affected sections.

**Dead-code cleanup is mandatory in the same PR as the refactor.** When a refactor (any flavour)
replaces, moves, or restructures modules, Cody MUST:

1. **Scan for orphaned files** — search the codebase for imports/references to the old module
   paths. If nothing references them (except themselves), they are dead code.
2. **Delete orphaned files in the same PR** — do not leave old implementations alongside new
   ones. The PR description lists what was removed and why ("replaced by `orchestrator/graph.py`;
   no remaining imports").
3. **Verify tests still pass** — after deletion, all existing tests must pass. If a test imports
   from a deleted module, update the import to the new location or delete the test if it's no
   longer relevant (and document why in the PR).
4. **Update any ADR or diagram that describes the old structure** — if the refactor changes the
   architecture that an ADR documents, flag it: either update the ADR body in the same PR, or
   create a follow-up task for Aldo to supersede the ADR. The PR cannot merge with an ADR that
   contradicts the code it merges alongside.

**Out-of-scope refactors remain forbidden.** Anything that touches code unrelated to the current
spec, or expands the diff beyond the AC, must move to its own spec and PR.
