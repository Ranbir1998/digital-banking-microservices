# sdlc-describe-pr — reference: worked example (AC-3 of US-1234, "SSO IdP error handling")

> Part of the `sdlc-describe-pr` skill. The commit message and PR description for one AC end to end —
> read it when you want to see a filled description, including a spec-sync entry.

**Commit**
```
feat(auth): US-1234 handle IdP error on OIDC callback

Maps IdP error param and OidcCallbackError to /login?error=<code> per AC-3 / EC-1.

Refs: ADO/US-1234, ADR-0010
```

**PR description** (excerpt)
```markdown
## Acceptance criteria delivered
- [x] AC-3 — IdP error → /login?error=<code>, localized
- [x] EC-1 — state mismatch → 303 to /login?error=state_mismatch + audit log

## test_preview mapping
| AC / EC | Test ID                  | Layer       | Tool      |
|---------|--------------------------|-------------|-----------|
| AC-3    | US-1234.AC-3              | Integration | Pytest    |
| EC-1    | US-1234.EC-1              | Integration | Pytest    |

## Risk + rollback
Auth path; behind feature flag `auth.sso_v2`. Rollback: disable flag.

## Spec sync
- 2026-05-09  EC-1 originally said "400" — corrected to 303 redirect to keep UX consistent.
```

The PR is now ready for G1 (test gen on commit) → G2 (deterministic checks — lint, types, spec-alignment — on PR) → G3 (security on merge).
