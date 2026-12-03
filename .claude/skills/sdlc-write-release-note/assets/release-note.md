<!-- Asset of the sdlc-write-release-note skill — release-note template. Copy everything below this line to docs/releases/<yyyy-mm-dd>-<rev>.md and fill it. -->

# Release <yyyy-mm-dd>-<rev>

- Pipeline run: <link>
- Built from: <commit-sha>
- Target environments: dev (auto) → test (QA approver) → prod (Release Mgr approver)

## Specs included
- US-1234 — Add SSO login (link to spec)
- US-1240 — Idempotency keys for /v1/refunds (link to spec)

## Behaviour changes
- /auth/oidc/callback now exists; /login accepts ?error= param
- /v1/refunds accepts Idempotency-Key header (required)

## Risk
- Auth path; behind feature flag `auth.sso_v2`. Default off.

## Rollback
- Disable flag `auth.sso_v2`. No DB migration; safe to redeploy previous build.
- For /v1/refunds: header is optional during canary; flip to required only after 24h soak.

## Scan results
- SAST: 0 new ≥Medium
- OSS dep: 0 vulns ≥High; 0 license violations
- OWASP ZAP: 0 ≥Medium
- Secret scan (gitleaks, G1): 0 findings
- SBOM: <link to the SBOM artifact of this build (G3-Static)>
