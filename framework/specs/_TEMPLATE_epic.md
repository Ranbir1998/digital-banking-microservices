# Epic Spec — `E-####`

> Strategic intent for a body of work spanning multiple Features.
> Owners: Product + Architect. **No Phase 02 elaboration** — Epics carry intent, not design.
> Status lifecycle: `draft → approved → archived`.

---

## id
- **level**: `epic`
- **ado_id**: `E-####` (must match file name and the ADO Epic work-item ID)
- **owner**: `<product-handle>`
- **architect**: `<architect-handle>`
- **status**: `draft` | `approved` | `archived`
- **child_features**: list of `F-####` references (filled in as Features are scoped under the Epic)

## summary
One paragraph in plain language. What this Epic delivers, who it serves, and the high-level outcome.
Avoid implementation detail.

> **Scoping rule.** The Epic must be scoped around a **business capability or user outcome**,
> not a technical layer. If the summary reads like an architecture-diagram layer ("Front-end
> modernization", "API layer build-out", "Database migration"), restructure around the business
> capability those layers serve. Ask: *could a non-engineer understand this Epic's scope
> without knowing the tech stack?* If no, the scope is wrong. See
> [`_TEMPLATE.md § Decomposition philosophy`](_TEMPLATE.md#decomposition-philosophy).

## business_outcome
The measurable change in the business this Epic must produce. State it as an outcome, not an output.

```
- Reduce credential support tickets by 60% within 6 months of rollout.
- Bring corporate-account customers onto a single sign-in path consistent with policy ratified Q1.
```

## in_scope
What this Epic explicitly delivers.

```
- Corporate IdP (OIDC) sign-in across web and mobile entry points.
- Migration of existing email/password users with active corporate accounts.
- Audit + logout flows aligned to the IdP.
```

## out_of_scope
What this Epic does **not** deliver, even though adjacent. Prevents scope creep.

```
- Consumer (non-corporate) social sign-in providers — separate Epic.
- Multi-factor enforcement policy changes — owned by Security.
- Customer-record reconciliation in legacy CRM — owned by Data Platform.
```

## success_metrics
Quantifiable, with baseline + target + measurement window.

| Metric | Baseline | Target | Window | Source |
|---|---|---|---|---|
| Credential-reset support tickets / week | `<n>` | `−60%` | 6 months post-launch | Helpdesk system |
| Median sign-in latency (p50) | `<ms>` | `≤ <ms>` | 3 months post-launch | Auth telemetry |

## key_flows
The 1–4 user-visible flows this Epic enables. Detailed in `product-context.md`; listed here for
traceability.

```
- SSO sign-in (covered by F-1100)
- Account migration on first SSO use (covered by F-1100)
- Forced re-auth on revocation (covered by F-1102)
```

## dependencies (epic-level)
- Predecessor Epics: `<E-####>`
- Cross-org dependencies: `<team / system>`
- Policy / compliance gates: `<e.g., Security ratification of OIDC use>`

## ado_sync_log
Append-only. Each entry: date · what changed in ADO · who triggered.

```
2026-05-08  Initial spec approved; ADO Epic E-1000 updated with summary, business_outcome, success_metrics.
            Synced via ADO MCP (update the work item: wit_work_item_write · update).
```

## spec_sync_log
Append-only. Each entry records a correction discovered after `approved`.

```
2026-05-15  Removed legacy CRM reconciliation from in_scope (now owned by Data Platform Epic E-1300).
```

---

## Anti-patterns (reject at review)
- **Epic scoped by technical layer** (`Front-End Epic`, `Back-End Epic`, `Integration Epic`,
  `Database Migration Epic`). Stakeholder test: could a non-engineer understand the scope? If
  not, the Epic is tech-layer scoped — restructure around a business capability.
- `business_outcome` written as outputs ("Build SSO") instead of outcomes ("Reduce tickets by 60%").
- `success_metrics` without a baseline or measurement window.
- `out_of_scope` empty — every Epic has explicit non-goals.
- Writing ACs in an Epic spec — those belong in child Story specs.
- Listing `data_model`, `api_contract`, `edge_cases` — those are Story-level concerns.
