# Story Spec — `US-DRAFT-02`

> **Status: draft.** Written by Ada (sub-agent mode, for Lex) on 2026-12-02; refined 2026-12-02 (revision 2). Nothing approved, built, run, committed or synced.
> **Placeholder ID.** ADO is not configured; `US-DRAFT-02` is a placeholder, not a real ADO ID.
> **Markers.** `[PROPOSED DEFAULT, Qn: awaiting Tech Lead]` = follows Ada's recommended answer to open decision Qn (table in `F-DRAFT-01.md`). `[NEW FROM CODE, Nn: scope awaiting Tech Lead]` = added because the code revealed a gap the gap report did not list.

---

## id
- **level**: `story`
- **ado_id**: `US-DRAFT-02` (placeholder; no ADO item exists)
- **parent_feature**: `F-DRAFT-01`
- **type**: `bug`
- **owner**: `<unset>`
- **tech_lead**: `<unset>`
- **status**: `draft`
- **revision**: 2 (1 = initial draft)
- **gap**: C-2 (`docs/missing-features-gap-analysis.md`)
- **services**: transaction-service, account-service

---

## Phase 01

### summary
A client that retries a transfer, or a Kafka redelivery of `transaction.completed`, can move money twice. This Story makes the transfer request and the money-moving operations idempotent: the same logical request or event applies at most once, and a repeat returns or acknowledges the original outcome. Demo scope: a client-supplied idempotency key on transfer (required, Q3), and a duplicate check on the credit and deduct operations and on the credit listener. Retention windows and general balance concurrency control (I-7) are out of scope; concurrent duplicates of the same key are in scope.

### code_facts (verified by reading the source; nothing was run)
| # | Fact | Evidence |
|---|---|---|
| F1 | `TransferRequest` has no idempotency key field; it has sender, receiver, amount, description. | `transaction-service/.../dto/TransferRequest.java:17-27` |
| F2 | The transfer endpoint always answers 201 with the new transaction. | `TransactionController.java:24-29` |
| F3 | `referenceNumber` is a random UUID generated on the server per call, not a client key. | `TransactionService.java:62` |
| F4 | `transfer` debits first (Feign PUT `deduct`), then saves the row as PROCESSING, then sends `transaction.initiated`. The response status is therefore PROCESSING, not COMPLETED. | `TransactionService.java:43-80`, status at `:60` |
| F5 | `deduct` and `credit` REST endpoints take only the account number and an amount; they carry no transaction identifier, so a repeated call applies again. | `AccountController.java:57-72`; `AccountService.java:80-106` |
| F6 | The `transaction.completed` credit listener has no duplicate check. It ignores the `transactionId` that the event carries and calls `creditBalance`. | `AccountService.java:109-121`; event fields `TransactionCompletedEvent.java:14-18` |
| F7 | `transaction.completed` is published only from `completeTransaction`, which is reached once per PROCESSING transaction (a status guard blocks a second `fraud.check.clean`). A duplicate `transaction.completed` can therefore come only from Kafka redelivery, not from the producer. Whether redelivery happens in this deployment: unknown. | `TransactionService.java:199-212`, `:180-197`; `TransactionEventConsumer.java:86-98` |
| F8 | **Finding N-1.** `verifyOTP` never checks the transaction's status. For a transaction that is already COMPLETED the OTP key is gone (deleted at `:130`, or never created on the clean path), so `storedOtp == null`, and the code calls `compensateTransaction`, which credits the sender back although the receiver was already credited. Calling `/verify` twice, or once on a clean transaction, creates money. | `TransactionService.java:99-114`, `:135-162`; `TransactionController.java:48-56` |
| F9 | The compensation refund uses the same un-keyed `credit` call, so it also is not safe to repeat. | `TransactionService.java:141-143` |
| F10 | The sender is identified only by the `senderAccountNumber` field of the request body; there is no caller identity yet (auth story not built). | `TransferRequest.java:17-18` |
| F11 | No test exists in these services (no `src/test`), and no Kafka test library (`spring-kafka-test`, Testcontainers) is in any pom. | directory listing; grep of the poms |
| unknown | How long a key must be remembered (Phase 02). Whether Kafka redelivery occurs in practice. | |

### acceptance_criteria

Convention: a rejection AC asserts the response status **and** that no balance or row changed (one outcome, "rejected without effect"). "Same transfer" means same sender account, receiver account and amount; the description is ignored.

```
AC-1a
  GIVEN a transfer request carrying an idempotency key not seen before for that sender
  WHEN  the client submits it
  THEN  the response is 201 and carries the transaction id and reference number

AC-1b
  GIVEN a transfer request carrying an idempotency key not seen before for that sender
  WHEN  the client submits it
  THEN  the sender is debited exactly once and exactly one transaction row exists for the key

AC-2a
  GIVEN a transfer already created with idempotency key K by sender S
  WHEN  S submits the same transfer again with key K
  THEN  the response is 200 and carries the original transaction id, reference number and the transaction's current status
  [PROPOSED DEFAULT, Q3: awaiting Tech Lead — 200 on replay; 201 only on first creation]

AC-2b
  GIVEN a transfer already created with idempotency key K by sender S
  WHEN  S submits the same transfer again with key K
  THEN  S is not debited a second time and no second transaction row is created

AC-3
  GIVEN a transfer already created with idempotency key K by sender S
  WHEN  S submits key K with a different receiver or a different amount
  THEN  the response is 409 and no debit occurs

AC-4
  GIVEN a transfer already created with idempotency key K by sender S1
  WHEN  a different sender S2 submits a transfer with the same key K
  THEN  it is treated as a new, independent transfer (the key is scoped per sender)

AC-5  [PROPOSED DEFAULT, Q3: awaiting Tech Lead]
  GIVEN a transfer request whose idempotency key is absent or blank
  WHEN  the client submits it
  THEN  the response is 400 and no debit occurs

AC-6
  GIVEN two requests for the same new key K from the same sender submitted at the same time
  WHEN  both are processed
  THEN  the sender is debited exactly once, one transaction row exists, and both responses carry the same reference number

AC-7
  GIVEN a transaction.completed event for transaction T that account-service has already applied
  WHEN  the same event is delivered again
  THEN  the receiver's balance is not credited a second time

AC-8
  GIVEN a transaction.completed event for transaction T that account-service has already applied
  WHEN  the same event is delivered again
  THEN  the delivery is acknowledged as processed (no error, nothing sent to a dead-letter topic)

AC-9  [PROPOSED DEFAULT, Q3: awaiting Tech Lead — duplicate check keyed by transaction id]
  GIVEN a credit operation for transaction T and account A that has already been applied
  WHEN  the same credit operation is requested again
  THEN  A's balance is not changed a second time

AC-10  [PROPOSED DEFAULT, Q3: awaiting Tech Lead]
  GIVEN a deduct operation for transaction T and account A that has already been applied
  WHEN  the same deduct operation is requested again
  THEN  A's balance is not changed a second time

AC-11
  GIVEN two different transactions with different ids crediting the same account with the same amount
  WHEN  both are processed
  THEN  both credits are applied, once each

AC-12  [NEW FROM CODE, N-1: scope awaiting Tech Lead]
  GIVEN a transaction whose status is not PENDING_VERIFICATION (for example COMPLETED)
  WHEN  the verify-OTP endpoint is called for it
  THEN  the response is 409, the sender is not credited and the transaction is unchanged
```

### definition_of_done
```
[ ] Every AC above has a passing automated test (FP-11: code and tests ship in the same change)
[ ] A test submits the same transfer twice and asserts one debit, one transaction row and the same reference number
[ ] A test submits two identical transfers concurrently and asserts one debit
[ ] A test delivers the same transaction.completed event twice and asserts a single credit and no dead-letter record
[ ] A test submits the same key with a different payload and asserts 409 and no debit
[ ] A test calls verify-OTP on a COMPLETED transaction and asserts no refund (AC-12, if kept)
[ ] docs/api/openapi.yaml documents the idempotency key, the 200 replay, the 400 and 409 responses, and is lint-clean
[ ] Coverage on changed lines >= 80%
[ ] No new SAST finding of severity >= Medium
[ ] No new dependency added without an accepted ADR (a Kafka test library needs one: see the Feature's test-dependency note)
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

Intent-level prompts for Aldo (not design decisions): key lifetime; key format and maximum length; event arrives before the transaction row is committed; the credit and deduct operations need an identifier the REST calls do not carry today (F5), and a refund and a receiver credit of the same transaction must not collide; deduct and credit paths when the transaction is later reversed (US-DRAFT-03).

### security
`pending_design`

### dependencies
`pending_design`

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
    estimated_hours: 0.75
    actual_hours:
    started: 2026-12-02
    completed:
  - phase: requirements (refinement, revision 2)
    buddy: Ada
    estimated_hours: 0.75     # low confidence
    actual_hours:
    started: 2026-12-02
    completed:
```

## ado_sync_log
```
2026-12-02  NOT SYNCED — ADO is not configured (agent.md §12.1 ADO organization and ADO project are
            placeholders). Placeholder ID US-DRAFT-02. Sync pending until ADO exists. Status remains draft.
2026-12-02  Revision 2: still NOT SYNCED (ADO not configured). Status remains draft.
```

## spec_sync_log
```
2026-12-02  Rev 1: Initial draft by Ada from gap C-2.
2026-12-02  Rev 2: Refined by Ada (for Lex) against the source. 7 ACs -> 14 ACs (AC-1a ... AC-12).
            Old to new: old AC-1 -> AC-1a/1b; old AC-2 -> AC-2a/2b; old AC-3 -> AC-3; old AC-4 -> AC-5 (key
            required, Q3); old AC-5 -> AC-7/AC-8; old AC-6 -> AC-9/AC-10 (credit and deduct split); old AC-7 -> AC-11.
            New: AC-4 (key scoped per sender), AC-6 (concurrent duplicates), AC-12 (verify-OTP refund on a
            COMPLETED transaction, N-1). Added code_facts F1-F11, markers, 200-on-replay default. Phase 02
            fields remain pending_design. No status change.
```

## gap_analysis
- Resolved from the code: "same sender" = the `senderAccountNumber` in the request body, since no caller identity exists (F10). Scope of the key per sender is therefore AC-4. When the auth story lands, the scope should follow the authenticated caller.
- Resolved: the response status of a transfer is PROCESSING at creation (F4), so a replay returns the "current status", which may have moved on (AC-2a).
- Resolved: a duplicate `transaction.completed` cannot be produced by the service itself (F7); AC-7 and AC-8 protect against broker redelivery only.
- Contradiction with the gap report: the report treats a client retry and a redelivery as the double-credit paths. The code also shows a third path that creates money without any retry: calling verify-OTP on a completed transaction (F8, AC-12). Flagged for the Tech Lead; it may instead be handled in the OTP flow, but it is a money-moves-twice defect.
- Concurrent duplicates of one key are in AC-6. General balance races (I-7) stay out of scope.
- Size: touches two services. If Aldo finds it too large, split into transfer-key (transaction-service: AC-1 to AC-6, AC-12) and credit-dedup (account-service: AC-7 to AC-11).
- No Kafka test library exists in any pom (F11): the DoD tests for AC-7/AC-8 need a decision and, likely, an ADR (Feature-level note).

## Open questions
Superseded by the Open decisions table in `F-DRAFT-01.md` (Q3: key required, replay returns 200, credit duplicate check keyed by transaction id). Former OQ-1 and OQ-2 = Q3.
