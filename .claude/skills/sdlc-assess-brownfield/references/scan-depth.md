# sdlc-assess-brownfield — reference: Scan depth

> Part of the `sdlc-assess-brownfield` skill. Read it at kick-off (Phase 0A), when Lex sets the scan
> depth.

## Scan depth — deep is the default

**In brownfield mode the default is a DEEP scan.** A structure-only scan never builds a real
map of how the system works, which is exactly the context Cody needs at build time. Lex sets
the depth at kick-off and **records it in `agent.md §12.10`** so downstream buddies know how
much to trust "no similar code found".

> "I can scan at two depths:
> 1. **Deep scan (default)** — reads key source files: routes, models, tests, error handling,
>    module boundaries. Slower (~10 min), produces file-level findings and the codebase map.
> 2. **Structure scan** — folder structure, config files, READMEs, CI definitions only.
>    Fast (~2 min), enough to fill §12 and detect major gaps — but **not enough to build a
>    reliable codebase map.** Only choose this for a quick first pass; the map stays partial.
>
> I'll go deep unless you tell me otherwise."

Lex can override to structure depth for a fast first pass, but the codebase map (Layer 1) and
per-feature context (Layer 2) assume a deep scan was run on the in-scope areas.

### What each depth covers

| Area | Structure scan | Deep scan (adds) |
|---|---|---|
| Config files | package.json, requirements.txt, *.csproj, Dockerfile | settings.py, .env.example, appsettings.json |
| Folder layout | src/, tests/, docs/, CI yamls | Individual route/controller files |
| Dependencies | Top-level deps from manifest | Version pinning, vulnerability surface |
| Architecture | README, existing ADR docs, docker-compose | Entry points, dependency injection, module boundaries |
| Tests | Test folder structure, framework detection | Test files: coverage patterns, assertion quality |
| CI/CD | Pipeline definitions | Stage details, gate presence, deploy targets |
