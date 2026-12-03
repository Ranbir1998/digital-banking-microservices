# Story Spec — `US-DRAFT-04`

> **Status: draft.** Written by Ada (sub-agent mode, for Lex) on 2026-12-02; refined 2026-12-02 (revision 2). Nothing approved, built, run, committed or synced.
> **Placeholder ID.** ADO is not configured; `US-DRAFT-04` is a placeholder, not a real ADO ID.
> **Markers.** `[PROPOSED DEFAULT, Qn: awaiting Tech Lead]` = follows Ada's recommended answer to open decision Qn (table in `F-DRAFT-01.md`). `[NEW FROM CODE, Nn: scope awaiting Tech Lead]` = added because the code revealed a gap the gap report did not list.

---

## id
- **level**: `story`
- **ado_id**: `US-DRAFT-04` (placeholder; no ADO item exists)
- **parent_feature**: `F-DRAFT-01`
- **type**: `bug`
- **owner**: `<unset>`
- **tech_lead**: `<unset>`
- **status**: `draft`
- **revision**: 2 (1 = initial draft)
- **gap**: C-7 (`docs/missing-features-gap-analysis.md`)
- **services**: transaction-service, account-service

---

## Phase 01

### summary
A transfer is currently accepted with the sender and receiver the same account, and the receiver is not checked for existence or status before the sender is debited. A missing, closed or blocked receiver is not rejected, and the credit that follows is then applied to a blocked or closed account or silently dropped for a missing one. This Story makes the transfer reject invalid requests with a defined error before any money moves, and makes the account-service money operations refuse bad input. Demo scope: same-account, amount sanity, receiver existence and status, sender existence and status, insufficient funds, and a consistent error body on the transfer endpoint. Currency stays out of scope (Q8).

### code_facts (verified by reading the source; nothing was run)
| # | Fact | Evidence |
|---|---|---|
| F1 | `transfer()` performs no check before the debit: same account, receiver existence and receiver status are unchecked. The only call before the row is saved is `deductBalance`. | `transaction-service/.../TransactionService.java:43-53` |
| F2 | **Sender status and funds are already checked, in account-service:** the debit rejects a sender that is not ACTIVE and one whose balance is below the amount, before changing the balance. A balance exactly equal to the amount is allowed (rejects only when balance < amount). Both throw a plain `RuntimeException`. | `account-service/.../AccountService.java:80-96`, check at `:85-91` |
| F3 | There is no `@ControllerAdvice` or `@ExceptionHandler` anywhere in the repo, so those `RuntimeException`s surface as the framework default error (500), seen by the transaction-service caller as a failed Feign call and returned as a generic error. No error code is defined by the code today. Account-not-found is also a plain `RuntimeException`. | grep for `ControllerAdvice` / `ExceptionHandler` returns nothing; `AccountService.java:150-154` |
| F4 | **Amount at the transfer endpoint is already validated:** `TransferRequest` has `@NotNull` and `@Positive` on `amount`, and the controller uses `@Valid`. A missing, zero or negative amount is therefore rejected with Spring's default 400 body. (Inferred from the annotations; not run.) | `TransferRequest.java:23-25`; `TransactionController.java:26`; `spring-boot-starter-validation` in `transaction-service/pom.xml:69` |
| F5 | No scale or range check on the amount: the DB column is `precision 15, scale 2`, but the amount may carry more decimals or more digits at the API. | `Transaction.java:29-30`, `Account.java:44-45`; `TransferRequest.java:23-25` |
| F6 | **Account-service money endpoints do not validate the amount:** `deduct` and `credit` take `@RequestParam BigDecimal amount` with no check. A negative `deduct` passes the funds check (balance < negative is false) and adds money; a negative `credit` removes money with no funds check. (Reasoned from the code; not run.) | `AccountController.java:57-72`; `AccountService.java:80-106` |
| F7 | `creditBalance` has no status check: a BLOCKED or CLOSED account is credited. The Kafka credit listener calls it for the receiver. For a missing receiver the listener throws inside its catch-all, logs, and drops the event, after the sender was already debited. | `AccountService.java:99-106`, `:109-121` |
| F8 | **Conflict if F7 is fixed naively (N-2):** the wrong-OTP path publishes `fraud.detected` (which blocks the sender) and then credits the sender back through the same credit call. A blanket "credit rejects non-ACTIVE accounts" would make that refund fail whenever the block lands first. | `TransactionService.java:164-178`, `:135-143`; `AccountService.java:124-134` |
| F9 | The transfer returns 201 with status PROCESSING on success. | `TransactionController.java:27`; `TransactionService.java:60` |
| F10 | `AccountStatus` has ACTIVE, BLOCKED, CLOSED; only BLOCKED is ever set in code (no close operation). Closed accounts can exist only through direct data. | `AccountStatus.java:4-8`; `AccountService.java:70-77` |
| F11 | `AccountServiceClient` in transaction-service exposes deduct, credit and balance only; account details (which carry the status) are served by `GET /api/v1/accounts/{accountNumber}` but are not called by transaction-service today. | `transaction-service/.../client/AccountServiceClient.java:12-26`; `AccountController.java:32-36` |
| F12 | No test exists in these services. | directory listing |
| unknown | Error body format today: assumed Spring Boot's default error JSON; not run. | |

### acceptance_criteria

Convention: a rejection AC asserts the response status, the error code **and** that no balance or row changed (one outcome, "rejected without effect"). Status and code values below are `[PROPOSED DEFAULT, Q7: awaiting Tech Lead]`: the code defines none (F3); only 400 for amount validation is already produced by the framework (F4). Proposed codes: SAME_ACCOUNT, INVALID_AMOUNT (400); SENDER_NOT_FOUND, RECEIVER_NOT_FOUND (404); SENDER_NOT_ACTIVE, RECEIVER_NOT_ACTIVE, INSUFFICIENT_FUNDS (422).

#### Group A — the transfer request

```
AC-1
  GIVEN a transfer request whose sender and receiver account numbers are the same
  WHEN  the client submits it
  THEN  the response is 400 with code SAME_ACCOUNT, no debit occurs and no transaction row is created

AC-2
  GIVEN a transfer request whose receiver account number does not exist
  WHEN  the client submits it
  THEN  the response is 404 with code RECEIVER_NOT_FOUND, no debit occurs and no transaction row is created

AC-3
  GIVEN a receiver account with status BLOCKED
  WHEN  a transfer to it is submitted
  THEN  the response is 422 with code RECEIVER_NOT_ACTIVE, no debit occurs and no transaction row is created

AC-4
  GIVEN a receiver account with status CLOSED
  WHEN  a transfer to it is submitted
  THEN  the response is 422 with code RECEIVER_NOT_ACTIVE, no debit occurs and no transaction row is created

AC-5  [PROPOSED DEFAULT, Q7: awaiting Tech Lead — today a 500, F2/F3]
  GIVEN a transfer request whose sender account number does not exist
  WHEN  the client submits it
  THEN  the response is 404 with code SENDER_NOT_FOUND and no transaction row is created

AC-6  [PROPOSED DEFAULT, Q7: awaiting Tech Lead — today a 500, F2/F3]
  GIVEN a sender account with status BLOCKED
  WHEN  a transfer from it is submitted
  THEN  the response is 422 with code SENDER_NOT_ACTIVE, no debit occurs and no transaction row is created

AC-7  [PROPOSED DEFAULT, Q7: awaiting Tech Lead — today a 500, F2/F3]
  GIVEN a sender account with status CLOSED
  WHEN  a transfer from it is submitted
  THEN  the response is 422 with code SENDER_NOT_ACTIVE, no debit occurs and no transaction row is created

AC-8
  GIVEN a transfer request with no amount
  WHEN  the client submits it
  THEN  the response is 400 with code INVALID_AMOUNT, no debit occurs and no transaction row is created
  (400 already produced today by Bean Validation, F4; the code INVALID_AMOUNT and the body are new)

AC-9
  GIVEN a transfer request whose amount is zero or negative
  WHEN  the client submits it
  THEN  the response is 400 with code INVALID_AMOUNT, no debit occurs and no transaction row is created

AC-10  [NEW FROM CODE, N-5b: scope awaiting Tech Lead]
  GIVEN a transfer request whose amount has more than 2 decimal places or more than 13 integer digits
  WHEN  the client submits it
  THEN  the response is 400 with code INVALID_AMOUNT, no debit occurs and no transaction row is created

AC-11  [PROPOSED DEFAULT, Q7: awaiting Tech Lead — today a 500, F2/F3]
  GIVEN a sender account whose balance is below the amount
  WHEN  the client submits the transfer
  THEN  the response is 422 with code INSUFFICIENT_FUNDS, no debit occurs and no transaction row is created

AC-12
  GIVEN a sender account whose balance is exactly equal to the amount
  WHEN  the client submits the transfer
  THEN  the response is 201 and the sender's balance is 0.00 after the debit
  (boundary; already true in the debit check, F2)

AC-13a
  GIVEN a valid request: different ACTIVE sender and receiver, positive amount of at most 2 decimals, sufficient balance
  WHEN  the client submits it
  THEN  the response is 201 with status PROCESSING

AC-13b
  GIVEN a valid request: different ACTIVE sender and receiver, positive amount of at most 2 decimals, sufficient balance
  WHEN  the client submits it
  THEN  the sender's balance falls by exactly the amount and the receiver's balance is not yet changed

AC-14a
  GIVEN any rejection in AC-1 to AC-11
  WHEN  the error response is returned
  THEN  the body has exactly a machine-readable code and a human-readable message

AC-14b
  GIVEN any rejection in AC-1 to AC-11
  WHEN  the error response is returned
  THEN  the body contains no account balance and no internal exception text
```

#### Group B — account-service money operations

```
AC-15a  [NEW FROM CODE, N-5: scope awaiting Tech Lead]
  GIVEN a deduct call on an existing ACTIVE account with an amount that is zero or negative
  WHEN  the call is made
  THEN  the response is 400 and the account balance is unchanged

AC-15b  [NEW FROM CODE, N-5: scope awaiting Tech Lead]
  GIVEN a credit call on an existing ACTIVE account with an amount that is zero or negative
  WHEN  the call is made
  THEN  the response is 400 and the account balance is unchanged

AC-16  [NEW FROM CODE, N-2: scope awaiting Tech Lead]
  GIVEN a transaction.completed event whose receiver is BLOCKED, CLOSED or missing when the event is processed
  WHEN  account-service processes the event
  THEN  no balance changes and the failure is handled as in US-DRAFT-03 (retried, then dead-lettered)

AC-17  [NEW FROM CODE, N-2: scope awaiting Tech Lead]
  GIVEN a sender whose account has just been BLOCKED by a wrong-OTP result
  WHEN  the refund of the sender's transfer amount is applied
  THEN  the sender's balance is restored by the amount
```

### definition_of_done
```
[ ] Every AC above has a passing automated test (FP-11: code and tests ship in the same change)
[ ] Each rejection test asserts that the sender's balance and the transaction table are unchanged
[ ] The valid-transfer tests (AC-12, AC-13a, AC-13b) pass
[ ] Validation runs before any debit (asserted by a test that verifies no deduct call is made on a rejection)
[ ] A test shows the wrong-OTP refund still reaches a BLOCKED sender (AC-17)
[ ] docs/api/openapi.yaml documents the new error responses, the error body and the codes, and is lint-clean
[ ] Coverage on changed lines >= 80%
[ ] No new SAST finding of severity >= Medium
[ ] No new dependency added without an accepted ADR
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

Intent-level prompts for Aldo (not design decisions): receiver status changes between the check and the credit (AC-16 covers the credit side); account-service unreachable during validation must not fall through to the debit; account number format and whitespace; whether the error contract of the transfer endpoint should be shared with the global handler gap C-9; how the refund is told apart from a receiver credit (AC-17).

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
    estimated_hours: 0.5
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
            placeholders). Placeholder ID US-DRAFT-04. Sync pending until ADO exists. Status remains draft.
2026-12-02  Revision 2: still NOT SYNCED (ADO not configured). Status remains draft.
```

## spec_sync_log
```
2026-12-02  Rev 1: Initial draft by Ada from gap C-7.
2026-12-02  Rev 2: Refined by Ada (for Lex) against the source. 9 ACs -> 20 ACs (AC-1 ... AC-17).
            Old to new: old AC-1 -> AC-1; old AC-2 -> AC-2; old AC-3 -> AC-3; old AC-4 -> AC-4; old AC-5 (BLOCKED
            or CLOSED) -> AC-6, AC-7; old AC-6 -> AC-8, AC-9; old AC-7 -> AC-11; old AC-8 ("as today") -> AC-13a/13b;
            old AC-9 -> AC-14a/14b. New: AC-5 (sender not found), AC-10 (amount precision and range), AC-12
            (balance equals amount, boundary), AC-15a/15b (account-service refuses non-positive amounts, N-5),
            AC-16 (credit to a non-ACTIVE receiver, N-2), AC-17 (refund to a BLOCKED sender still works, N-2).
            Specific status and error codes now proposed (Q7), where the old draft left them open.
            Added code_facts F1-F12. Phase 02 fields remain pending_design. No status change.
```

## gap_analysis
- Resolved from the code: sender status and insufficient funds are already enforced before the balance changes (F2), but as plain 500 errors (F3). Zero, negative or missing amounts are already rejected with 400 by Bean Validation (F4). So AC-5 to AC-9 and AC-11 mostly define the error contract on top of existing behaviour; the genuinely missing validation is same-account, receiver existence and receiver status (F1). The Tech Lead can drop the sender-side ACs only if the 500 responses are acceptable (Q7).
- Contradiction with the gap report: the report says receiver status is "not rejected". The code goes further: a blocked or closed receiver is credited, and a missing receiver means the sender is debited and the credit is silently lost (F7). That makes the receiver check a money-loss fix, not only a validation nicety.
- Conflict flagged (N-2, F8): AC-16 (reject credit to a non-ACTIVE receiver) and the wrong-OTP refund both use account-service's credit. AC-17 pins the refund so a naive status check does not break it. Aldo must tell the two apart.
- Finding N-5: account-service `deduct`/`credit` accept negative amounts (F6). It is a money-creation path independent of the transfer. AC-15a/15b guard it. The access control problem (anyone can call these endpoints) belongs to the auth story, not here.
- The Story now holds two groups: the transfer request (AC-1 to AC-14b) and account-service guards (AC-15a to AC-17). The second group could be its own Story if the Tech Lead prefers; not proposed as a requirement.
- AC-14a/14b (error body) overlap gap C-9 (global error handling). Kept limited to the transfer endpoint; drop if C-9 is picked up first.
- Currency: not modelled; out of scope (Q8, I-12 re-rated out of scope).
- Overlap with US-DRAFT-03 AC-10 (failed debit leaves no row): consistent; AC-1 to AC-11 here are pre-debit rejections, AC-10 there is a debit-time failure.
- Whether sender ownership is checked belongs to the auth story, not here.

## Open questions
Superseded by the Open decisions table in `F-DRAFT-01.md` (Q7: keep the sender, amount and funds ACs and the proposed status codes; Q8: currency out of scope). Former OQ-1 = Q7, OQ-2 = Q8.
