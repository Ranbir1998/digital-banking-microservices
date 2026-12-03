# Story Spec — `US-DRAFT-03`

> **Status: draft.** Written by Ada (sub-agent mode, for Lex) on 2026-12-02; refined 2026-12-02 (revision 2). Nothing approved, built, run, committed or synced.
> **Placeholder ID.** ADO is not configured; `US-DRAFT-03` is a placeholder, not a real ADO ID.
> **Markers.** `[PROPOSED DEFAULT, Qn: awaiting Tech Lead]` = follows Ada's recommended answer to open decision Qn (table in `F-DRAFT-01.md`). `[NEW FROM CODE, Nn: scope awaiting Tech Lead]` = added because the code revealed a gap the gap report did not list.
> **Size flag [PROPOSED SPLIT, Q11: awaiting Tech Lead].** This Story now has 19 ACs in two independent groups (A: listener reliability, B: transfer atomicity). Ada recommends splitting it into two Stories. The split is NOT applied: the file stays one Story and `child_stories` in the Feature is unchanged until the Tech Lead decides. Group A and Group B share no AC and can be separated mechanically.

---

## id
- **level**: `story`
- **ado_id**: `US-DRAFT-03` (placeholder; no ADO item exists)
- **parent_feature**: `F-DRAFT-01`
- **type**: `bug`
- **owner**: `<unset>`
- **tech_lead**: `<unset>`
- **status**: `draft`
- **revision**: 2 (1 = initial draft)
- **gap**: C-3 (`docs/missing-features-gap-analysis.md`)
- **services**: transaction-service, account-service, fraud-detection-service (Group A: retry and dead-letter); transaction-service with account-service as the called service (Group B). notification-service is covered only by AC-9.

---

## Phase 01

### summary
Every Kafka listener catches every exception and only logs it, so a failed credit, account block, fraud check or OTP step is dropped. In the transfer flow the sender is debited before the transaction row is saved and before the event is published, with no rollback if either fails. This Story makes failures visible and recoverable: a failed event is retried a bounded number of times and then parked in a dead-letter topic, and a transfer never leaves the sender debited without a saved transaction and a published event (or a reversal). Demo scope (Q5): retry and dead-letter on the five money-moving listeners; notification-service keeps log-and-continue. Replay tooling, dashboards and automatic recovery of stuck transactions are out of scope.

### code_facts (verified by reading the source; nothing was run)
| # | Fact | Evidence |
|---|---|---|
| F1 | Money-moving listeners that catch `Exception` and only log (the failed event is committed and lost): account-service `transaction.completed` (credit) and `fraud.detected` (block); transaction-service `verification.required` and `fraud.check.clean`; fraud-detection-service `transaction.initiated`. That is five. | `account-service/.../AccountService.java:109-121`, `:124-134`; `transaction-service/.../TransactionEventConsumer.java:33-84`, `:86-98`; `fraud-detection-service/.../TransactionEventConsumer.java:22-36` |
| F2 | notification-service has six listeners, each with a log-only catch; none moves money. | `NotificationService.java:19-41`, `:44-62`, `:65-90`, `:93-113`, `:118-135`, `:140-157` |
| F3 | No retry, error-handler, acknowledgement or dead-letter configuration exists in any service's `application.yml` (consumer settings only). Spring Boot is 3.2.0 in all poms. | the four `application.yml` files; `*/pom.xml:12` |
| F4 | `transfer()` is not transactional. The debit is an HTTP PUT to account-service that commits there on its own (line 51); then the row is saved (line 64); then the event is sent (line 76). No try/catch or compensation surrounds the save or the send. | `TransactionService.java:43-80` |
| F5 | **Already true today:** if the debit call fails it throws before the row is saved and before any event is sent, so no row and no event exist. Old AC-7 holds; it only needs a regression test. | `TransactionService.java:51` precedes `:55-64`, `:76` |
| F6 | `kafkaTemplate.send(...)` is called without looking at its result, so an asynchronous send failure is not observed. | `TransactionService.java:76`, `:158`, `:172`, `:193` |
| F7 | **Second publish point (N-6).** `completeTransaction` saves the row as COMPLETED and then sends `transaction.completed`; if that send fails the sender is already debited, the row says COMPLETED and the receiver is never credited. The gap report names only the first publish. | `TransactionService.java:180-197` |
| F8 | The existing compensation (`compensateTransaction`) credits the sender through the credit call, sets FLAGGED, and publishes `transaction.refunded`. It depends on Kafka for the notification event, so it cannot be the only record when Kafka is the failing part. `FAILED` exists in the status enum and nothing sets it. | `TransactionService.java:135-162`; `TransactionStatus.java:4-11` |
| F9 | **Stuck transaction (N-4).** If `transaction.initiated` is lost or dead-lettered, the transaction stays PROCESSING with the sender debited; nothing refunds it. A dead-letter record is the only trace. | `TransactionService.java:60`, `:206-211` |
| F10 | The OTP notification payload and its log line contain the OTP in clear. | `TransactionEventConsumer.java:71-76`; `NotificationService.java:65-90`, `:159-167` |
| F11 | No test exists in these services and no Kafka test library is in any pom. | directory listing; grep of the poms |
| unknown | Whether the Spring Kafka version in use already provides the retry and dead-letter support without a new dependency (spring-kafka is already a dependency of all four services): Phase 02 check. Which failures are permanent versus transient is not stated anywhere. | |

### acceptance_criteria

Convention: a rejection AC asserts the response status **and** that no balance, row or event changed. Retry values follow Q6 (3 attempts in total, 1 second apart).

#### Group A — listener reliability (money-moving listeners; five, see F1)

```
AC-1  [PROPOSED DEFAULT, Q6: awaiting Tech Lead]
  GIVEN a money-moving Kafka listener whose handler throws a transient error on every attempt
  WHEN  an event is processed
  THEN  the handler is invoked 3 times in total, about 1 second apart, before the event is given up

AC-2
  GIVEN a money-moving Kafka listener whose handler fails on the first attempt and succeeds on a retry
  WHEN  the event is processed
  THEN  the event's effect is applied exactly once

AC-3  [PROPOSED DEFAULT, Q5: awaiting Tech Lead]
  GIVEN a money-moving Kafka listener whose handler still fails after the last attempt
  WHEN  the final attempt fails
  THEN  the original key and payload are published to the dead-letter topic of the source topic

AC-4
  GIVEN an event published to a dead-letter topic
  WHEN  an operator reads the record
  THEN  the record carries the failure reason (exception type and message)

AC-5
  GIVEN an event dead-lettered after the last failed attempt
  WHEN  the next event arrives on the same topic
  THEN  the next event is processed

AC-6  [PROPOSED DEFAULT, Q6: awaiting Tech Lead]
  GIVEN an event that can never succeed (a payload missing a required field, or an account number that does not exist)
  WHEN  its handler fails
  THEN  the event is dead-lettered on the first failure without further attempts

AC-7a
  GIVEN a handler that fails
  WHEN  each failed attempt is logged
  THEN  the log entry records the topic, the event key or transaction reference, the attempt number and the exception type and message

AC-7b
  GIVEN a handler that fails on an event whose payload contains an OTP or a secret
  WHEN  the failure is logged
  THEN  the log entry contains neither the OTP value nor the secret

AC-8  [PROPOSED DEFAULT, Q5: awaiting Tech Lead]
  GIVEN a broker with none of the dead-letter topics
  WHEN  the services start
  THEN  the dead-letter topic of each of the five money-moving source topics exists

AC-9  [PROPOSED DEFAULT, Q5: awaiting Tech Lead]
  GIVEN a notification-service listener whose handler throws on one event
  WHEN  the next event arrives on the same topic
  THEN  the next event is processed and the failure of the first is logged with the AC-7a fields (no dead-letter record)
```

#### Group B — transfer atomicity (transaction-service, calling account-service)

```
AC-10
  GIVEN a transfer whose sender debit call fails
  WHEN  the failure is reported to the caller
  THEN  the response is not 2xx, no transaction row exists and no event is published
  (already true today, F5; regression test)

AC-11a
  GIVEN a transfer whose sender debit succeeded
  WHEN  saving the transaction row fails
  THEN  the sender's balance is restored to its value before the transfer

AC-11b
  GIVEN a transfer whose sender debit succeeded
  WHEN  saving the transaction row fails
  THEN  the response is not 2xx and no event is published

AC-12a  [PROPOSED DEFAULT, Q4: awaiting Tech Lead — reverse the debit]
  GIVEN a transfer whose debit succeeded and whose row was saved
  WHEN  publishing the transaction.initiated event fails
  THEN  the sender's balance is restored to its value before the transfer

AC-12b  [PROPOSED DEFAULT, Q4: awaiting Tech Lead]
  GIVEN a transfer whose debit succeeded and whose row was saved
  WHEN  publishing the transaction.initiated event fails
  THEN  the transaction row has status FAILED with a failure reason

AC-12c  [PROPOSED DEFAULT, Q4: awaiting Tech Lead]
  GIVEN a transfer whose debit succeeded and whose row was saved
  WHEN  publishing the transaction.initiated event fails
  THEN  the response is not 2xx and states that the transfer failed

AC-13  [PROPOSED DEFAULT, Q4: awaiting Tech Lead]
  GIVEN a transfer whose debit succeeded and whose reversal call itself fails
  WHEN  the reversal failure is detected
  THEN  the transaction row records that a reversal is outstanding and the failure is logged with the transaction id

AC-14a  [NEW FROM CODE, N-6: scope awaiting Tech Lead; follows Q4]
  GIVEN a transaction that passed the fraud check and is being completed
  WHEN  publishing the transaction.completed event fails
  THEN  the sender's balance is restored to its value before the transfer

AC-14b  [NEW FROM CODE, N-6: scope awaiting Tech Lead; follows Q4]
  GIVEN a transaction that passed the fraud check and is being completed
  WHEN  publishing the transaction.completed event fails
  THEN  the transaction row has status FAILED with a failure reason (it is not left COMPLETED)
```

Numbering note: the sequence skips none; Group A is AC-1 to AC-9 (with AC-7a/7b), Group B is AC-10 to AC-14b, 19 ACs in total.

### definition_of_done
```
[ ] Every AC above has a passing automated test (FP-11: code and tests ship in the same change)
[ ] A test forces a handler failure and asserts 3 attempts, then a dead-lettered record carrying key, payload and reason
[ ] A test forces a handler failure on a poison payload and asserts a dead-letter on the first failure
[ ] A test forces a save failure after debit and asserts the debit is reversed
[ ] A test forces a Kafka publish failure on both publish points and asserts the outcome chosen for Q4
[ ] No money-moving listener still contains an empty or log-only catch-all (FP-01)
[ ] Dead-letter topics are created or declared in configuration (no reliance on auto-create)
[ ] docs/api/openapi.yaml updated for any new error responses, and is lint-clean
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

Intent-level prompts for Aldo (not design decisions): poison message that can never succeed; retry storm and ordering; the reversal itself fails (AC-13); the send result must be observed, since sending is asynchronous today (F6); how the existing wrong-OTP compensation relates to the new reversal (it already credits the sender and sets FLAGGED); consumers' offset behaviour on dead-letter publish failure; the reversal must be safe to repeat (US-DRAFT-02 AC-9).

### security
`pending_design`

### dependencies
`pending_design`

Note for Aldo: the gap analysis mentions an outbox. Ada recommends the reversal approach for the demo (Q4); whether the outbox, or any new library, is needed is a design decision and may require an ADR. Not decided here.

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
    estimated_hours: 1.0      # low confidence; largest of the four Stories
    actual_hours:
    started: 2026-12-02
    completed:
```

## ado_sync_log
```
2026-12-02  NOT SYNCED — ADO is not configured (agent.md §12.1 ADO organization and ADO project are
            placeholders). Placeholder ID US-DRAFT-03. Sync pending until ADO exists. Status remains draft.
2026-12-02  Revision 2: still NOT SYNCED (ADO not configured). Status remains draft.
```

## spec_sync_log
```
2026-12-02  Rev 1: Initial draft by Ada from gap C-3.
2026-12-02  Rev 2: Refined by Ada (for Lex) against the source. 8 ACs -> 19 ACs (AC-1 ... AC-14b).
            Old to new: old AC-1 -> AC-1, AC-2 (retry; success on retry); old AC-2 -> AC-3, AC-4, AC-5
            (dead-letter, reason, continue); old AC-3 -> AC-7a/7b; old AC-4 -> AC-2 (kept as a retry-once-applied
            AC; the duplicate-event half stays in US-DRAFT-02 AC-7); old AC-5 -> AC-11a/11b; old AC-6 -> AC-12a/12b/12c
            following default Q4 (reverse, not outbox); old AC-7 -> AC-10; old AC-8 -> merged into AC-3/AC-4.
            New: AC-6 (poison events skip retries), AC-8 (dead-letter topics exist), AC-9 (notification
            listeners log and continue, Q5), AC-13 (reversal itself fails), AC-14a/14b (second publish point, N-6).
            Added code_facts F1-F11, size flag and proposed split (Q11). Phase 02 fields remain pending_design.
            No status change.
```

## gap_analysis
- Resolved from the code: which listeners swallow errors (F1, five money-moving; F2, six in notification-service). The five are the scope of Group A by default (Q5).
- Resolved: the debit-fails case already behaves correctly today (F5), so AC-10 is a regression guard, not a fix.
- Contradiction with the gap report: the report mentions the transfer's publish only. The code has a second publish point where a failure leaves the row COMPLETED and the receiver uncredited (F7, AC-14a/14b, N-6).
- Finding N-4 (not given an AC, decision needed): a dead-lettered or lost `transaction.initiated` / `fraud.check.clean` event leaves the transaction PROCESSING with the sender debited (F9). A dead-letter record makes the loss visible but does not refund. Ada's default: manual recovery from the dead-letter record, automatic recovery of stuck transactions out of scope. If the Tech Lead wants an automatic refund of stuck PROCESSING transactions, that is a new AC or Story.
- Finding N-7: the dead-letter record of an OTP event would contain the OTP in clear (F10); this is one reason notification-service stays outside the dead-letter scope (Q5). The OTP already appears in the notification log message today; that belongs to gap C-4, not here.
- Q4 reasoning is in the Feature's Open decisions table. The reversal must not depend on Kafka (F8), so the reversal path cannot reuse the existing `transaction.refunded` publish as its only record.
- Interaction with US-DRAFT-02: AC-2 depends on duplicate-safe credit (US-DRAFT-02 AC-7, AC-9); AC-11a, AC-12a and AC-14a depend on a repeat-safe refund (US-DRAFT-02 AC-9). Design them together.
- Interaction with US-DRAFT-04 AC-17: the reversal credits the sender, who may be BLOCKED; it must still succeed.
- Size: 19 ACs, two independent groups: split recommended (Q11).

## Open questions
Superseded by the Open decisions table in `F-DRAFT-01.md` (Q4 reverse vs outbox; Q5 which listeners; Q6 retry count and delay; Q11 split). Former OQ-1 = Q4, OQ-2 = Q5, OQ-3 = Q6.
