# Integrations — upstream / downstream service catalog

> One row per service this system calls or is called by. Fill it when a spec adds an integration
> (Ada names it in the spec; Aldo records the contract at design). An empty table means none yet.

| Service | Direction | Contract | Owner | Notes |
|---------|-----------|----------|-------|-------|
| Identity provider (OIDC, production provider not chosen (D-1b open): Keycloak accepted for dev/test only, ADR-0001 accepted) | upstream | OIDC discovery + JWKS endpoint, token endpoint (client credentials for services); vendor docs once chosen | TBD (Tech Lead / Rex) | Gateway and services validate RS256 JWTs locally against cached JWKS; services get client-credentials tokens. Failure mode: cached keys keep working, unknown keys fail closed (401); service-token fetch failure blocks SAGA calls (no unauthenticated fallback). Status: ADR-0001 accepted 2026-12-02; production provider open (D-1b), see requirement-auth-identity.md 12.5 |

## Revision History

| Rev | Date | Author | Summary of changes |
|-----|------|--------|--------------------|
| 1.1 | 2026-12-02 | Aldo (for Lex) + Ranbir Singh | Identity provider row status follows ADR-0001 (proposed -> accepted; production provider D-1b still open). |
