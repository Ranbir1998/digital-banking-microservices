# Story Spec — `US-DRAFT-01`

> **Status: draft.** Written by Ada (sub-agent mode, for Lex) on 2026-12-02; refined 2026-12-02 (revision 2). Nothing approved, built, run, committed or synced.
> **Placeholder ID.** ADO is not configured; `US-DRAFT-01` is a placeholder, not a real ADO ID.
> **Markers.** `[PROPOSED DEFAULT, Qn: awaiting Tech Lead]` = an AC that follows Ada's recommended answer to open decision Qn (table in `F-DRAFT-01.md`); the Tech Lead accepts or flips it. `[NEW FROM CODE, Nn: scope awaiting Tech Lead]` = an AC added because reading the code revealed a gap the gap report did not list.

---

## id
- **level**: `story`
- **ado_id**: `US-DRAFT-01` (placeholder; no ADO item exists)
- **parent_feature**: `F-DRAFT-01`
- **type**: `bug` (existing behaviour lacks a control; tracked as a Story, see Q10)
- **owner**: `<unset>`
- **tech_lead**: `<unset>`
- **status**: `draft`
- **revision**: 2 (1 = initial draft)
- **gap**: C-1 (`docs/missing-features-gap-analysis.md`)
- **service**: payment-service

---

## Phase 01

### summary
The payment webhook currently accepts any POST and marks the payment COMPLETED. The Razorpay webhook secret is configured but never used. This Story makes payment-service accept a webhook only when its signature, checked against the configured secret, is valid, so a forged callback cannot complete or fail a payment. It also makes a repeated valid webhook harmless. Demo scope: signature check, safe rejection, replay safety. Amount cross-checking and reconciliation are out of scope.

### code_facts (verified by reading the source; nothing was run)
| # | Fact | Evidence |
|---|---|---|
| F1 | The webhook endpoint takes the body as a parsed `Map` and reads no header, so no signature can be checked as written. | `payment-service/.../controller/PaymentController.java:34-40` |
| F2 | `razorpay.webhook-secret` is defined but no Java file reads it. | `payment-service/src/main/resources/application.yml:29`; grep for `webhook-secret`, `webhookSecret`, `X-Razorpay` finds only the yml |
| F3 | A replayed `payment.captured` is **not** guarded: there is no status check before the payment is set COMPLETED, saved and `payment.completed` is sent again. | `PaymentService.java:96-117` |
| F4 | `payment.failed` is not guarded either: it overwrites COMPLETED with FAILED and publishes `payment.failed`. | `PaymentService.java:127-146` |
| F5 | Every error in the handlers (unknown order id, malformed payload, Kafka error) is caught and only logged, so the endpoint answers 200 "Webhook processed" regardless. | `PaymentService.java:122-124`, `:150-152`; `PaymentController.java:39` |
| F6 | An event type other than `payment.captured` / `payment.failed` is ignored with 200. | `PaymentService.java:84-94` |
| F7 | `${RAZORPAY_WEBHOOK_SECRET}` has no default. Because nothing reads the property, a missing variable does not stop startup today. (Inference from how Spring resolves placeholders on access; not run.) | `application.yml:29`, F2 |
| F8 | `payment.completed` is consumed only by notification-service (alert). No account is credited from it, so a forged completion today produces a false COMPLETED status and a false "PAYMENT SUCCESSFUL" alert, not a balance change. | grep `payment.completed` in `*.java`: `PaymentService.java:37` and `NotificationService.java:118` only |
| F9 | The API gateway routes all of `/api/v1/payments/**`, webhook included, through a rate limiter (5/s, burst 10). | `api-gateway/src/main/resources/application.yml:33-41` |
| F10 | There is no `src/test` folder in payment-service: no existing test. | directory listing |
| unknown | Which header carries the signature and how the raw body is made available to the check: Phase 02. Whether the Razorpay SDK already in the pom offers the verification helper: not verified. Where the real secret comes from at runtime: unknown. | |

### acceptance_criteria

Convention (all Stories in this Feature): a rejection AC asserts the response status **and** that no stored state or event changed. These are one outcome, "rejected without effect".

```
AC-1a
  GIVEN a payment in status CREATED with a known provider order id
  WHEN  the webhook endpoint receives a payment.captured event whose signature is valid for the raw request body
  THEN  the response is 200

AC-1b
  GIVEN a payment in status CREATED with a known provider order id
  WHEN  the webhook endpoint receives a payment.captured event whose signature is valid for the raw request body
  THEN  the payment status becomes COMPLETED

AC-1c
  GIVEN a payment in status CREATED with a known provider order id
  WHEN  the webhook endpoint receives a payment.captured event whose signature is valid for the raw request body
  THEN  exactly one payment.completed event is published

AC-2
  GIVEN a payment in status CREATED
  WHEN  the webhook endpoint receives a payment.captured event with no signature header
  THEN  the response is 401, the payment status is unchanged and no event is published

AC-3
  GIVEN a payment in status CREATED
  WHEN  the webhook endpoint receives a payment.captured event whose signature does not match the raw request body
  THEN  the response is 401, the payment status is unchanged and no event is published

AC-4
  GIVEN a payment.captured request body that was altered after it was signed
  WHEN  the webhook endpoint receives it with the original signature
  THEN  the response is 401, the payment status is unchanged and no event is published

AC-5
  GIVEN a payment in status CREATED
  WHEN  the webhook endpoint receives a payment.failed event with no signature or an invalid signature
  THEN  the response is 401, the payment status is unchanged and no event is published
  (the check applies to every event type, not only payment.captured)

AC-6
  GIVEN a request body that is not valid JSON, signed with the correct secret
  WHEN  the webhook endpoint receives it
  THEN  the response is 400 and no payment status changes

AC-7
  GIVEN a webhook rejected for a missing, wrong or tampered signature
  WHEN  the rejection is logged
  THEN  the log entry states the rejection reason and the client address, and contains neither the webhook secret nor the signature value

AC-8  [PROPOSED DEFAULT, Q1: awaiting Tech Lead]
  GIVEN the webhook secret is absent or blank in configuration
  WHEN  payment-service starts
  THEN  startup fails with a message that names the missing setting and does not print any secret value

AC-9  [PROPOSED DEFAULT, Q2: awaiting Tech Lead]
  GIVEN a payment already in status COMPLETED
  WHEN  the webhook endpoint receives a payment.captured event with a valid signature for the same payment
  THEN  the response is 200 and no second payment.completed event is published

AC-10  [NEW FROM CODE, N-3: scope awaiting Tech Lead]
  GIVEN a payment already in status COMPLETED
  WHEN  the webhook endpoint receives a payment.failed event with a valid signature for the same order
  THEN  the payment status remains COMPLETED and no payment.failed event is published

AC-11  [PROPOSED DEFAULT, Q2: awaiting Tech Lead]
  GIVEN a valid signature and an order id that matches no payment
  WHEN  the webhook endpoint receives the event
  THEN  the response is 200 and no payment status changes and no event is published

AC-12  [PROPOSED DEFAULT, Q2: awaiting Tech Lead]
  GIVEN a valid signature and an event type the service does not handle
  WHEN  the webhook endpoint receives the event
  THEN  the response is 200 and no payment status changes and no event is published
```

### definition_of_done
```
[ ] Every AC above has a passing automated test (FP-11: code and tests ship in the same change)
[ ] A test posts a webhook with no signature, a wrong signature and a tampered body and asserts the payment is unchanged and no event is published
[ ] A test posts the same valid payment.captured twice and asserts one payment.completed event in total
[ ] A test starts the service with the secret absent and with it blank and asserts startup fails
[ ] The webhook secret is read from configuration, never hard-coded, and never logged (FP-05)
[ ] Signature comparison is constant-time
[ ] docs/api/openapi.yaml documents the webhook operation, its signature header and the 401 and 400 responses, and is lint-clean
[ ] Coverage on changed lines >= 80%
[ ] No new SAST finding of severity >= Medium
[ ] No new dependency added without an accepted ADR (a test library counts: see the Feature's test-dependency note)
[ ] ADO sync-back performed at each status transition (pending: ADO not configured)
```

---

## Phase 02

### data_model
`pending_design`

### api_contract
`pending_design`

### edge_cases
`pending_design`

Intent-level prompts for Aldo (not design decisions): concurrent delivery of the same valid event (two webhooks at once); signature computed over the raw bytes versus the re-serialised map (F1); response code Razorpay retries on versus acknowledges; a captured amount that differs from the payment amount; clock or replay-window rules (none required by default).

### security
`pending_design`

### dependencies
`pending_design`

Note for Aldo: the gateway rate limiter (F9) and the auth story (`requirement-auth-identity.md`) must not require a user token on the webhook path; the provider cannot send one. Coordinate with that spec.

### architecture_diagrams
`pending_design`

### ux
`n/a — no UI`

### test_preview
`pending_design`

---

## effort_tracking
```yaml
effort_tracking:
  - phase: requirements
    buddy: Ada
    estimated_hours: 0.5
    actual_hours:
    started: 2026-12-02
    completed:
  - phase: requirements (refinement, revision 2)
    buddy: Ada
    estimated_hours: 0.5      # low confidence; first refinement pass on this project
    actual_hours:
    started: 2026-12-02
    completed:
```

## ado_sync_log
```
2026-12-02  NOT SYNCED — ADO is not configured (agent.md §12.1 ADO organization and ADO project are
            placeholders). Placeholder ID US-DRAFT-01. Sync pending until ADO exists. Status remains draft.
2026-12-02  Revision 2: still NOT SYNCED (ADO not configured). Status remains draft.
```

## spec_sync_log
```
2026-12-02  Rev 1: Initial draft by Ada from gap C-1.
2026-12-02  Rev 2: Refined by Ada (for Lex) against the source. 6 ACs -> 14 ACs (AC-1a/1b/1c ... AC-12).
            Old to new: old AC-1 -> AC-1a/1b/1c; old AC-2 -> AC-2; old AC-3 -> AC-3; old AC-4 -> AC-4;
            old AC-5 -> AC-7; old AC-6 (two-way) -> AC-8 following default Q1 (fail startup).
            New: AC-5 (payment.failed also checked), AC-6 (malformed body), AC-9, AC-11, AC-12 (replay and no-op
            events return 200, Q2), AC-10 (COMPLETED not overwritten by a later failed event, N-3).
            Added code_facts F1-F10, markers, DoD tests for replay and startup. Phase 02 fields remain pending_design.
            No status change.
```

## gap_analysis
- Replay: resolved from the code. A replayed valid `payment.captured` is NOT guarded today (F3); AC-9 and DoD cover it.
- Contradiction with the gap report and the Feature summary: a COMPLETED payment does not credit any account (F8). The harm of a forgery today is a false status and a false alert, not a balance change. The signature control is still required (it is the precondition of the auth story AC-7), but the Feature summary "money moves" wording over-states this path.
- AC-8 (startup failure) replaces the old two-way AC-6 and is now atomic and testable; it depends on Q1.
- The secret value comes from `${RAZORPAY_WEBHOOK_SECRET}` (`application.yml:29`); where the real value is injected is unknown.
- No `docs/integrations.md` row exists for Razorpay; add at Phase 02.
- Auth story AC-7 and OQ-10 (`requirement-auth-identity.md`) assume this protection; this Story satisfies that assumption. Cross-check overlap before design.

## Open questions
Superseded by the Open decisions table in `F-DRAFT-01.md` (Q1: startup behaviour; Q2: response to valid no-op events). Former OQ-1 = Q1, OQ-2 = Q2.
