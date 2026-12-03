# Feature Spec — `F-####`

> Cluster of related Stories sharing a contract, integration boundary, or cross-cutting concern.
> Owners: Tech Lead + Architect. Goes through **both review gates** (Phase 01 + Phase 02).
> Status lifecycle: `draft → requirements_approved → design_approved → implemented → archived`.

---

## id
- **level**: `feature`
- **ado_id**: `F-####` (must match file name and the ADO Feature work-item ID)
- **parent_epic**: `E-####` (required)
- **tech_lead**: `<handle>`
- **architect**: `<handle>`
- **status**: `draft` | `requirements_approved` | `design_approved` | `implemented` | `archived`
- **child_stories**: list of `US-####` references

---

## Phase 01 — Required at Requirements approval

### summary
Plain-language description of what this Feature coordinates and why a Feature-level spec exists
(rather than just letting the child Stories stand alone).

> **Vertical-slice rule.** A Feature groups Stories that together deliver a **user-visible flow
> or capability slice**. It should cut vertically through the stack (UI + API + data +
> integration) for its specific flow — not horizontally across one technical layer. If every
> child Story lives in the same codebase layer and shares no user journey, the Feature is
> likely a tech-layer grouping and should be restructured. See
> [`_TEMPLATE.md § Decomposition philosophy`](_TEMPLATE.md#decomposition-philosophy).

### user_journey
The end-to-end flow this Feature delivers — narrative, not tickets. Identifies the seams between
child Stories.

```
1. User clicks "Sign in with SSO" on the login screen        (US-1234 covers this)
2. User authenticates against the corporate IdP              (external)
3. User is redirected back; session is established           (US-1234)
4. First-time SSO user is offered account migration          (US-1235)
5. Returning user lands on their last-known destination      (US-1234)
```

### child_stories
List with one-line scope each. Updated as Stories are scoped.

| Story | Title | Scope |
|---|---|---|
| `US-1234` | SSO sign-in | OIDC callback, session issue, error redirects |
| `US-1235` | Account migration on first SSO use | Match by email; merge or create; audit trail |
| `US-1236` | Forced re-auth on revocation | Revoke session everywhere on IdP signal |

### definition_of_done (feature-level)
Testable, applies to the Feature as a whole.

```
[ ] All child stories design_approved or merged
[ ] Cross-story integration tests passing
[ ] Feature flag rollout strategy documented in §12.9
[ ] Release-note section drafted
[ ] Telemetry dashboards live for the success_metrics
```

---

## Phase 02 — Required at Design approval

### shared_security_posture
Posture inherited by all child Stories. Stories may extend; they cannot weaken.

```
auth: OIDC (PKCE)
data_classification: confidential
pii: [email, full_name, idp_subject]
threat_notes: state mismatch (CSRF), open redirect, token replay, post-revocation session reuse
compliance: <e.g., GDPR Art.32, SOC2 CC6.1 — adoption depends on §12 compliance regime>
```

### shared_data_model_intent
High-level entities introduced or touched by this Feature. Detailed schemas live in child Story
specs.

```
- OidcSession   — owned by US-1234
- IdpAccountLink — owned by US-1235
- AuditEvent (extension) — touched by US-1234, US-1235, US-1236
```

### shared_api_intent
Endpoints introduced or modified, at intent level. Full OpenAPI delta lives in child Story specs
or `docs/api/openapi.yaml`.

```
- GET  /auth/oidc/start           (US-1234)
- GET  /auth/oidc/callback        (US-1234)
- POST /auth/migrate              (US-1235)
- POST /auth/revoke               (US-1236)
```

### feature_level_adrs
ADRs that apply to the Feature as a whole, not to any single Story.

```
- 0010-auth-oidc.md           — already accepted; chose OIDC over SAML
- 0044-session-storage.md     — to be authored in Phase 02; Redis with 24h TTL
```

### dependencies (feature-level)
- Predecessor Features: `<F-####>`
- Upstream services: corporate IdP (OIDC discovery endpoint)
- Libraries to adopt at the Feature level: `oidc-client ^3.0`
- Feature flags: `auth.sso_v2` (rollout flag covering all child Stories)

### test_strategy (feature-level)
How the Feature is verified end-to-end across its child Stories.

```
- E2E user journey test in e2e/sso-journey.spec.ts covering all four flow steps
- Cross-story integration test for migration handover (US-1234 → US-1235)
- Load test against the OIDC callback at projected peak (JMeter — perf/sso.jmx)
```

---

## ado_sync_log
Append-only. Each entry: date · what changed in ADO · who triggered.

```
2026-05-08  requirements_approved — ACs (parent-level) and DoD synced to ADO Feature F-1100.
2026-05-12  design_approved — shared_data_model_intent, shared_api_intent, feature_level_adrs synced.
            child_stories listed as ADO predecessor links.
```

## spec_sync_log
Append-only. Records corrections after either approval gate.

```
2026-05-14  shared_security_posture: added "post-revocation session reuse" to threat_notes after
            US-1236 review surfaced this gap.
```

---

## Anti-patterns (reject at review)
- **Feature scoped by technical layer** (e.g., "API endpoints for auth", "React components for
  auth", "Database schema for auth"). A correct Feature ("Identity Modernization") has child
  Stories that span layers but share a user journey.
- Putting Story-level ACs into a Feature spec.
- Listing only one child Story — if there's only one, it's a Story, not a Feature.
- `shared_security_posture` weaker than the parent Epic's policy gates.
- `shared_api_intent` defined at endpoint level without identifying which child Story owns it.
- Skipping the Phase 02 design_approved gate by declaring "no new ADRs" without checking for
  feature-level integration concerns.
