# sdlc-write-release-note — reference: worked example (hotfix release `hotfix/oidc-state-mismatch`)

> Part of the `sdlc-write-release-note` skill. A hotfix release from trigger to deploy — read it when
> writing a hotfix release note or when unsure how concrete the Rollback section must be.

**Trigger.** A regression in US-1234 (SSO) is reported in prod: state-mismatch redirect strips the
`error` param. Severity high; rollback is acceptable but the fix is small.

**Spec.** A post-hoc spec is created for traceability: `US-1299` — `summary`, `acceptance_criteria` for
the corrected redirect, `edge_cases` covering the regression, `test_preview` referencing the new
integration test. The spec is approved in ~10 minutes.

**Branch + PR.** `hotfix/US-1299-oidc-state-mismatch` opened; G1 + G2 run as on any PR.

**G3.** Runs on merge to release branch:
- SAST (Opengrep): 0 new findings.
- OSS dep / licence (osv-scanner): 0 changes.
- OWASP ZAP: 0 new ≥ Medium.
- Container scan (grype): clean.
- Secret scan (gitleaks, G1): 0 findings.
- SBOM: generated (osv-scanner source; grype/Trivy image).

**Release note** (`docs/releases/2026-05-09-r2.md`)
```markdown
# Release 2026-05-09-r2 (hotfix)

- Pipeline run: <link>
- Built from: <commit-sha>

## Specs included
- US-1299 — Restore error code in /login redirect on state mismatch

## Behaviour changes
- /login?error=state_mismatch now correctly receives the param when OIDC callback fails state check

## Risk
- Low. Auth-error display path. Behind same feature flag as US-1234.

## Rollback
- Redeploy 2026-05-08-r1. No data migration.
- Estimated rollback time: < 5 minutes.

## Scan results
- SAST (Opengrep): 0 ≥Medium  · OSS (osv-scanner): 0 vulns / 0 licence  · ZAP: 0 ≥Medium
- Secret scan (gitleaks, G1): 0 findings
```

**Approvals.** QA approver signs after smoke test in `test`. Release Manager approves prod.

**Deploy.** Canary → 100% over 30 minutes. Rollback drill confirmed before traffic cutover.
