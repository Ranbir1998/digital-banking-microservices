# Architecture Patterns Library

> Reference patterns for Aldo (Architect Buddy) and the team, organised by the five pillars
> of the [Microsoft Azure Well-Architected Framework](https://learn.microsoft.com/en-us/azure/well-architected/).
> Each pattern includes context, trade-offs, when to use / when NOT to use, and a worked example.
>
> Aldo reads these before drafting ADRs or completing Phase 02 fields. Patterns
> ground architectural decisions in proven solutions — not first-principles reasoning.
> These files are the **source** of the `sdlc-architecture-patterns` knowledge skill in
> `.claude/skills/` (one reference file per pattern section) — Aldo reads its index, then only the
> patterns the decision needs. `framework/scripts/knowledge_skills.py` builds it from the project's
> copy of these files (setup uses the same generator), so a project-only change is: edit the file →
> run `python framework/scripts/knowledge_skills.py` → commit both together, and register the file in
> `.framework-customized`. No setup re-run; G2 fails a PR whose knowledge skills are stale. A version
> update backs the file up to `.framework-backup/` and installs the new version: merge the change
> back, run the rebuild, commit.

---

## How Aldo uses this library

1. **Before drafting an ADR**: scan relevant pattern files for an existing solution.
   If one fits, the ADR becomes "adopt pattern X because..." — not "invent solution Y."
2. **During Phase 02 completion**: use patterns to inform `data_model`, `api_contract`,
   `edge_cases`, and `security` field content.
3. **Cross-project pattern check**: when `agent.md §12.8` references shared components,
   check whether the pattern here matches what's already deployed elsewhere.

---

## Pattern Index — by WAF Pillar

| File | WAF Pillar | Key patterns |
|------|-----------|-------------|
| [`reliability.md`](reliability.md) | Reliability | Circuit breaker, retry with backoff, bulkhead, timeout, fallback, health checks, idempotency keys |
| [`security.md`](security.md) | Security | Auth placement, token lifecycle (BFF for browsers), zero-trust / mTLS, data classification, secrets management, audit trail, credential & password storage, cryptography & key management |
| [`cost-optimization.md`](cost-optimization.md) | Cost Optimization | Caching strategies, connection pool management, rate limiting |
| [`operational-excellence.md`](operational-excellence.md) | Operational Excellence | Shared error model, API versioning, database migrations, API gateway, event-driven architecture, webhooks |
| [`performance-efficiency.md`](performance-efficiency.md) | Performance Efficiency | Cursor-based pagination, bulk operations, async messaging, backend-for-frontend (BFF) |

> **Why WAF pillars?** The previous organisation grouped by technical domain (API, data, integration).
> The WAF-pillar structure matches the trade-off language architects already use when justifying
> decisions — "we chose this for reliability" or "this improves cost efficiency." Each file maps
> directly to a Microsoft reference page, giving the team an external anchor for deeper reading.

---

## Pattern format

Every pattern follows this structure:

```markdown
## <Pattern Name>

### Context & forces
When this pattern applies. What forces push you toward it.

### Decision
The pattern itself — concrete, implementable.

### Trade-offs
| Pro | Con |
|-----|-----|
| ... | ... |

### When to use
- Bullet list of signals that this pattern fits.

### When NOT to use
- Bullet list of signals that this pattern is wrong.

### Worked example
Concrete code or config showing the pattern applied.

### Related ADR template
Pre-filled ADR skeleton if the team adopts this pattern.
```

---

## Adding new patterns

1. Add the pattern to the relevant WAF-pillar file (or create a new one if none fits).
2. Follow the format above.
3. Update this index.
4. A **new pillar file** also needs an entry in `PATTERN_SOURCES` in
   `framework/scripts/knowledge_skills.py` (and in `FRAMEWORK_FILES` in `setup-project.py`), or it is
   left out of the `sdlc-architecture-patterns` skill.
5. If the pattern is adopted project-wide, create an ADR referencing it.

Patterns are framework-level (shared across projects). Project-specific architectural
decisions live in `docs/adr/` within the project repo.
