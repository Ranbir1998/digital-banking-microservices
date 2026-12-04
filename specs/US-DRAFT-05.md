# Story Spec — `US-DRAFT-05`

> **Status: draft.** Written by Ada (sub-agent mode, for Lex) on 2026-12-03; refined by Ada on 2026-12-03 (revision 2). Nothing approved, built, run, committed or synced.
> **Placeholder ID.** ADO is not configured; `US-DRAFT-05` is a placeholder, not a real ADO ID.
> **Markers.** `[PROPOSED DEFAULT, Qn: awaiting Tech Lead]` = follows Ada's recommended answer to open question Qn in the table at the end of this file (these are proposals, not decisions). `[BLOCKED on Qn]` = the AC cannot be finalised until the Tech Lead answers Qn; the AC states what is fixed and what is not. `[SCOPE: awaiting Tech Lead]` = depends on a scope or parent choice not yet made.
> **Question numbering.** `Qn` in this file is this file's own table. It is NOT the `Q1` to `Q12` of `F-DRAFT-01.md`; where a Feature question is meant, the text says "Feature Q#".
> **Level.** Story, chosen by Ada and confirmed by the user's "1". It is one capability (a stuck transaction is resolved and the customer is told) inside one service plus one existing notification. If the Tech Lead sees it as larger, the AC groups below separate mechanically.

---

## id
- **level**: `story`
- **ado_id**: `US-DRAFT-05` (placeholder; no ADO item exists)
- **parent_feature**: `F-DRAFT-01` `[SCOPE: awaiting Tech Lead, Q1]` (proposed: same outcome, "money moves once, validly, and is never silently lost"). `F-DRAFT-01` is NOT edited by this task, so its `child_stories` does not list this Story yet. Note: `F-DRAFT-01` lists "automatic recovery of a transaction left PROCESSING" under its `out_of_scope` (N-4); the Tech Lead must change that line if this Story becomes its child (see `gap_analysis`).
- **type**: `bug`
- **owner**: `<unset>`
- **tech_lead**: `<unset>`
- **status**: `draft`
- **revision**: 2 (1 = initial draft)
- **gap**: C-24 (`docs/missing-features-gap-analysis.md`, rev 1.2); related C-3, C-20, C-21
- **services**: transaction-service (timeout, refund); notification-service (existing refund alert, regression only)

---

## Phase 01

### summary
A transfer debits the sender first and then waits for events. If an event is lost, or the customer never enters the OTP, the transaction stays PROCESSING or PENDING_VERIFICATION forever with the sender already debited, and nothing refunds it. The OTP alert tells the customer "Transaction will be cancelled and amount refunded automatically", but the only refund happens if the customer calls verify-OTP. This Story adds a timeout for both states: a transaction that has been in the state too long is refunded to the sender exactly once, marked with a reason, and the customer is told through the existing refund notification. It must not double-refund against the existing verify-OTP refund path, and it relies on (does not replace) the duplicate-safe refund of `US-DRAFT-02`.

Out of scope: OTP generation quality and attempt limits (C-20), dead-letter and retry of listeners (`US-DRAFT-03`), a transaction left COMPLETED whose receiver was never credited because `transaction.completed` could not be published (`US-DRAFT-03` AC-14a/14b), real delivery of notifications (C-4), operator tooling or dashboards.

### code_facts (verified by reading the source; nothing was run)
Revision 2 re-checked every line citation below against the current source (2026-12-03); all held except where a row says otherwise.

| # | Fact | Evidence |
|---|---|---|
| F1 | The sender is debited (HTTP call) before the row is saved as PROCESSING. | `TransactionService.java:51`, `:60`, `:64` |
| F2 | Status enum: PENDING, PROCESSING, PENDING_VERIFICATION, COMPLETED, FAILED, FLAGGED. FAILED is never set in the files read (US-DRAFT-03 F8). Whether PENDING is ever set: not found in `TransactionService` or `TransactionEventConsumer`; otherwise unknown. | `TransactionStatus.java:4-11` |
| F3 | A PROCESSING transaction leaves that state only when `fraud.check.clean` arrives (`processCleanResult`, then COMPLETED) or `verification.required` arrives (consumer sets PENDING_VERIFICATION). No code times it out. | `TransactionService.java:199-212`; `TransactionEventConsumer.java:33-84`, `:86-98` |
| F4 | Both consumers skip a transaction that is not PROCESSING ("not PROCESSING - skipping"), so a late event for an already-resolved transaction is ignored today. The check and the later save are not atomic and the entity has no `@Version`. | `TransactionService.java:206-209`; `TransactionEventConsumer.java:51-54`; `Transaction.java:17-48` |
| F5 | The OTP is stored in Redis for 5 minutes (`OTP_EXPIRY_MINUTES = 5`) under key `"verification:otp" + id`; the row becomes PENDING_VERIFICATION. The row itself carries no expiry time. The Redis write (line 61) happens before the row save (line 65). | `TransactionEventConsumer.java:27`, `:60-65` |
| F6 | The OTP alert text says: "Valid for 5 minutes ... Transaction will be cancelled and amount refunded automatically." | `NotificationService.java:77-84` |
| F7 | The only OTP-expiry handling is inside `verifyOTP`: when the Redis key is gone it calls `compensateTransaction`. It runs only when a client calls the verify endpoint (`POST /api/v1/transactions/{id}/verify?otp=`). | `TransactionService.java:99-115`; `TransactionController.java:48-56` |
| F8 | `verifyOTP` does not check the transaction's status before refunding (C-21, US-DRAFT-02 AC-12 proposes a 409). | `TransactionService.java:99-133` |
| F9 | `compensateTransaction` credits the sender through the account-service call, sets FLAGGED with a reason, saves, then publishes `transaction.refunded`. It has no check that the transaction was already refunded, so calling it twice credits twice. The wrong-OTP path also ends here (after publishing `fraud.detected`). | `TransactionService.java:135-162`, `:164-178` |
| F10 | The `transaction.refunded` event carries transactionId, senderAccountNumber, amount, reason (no OTP). `kafkaTemplate.send` result is not observed. notification-service consumes it and sends a "REFUND PROCESSED" alert (a stub that logs). | `TransactionService.java:151-158`; `NotificationService.java:93-113` |
| F11 | There is no scheduler: no `@Scheduled` or `@EnableScheduling` anywhere in the Java, yml or pom files, and no timeout, expiry, schedule or interval setting in the transaction-service resources. | grep of `*.java`, `*.yml`, `*.xml`; `TransactionServiceApplication.java:7-8` |
| F12 | `TransactionRepository` has one derived query (by sender); no query by status or age. | `TransactionRepository.java:11-14` |
| F13 | `Transaction.createdAt` is set at insert (`@CreationTimestamp`); there is no updated-at or status-changed-at field. Time spent in PENDING_VERIFICATION cannot be derived from the row. | `Transaction.java:44-47` |
| F14 | The fraud-detection result topics `verification.required` and `fraud.check.clean` are published by fraud-detection-service. How many instances of transaction-service run in the compose setup: unknown (not read). | `FraudDetectionService.java:36-37` |
| F15 | The get-transaction endpoint is `GET /api/v1/transactions/{transactionId}` and returns status and failureReason. | `TransactionController.java:32-37`; `TransactionService.java:215-232` |
| unknown | Whether the sender's account may be BLOCKED or closed when the timeout fires (the wrong-OTP path blocks it first, `US-DRAFT-04` AC-17 proposes credit must still succeed). Whether account-service's credit is safe to repeat today: it is not (`US-DRAFT-02`, C-2). | |

### acceptance_criteria

Conventions:
- "Refund" means one credit of the transaction amount to the sender through the existing account-service credit call (F9).
- "Timed-out resolution" means the refund of AC-6 together with the row update of AC-7a and AC-7b.
- T_processing and T_otp are configuration values; the numbers are in Q2 and are proposals.
- Age of a PROCESSING transaction = now minus `createdAt` (F13). Age of a PENDING_VERIFICATION transaction follows Q3.
- A rejection or no-op AC asserts that no balance, row or event changed.
- AC IDs of revision 1 survive; a split uses a letter; new ACs take the next free number (AC-26 onwards) and sit in the group they belong to. The old-to-new map is in `spec_sync_log`.
- Sequential repeat of the timeout check on an already-resolved transaction is covered by AC-4 (the row is no longer PROCESSING or PENDING_VERIFICATION); AC-9 and AC-26 to AC-27 cover simultaneous actors.

#### Group A: which transactions time out

```
AC-1  [PROPOSED DEFAULT, Q2: awaiting Tech Lead]
  GIVEN a transaction in PROCESSING whose age is greater than T_processing
  WHEN  the timeout check runs
  THEN  the transaction gets the timed-out resolution (AC-6, AC-7a, AC-7b)

AC-2  [PROPOSED DEFAULT, Q2, Q3: awaiting Tech Lead]
  GIVEN a transaction in PENDING_VERIFICATION whose time in that state is greater than T_otp
  WHEN  the timeout check runs
  THEN  the transaction gets the timed-out resolution (AC-6, AC-7a, AC-7b)

AC-3
  GIVEN a transaction in PROCESSING whose age is equal to or less than T_processing, or in PENDING_VERIFICATION whose time in that state is equal to or less than T_otp
  WHEN  the timeout check runs
  THEN  the transaction row and the sender's balance are unchanged and no event is published

AC-4
  GIVEN a transaction in COMPLETED, FAILED or FLAGGED
  WHEN  the timeout check runs
  THEN  the transaction row, both balances and the event topics are unchanged
  (a transaction in PENDING: not specified, see Q11)

AC-5a  [PROPOSED DEFAULT, Q2: awaiting Tech Lead]
  GIVEN T_processing, T_otp and the check interval are not set explicitly in configuration
  WHEN  the service starts
  THEN  the defaults of Q2 are in effect (observable by a transaction aged just over, and just under, each default)

AC-5b
  GIVEN T_processing, T_otp and the check interval are set to values X, Y and Z in configuration
  WHEN  the service starts
  THEN  a transaction is timed out only after X (PROCESSING) or Y (PENDING_VERIFICATION), and the check runs every Z, with no constant in code deciding any of the three
```

#### Group B: refund and resolution (exactly once)

```
AC-6
  GIVEN a transaction that gets the timed-out resolution
  WHEN  the refund is applied
  THEN  the sender is credited exactly the transaction amount once

AC-7a  [BLOCKED on Q4; PROPOSED DEFAULT: FAILED]
  GIVEN a transaction whose timeout refund succeeded
  WHEN  the row is saved
  THEN  its status is FAILED (default of Q4; the alternatives FLAGGED or a new TIMED_OUT status change only this AC and AC-19)

AC-7b
  GIVEN a transaction whose timeout refund succeeded
  WHEN  the row is saved
  THEN  its failureReason names the timeout, the status it had before (PROCESSING or PENDING_VERIFICATION) and the refund time

AC-8
  GIVEN a transaction whose timeout refund succeeded
  WHEN  a client calls GET /api/v1/transactions/{id} for it (F15)
  THEN  the response shows the status of AC-7a and the failureReason of AC-7b

AC-9  [BLOCKED on Q7 for the case of more than one service instance]
  GIVEN a transaction that is eligible for timeout
  WHEN  two timeout checks act on it at the same time
  THEN  the sender is credited exactly once and exactly one transaction.refunded event is published
  (depends on: US-DRAFT-02 AC-9 repeat-safe credit; the single-instance case is not blocked)

AC-10
  GIVEN a transaction already refunded by a timeout
  WHEN  the customer calls verify-OTP for it, with any OTP
  THEN  the response is 409, the sender is not credited and the row is unchanged
  (same rule as US-DRAFT-02 AC-12, C-21: a timed-out transaction is not PENDING_VERIFICATION; one test is mapped to both ACs)

AC-11a
  GIVEN a PENDING_VERIFICATION transaction that verify-OTP just refunded because its OTP had expired
  WHEN  the timeout check runs
  THEN  the sender is not credited a second time

AC-11b
  GIVEN a PENDING_VERIFICATION transaction that verify-OTP just refunded because the OTP was wrong
  WHEN  the timeout check runs
  THEN  the sender is not credited a second time

AC-12
  GIVEN a transaction already given the timed-out resolution
  WHEN  a late fraud.check.clean event for it is consumed
  THEN  the event is ignored: the row is unchanged and no transaction.completed event is published
  (regression of the existing status guard, F4; the receiver is credited only by that event, so none is credited)

AC-13
  GIVEN a transaction already given the timed-out resolution
  WHEN  a late verification.required event for it is consumed
  THEN  the event is ignored: no OTP key is written to Redis and no transaction.otp.generated event is published
  (regression of the existing status guard, F4)

AC-14  [depends on US-DRAFT-04 AC-17; the case of a CLOSED sender is Q12]
  GIVEN a transaction that gets the timed-out resolution and whose sender account is BLOCKED
  WHEN  the refund is applied
  THEN  the sender is still credited
  (consistent with US-DRAFT-04 AC-17)

AC-15
  GIVEN a transaction that gets the timed-out resolution and whose refund call to account-service fails
  WHEN  the failure is detected
  THEN  the row keeps its previous status and failureReason
  (no refund event: AC-21; the log entry: AC-25a)

AC-16  [BLOCKED on Q13 for any limit on repeated attempts]
  GIVEN a transaction whose refund call failed in an earlier check, and which is still in its previous status
  WHEN  the next timeout check runs
  THEN  the refund is attempted again and, if it succeeds, the sender is credited once and AC-7a and AC-7b hold
  (a failure whose outcome is unknown, for example a response timeout after account-service applied the credit, relies on US-DRAFT-02 AC-9 to keep the credit single)

AC-26  [BLOCKED on Q9: which outcome wins is the Tech Lead's decision; at most one is fixed here]
  GIVEN a PENDING_VERIFICATION transaction that is eligible for timeout, and a verify-OTP call for it at the same moment
  WHEN  both act on the row at the same time
  THEN  the sender is credited at most once and the row ends in exactly one resolved status

AC-27  [BLOCKED on Q9: which outcome wins is the Tech Lead's decision]
  GIVEN a PROCESSING transaction that is eligible for timeout, and a fraud.check.clean event for it at the same moment
  WHEN  both act on the row at the same time
  THEN  exactly one outcome happens: either the sender is refunded and no transaction.completed event is published, or the transaction is completed and the sender is not refunded; never both

AC-28  [depends on US-DRAFT-02 AC-9]
  GIVEN a timeout refund whose credit was applied in account-service but whose row save then failed
  WHEN  the next timeout check runs
  THEN  the sender's balance is credited the transaction amount once in total, across both attempts
```

#### Group C: OTP expiry

```
AC-17a
  GIVEN a PENDING_VERIFICATION transaction whose OTP no longer exists in Redis
  WHEN  the customer calls verify-OTP
  THEN  the sender is refunded once
  (current behaviour, F7: regression test)

AC-17b
  GIVEN a PENDING_VERIFICATION transaction whose OTP no longer exists in Redis
  WHEN  the customer calls verify-OTP
  THEN  the sender's account is not blocked (no fraud.detected event is published)
  (current behaviour, F7: regression test; the wrong-OTP path, which does block, is C-20 and unchanged)

AC-18
  GIVEN a PENDING_VERIFICATION transaction that gets the timed-out resolution while its OTP key still exists in Redis (possible when T_otp is configured below the OTP validity)
  WHEN  the refund succeeds
  THEN  the OTP key for that transaction no longer exists in Redis

AC-19  [BLOCKED on Q4; PROPOSED DEFAULT: FAILED]
  GIVEN a PENDING_VERIFICATION transaction refunded by verify-OTP because its OTP had expired (AC-17a)
  WHEN  the row is saved
  THEN  its status is the status of AC-7a and its failureReason names the OTP expiry and the refund time
  (today it is set FLAGGED, F9; one status for every automatic refund is proposed. The wrong-OTP refund keeps its current status; not changed here)
```

#### Group D: notification of the outcome

```
AC-20
  GIVEN a transaction whose timeout refund succeeded
  WHEN  the row is saved
  THEN  exactly one transaction.refunded event is published carrying the transaction id, the sender account, the amount and a reason that names the timeout

AC-21
  GIVEN a transaction whose timeout refund failed
  WHEN  the failure is detected
  THEN  no transaction.refunded event is published for it

AC-22
  GIVEN a timeout refund
  WHEN  the transaction.refunded event is published
  THEN  its payload contains no OTP and no secret

AC-23
  GIVEN a transaction.refunded event whose reason names a timeout
  WHEN  notification-service consumes it
  THEN  a refund alert naming the amount and the reason is produced for the sender account
  (existing listener, NotificationService.java:93-113: regression test)
```

#### Group E: operation

```
AC-24
  GIVEN two transactions eligible for timeout, and the refund of the first raises an error
  WHEN  the timeout check continues
  THEN  the second transaction still gets the timed-out resolution in the same run

AC-25a
  GIVEN a timeout refund attempt (successful or failed)
  WHEN  the attempt ends
  THEN  one log entry holds the transaction id, the previous status, the age, the amount and the outcome

AC-25b
  GIVEN a timeout refund attempt for a transaction that had an OTP
  WHEN  the attempt is logged
  THEN  the log entry contains no OTP value

AC-29
  GIVEN a timeout check that fails as a whole (for example the transaction query raises an error)
  WHEN  the next check interval elapses
  THEN  the timeout check runs again
```

Numbering: AC-1 to AC-29 are all used, no number skipped; letter splits are AC-5a/5b, AC-7a/7b, AC-11a/11b, AC-17a/17b, AC-25a/25b. That is 34 AC IDs (rev 1: 25). AC-26 to AC-28 sit in Group B and AC-29 in Group E, in the order they were added. If the Tech Lead prefers a smaller Story, Group D (AC-20 to AC-23) and Group C (AC-17a to AC-19) can be moved to a second Story, since no other group depends on them.

### definition_of_done
```
[ ] Every AC above has a passing automated test (FP-11: code and tests ship in the same change)
[ ] A test sets a PROCESSING and a PENDING_VERIFICATION transaction past their timeouts and asserts one credit, the status and the reason (AC-1, AC-2, AC-6, AC-7a, AC-7b, AC-8)
[ ] A test asserts no change for transactions at or below their timeout and for COMPLETED, FAILED and FLAGGED ones (AC-3, AC-4)
[ ] A test runs two timeout checks at the same time on one transaction and asserts a single credit and a single refund event (AC-9)
[ ] A test refunds through verify-OTP (expired and wrong OTP) and then runs the timeout check, and the reverse order, and asserts a single credit in each (AC-10, AC-11a, AC-11b)
[ ] A test races the timeout against verify-OTP and against a fraud.check.clean event and asserts exactly one outcome, the one chosen for Q9 (AC-26, AC-27)
[ ] A test fails the credit call and asserts nothing was marked refunded, no event was sent and the next run retries; and a test where the credit is applied but the save fails asserts one credit in total (AC-15, AC-16, AC-21, AC-28)
[ ] A test delivers a late fraud.check.clean and a late verification.required after a timeout and asserts no completion event, no OTP key and no OTP event (AC-12, AC-13)
[ ] A test refunds a BLOCKED sender through the timeout (AC-14)
[ ] A test calls verify-OTP with an expired OTP and asserts one refund, no block, and the status and reason of AC-19 (AC-17a, AC-17b, AC-19); a test asserts the OTP key is gone after a timeout (AC-18)
[ ] A test asserts the refund event content and the notification-service alert, and that neither payload nor log holds an OTP (AC-20, AC-22, AC-23, AC-25b)
[ ] A test shows one failing refund does not stop the others, that a failed whole check is followed by another, and that the log entry holds the AC-25a fields (AC-24, AC-29, AC-25a)
[ ] Timeout values and check interval are read from configuration, with the defaults of Q2 when unset (FP-05; AC-5a, AC-5b)
[ ] No empty or log-only catch-all in the new code (FP-01)
[ ] docs/api/openapi.yaml updated for any changed status or error response, and is lint-clean
[ ] Coverage on changed lines >= 80%
[ ] No new SAST finding of severity >= Medium
[ ] No new dependency added without an accepted ADR (a scheduler needs none if the scheduling support already on the classpath is enough: Phase 02 check)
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

Intent-level prompts for Aldo (not design decisions): the row has no status-changed time (F13), so PENDING_VERIFICATION age needs a new field or a stand-in; no status-by-age query exists (F12); the check and save are not atomic and the entity has no `@Version` (F4), so exactly-once under concurrency needs a guard (AC-9, AC-26, AC-27); multiple instances of the service (F14, unknown); the debit may not have happened if the failure was before the row was saved (that case has no row, and is `US-DRAFT-03`); a refund that succeeds in account-service but whose row save fails (AC-28); a failure of the credit call whose outcome is unknown (AC-16); time zone and clock of `createdAt`, and a clock the tests can control; zero, negative or non-numeric configuration values and a T_otp below the OTP validity (AC-18); `PENDING` status never set (F2, Q11); a CLOSED sender (Q12).

### security
`pending_design`

Intent-level only: the timeout runs inside the service, not through a new endpoint, so it adds no public surface; if an operator trigger endpoint is added it needs authentication under `requirement-auth-identity.md`. Not decided here.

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
    estimated_hours: 1.25     # 25 ACs, code read of 5 files; low confidence (first spec of this kind on the project)
    actual_hours:
    started: 2026-12-03
    completed:
  - phase: requirements (refinement, revision 2)
    buddy: Ada
    estimated_hours: 1.0      # re-read of 5 sibling specs and 9 source files; 34 AC IDs; low confidence
    actual_hours:
    started: 2026-12-03
    completed:
```

## ado_sync_log
```
2026-12-03  NOT SYNCED — ADO is not configured (agent.md §12.1 placeholders; project-setup.json has no
            mcp_servers). Placeholder ID US-DRAFT-05. Sync pending until ADO exists. Status remains draft.
2026-12-03  Revision 2: still NOT SYNCED (ADO not configured). Status remains draft.
```

## spec_sync_log
```
2026-12-03  Rev 1: Initial draft by Ada (for Lex) from gap C-24, after reading TransactionService.java,
            TransactionEventConsumer.java, Transaction.java, TransactionStatus.java, TransactionRepository.java,
            transaction-service application.yml, NotificationService.java (OTP and refund listeners),
            F-DRAFT-01.md, US-DRAFT-02.md and US-DRAFT-03.md. Phase 02 fields pending_design. No status change.
            F-DRAFT-01 and US-DRAFT-03 were not edited.
2026-12-03  Rev 2: Refined by Ada (for Lex) in place; same status (draft), no scope change, Q1-Q10 unchanged.
            Re-read: F-DRAFT-01, US-DRAFT-01 to US-DRAFT-04; TransactionService, TransactionEventConsumer,
            Transaction, TransactionStatus, TransactionRepository, TransactionServiceApplication,
            TransactionController, NotificationService (lines 60-120), FraudDetectionService (lines 25-50);
            grep for scheduling and timeout settings. All line citations held; F11 widened (yml and xml also
            searched), F15 added (get-transaction endpoint), F5 and F9 sharpened.
            Changes (old -> new): AC-1/AC-2 THEN was "resolved as timed out", now defined as the timed-out
            resolution (AC-6, AC-7a, AC-7b); AC-3 boundary (equal to the timeout) made explicit; AC-4 notes
            PENDING (Q11); AC-5 -> AC-5a (defaults) and AC-5b (configuration, testable); AC-7 -> AC-7a (status,
            BLOCKED on Q4) and AC-7b (failureReason); AC-8 "anyone" -> "a client", endpoint named; AC-9 reduced to
            simultaneous checks (sequential repeat is AC-4), BLOCKED on Q7 for multiple instances; AC-10 marked as
            sharing one test with US-DRAFT-02 AC-12; AC-11 -> AC-11a (expired OTP) and AC-11b (wrong OTP);
            AC-12 and AC-13 THEN made observable (no completion event; no OTP key or event), marked as
            regression of the F4 guard; AC-14 dependency on US-DRAFT-04 AC-17 stated; AC-15 reduced to one
            outcome (row keeps previous status; its event clause was a duplicate of AC-21, its log clause is
            AC-25a); AC-16 BLOCKED on Q13 and states the unknown-outcome case; AC-17 -> AC-17a (refund once)
            and AC-17b (not blocked); AC-18 GIVEN made testable; AC-19 reason text made specific and BLOCKED on Q4;
            AC-20 "exactly one"; AC-22 and AC-25 WHEN clauses made specific; AC-25 -> AC-25a (fields) and AC-25b
            (no OTP); AC-24 GIVEN made concrete.
            New: AC-26 (verify-OTP races the timeout, BLOCKED on Q9), AC-27 (fraud.check.clean races the timeout,
            BLOCKED on Q9), AC-28 (credit applied but save failed), AC-29 (a failed whole check does not stop the
            schedule). New questions: Q11, Q12, Q13 (all raised, none answered). DoD tests now map to every AC.
            Header, summary out-of-scope line (US-DRAFT-03 AC-14 -> AC-14a/14b), question-numbering note and the
            gap_analysis updated. F-DRAFT-01, US-DRAFT-01 to US-DRAFT-04 and docs/ were not edited.
```

## gap_analysis
- **Overlap with `US-DRAFT-03`.** Its finding N-4 and `gap_analysis` leave "automatic recovery of a stuck PROCESSING transaction" out of scope by default and say that wanting it means a new AC or Story. This Story is that Story; `US-DRAFT-03` is not changed. US-DRAFT-03 AC-13 (a reversal that failed is recorded as outstanding) leaves a row that this Story's sweep could pick up; whether it should is Q6. US-DRAFT-03 AC-12b and AC-14b would set FAILED on a publish failure, which fits the status proposal in this file's Q4 (not Feature Q4, which is reverse versus outbox). If FAILED is used for both, FAILED rows differ only by `failureReason` (timeout, OTP expiry, publish failure); a consumer of the status alone cannot tell them apart.
- **Overlap with `F-DRAFT-01`.** The Feature's `out_of_scope` excludes "automatic recovery of a transaction left PROCESSING after its event is dead-lettered (N-4)". If this Story becomes its child (Q1), that line must be narrowed or removed by the Tech Lead; this task does not edit the Feature. Feature Q4 (reverse the debit, FAILED on publish failure) is consistent with this file's Q4 default.
- **Interaction with C-21 (`US-DRAFT-02` AC-12).** AC-10 here uses the same 409 rule, and one test serves both ACs. Without the C-21 fix, a late verify-OTP after a timeout would refund a second time (F8, F9). This Story therefore depends on, or must be built together with, `US-DRAFT-02` AC-9 and AC-12.
- **Interaction with `US-DRAFT-02` AC-9.** AC-9, AC-16 and AC-28 all rely on a repeat-safe credit that is keyed so that a refund and a receiver credit of the same transaction do not collide (its edge-case prompt). The credit call carries no transaction id today (US-DRAFT-02 F5).
- **Interaction with `US-DRAFT-04`.** AC-14 follows its AC-17 (credit to a BLOCKED sender must succeed); its AC-16 (reject credit to a non-ACTIVE receiver) must not apply to a refund.
- **Interaction with C-20.** The wrong-OTP path (block account and refund) is unchanged here; only the AC-11b no-double-refund rule touches it. OTP attempt limits stay in C-20.
- **Contradiction with the gap report:** none found. One refinement: the report says the promised refund does not exist; the code shows it does exist for expiry, but only when the customer calls verify-OTP (F7), never automatically.
- **Edge cases that were prose-only in revision 1 and now have an AC:** refund succeeds but row save fails (AC-28); two checks or a check and a verify-OTP or fraud event at the same time (AC-9, AC-26, AC-27). Still prose-only, for Phase 02: concurrent instances across processes (Q7), a CLOSED sender (Q12), a repeatedly failing refund (Q13), PENDING (Q11).
- **Regression ACs:** AC-12, AC-13, AC-17a, AC-17b, AC-23 describe behaviour that already exists (F4, F7, F10); they need tests, not code, unless a design change breaks them.
- **Security:** OTPs must stay out of logs and the refund event (AC-22, AC-25b). The existing OTP appears in the notification log message (C-4/US-DRAFT-03 N-7); not fixed here.
- **Size:** 34 AC IDs in five groups. Groups C and D can be split off (see numbering note).
- **Test dependency:** no `src/test` or Kafka test library exists (Feature test_dependency_note); the AC-12 and AC-13 tests can be written as service-level calls without Kafka. Concurrency tests (AC-9, AC-26, AC-27) need two threads, not Kafka.
- **Dependent document, not edited:** `docs/missing-features-gap-analysis.md` rev 1.3 note still says "revision 1, 25 ACs" and "ten open questions"; it is now stale (revision 2, 34 AC IDs, thirteen open questions). Lex or the Tech Lead decides whether to refresh it.

## open_questions

All "proposed default" values below are Ada's proposals for the Tech Lead, not decisions. Nothing in the ACs treats them as settled. Q1 to Q10 are unchanged from revision 1; Q11 to Q13 are new in revision 2.

| Question | Owner (who answers) | Severity |
|---|---|---|
| Q1: Does this Story belong under `F-DRAFT-01` (proposed: yes, same outcome; the Feature's `out_of_scope` N-4 line then changes), as a new Feature, or stand-alone? | Tech Lead | Medium |
| Q2: Timeout values and check interval. Proposed: T_processing = 2 minutes, T_otp = 6 minutes (the 5-minute OTP validity plus 1 minute grace), check every 30 seconds. All three configurable. (A demo-sized proposal; no requirement in the repo states them.) Blocks: AC-1, AC-2, AC-5a. | Tech Lead, Product Owner | High |
| Q3: How is time in PENDING_VERIFICATION measured, given the row has no status-changed time (F13)? Proposed: add a timestamp set when the status becomes PENDING_VERIFICATION. Alternative: use `createdAt` plus T_processing plus T_otp. Which? Affects: AC-2. | Tech Lead (Aldo decides the design) | High |
| Q4: Resulting status for a timed-out and refunded transaction. Proposed: FAILED with a failureReason (FAILED exists and is unused, F2), and use it for the verify-OTP expiry refund too (AC-19), instead of today's FLAGGED. Alternative: keep FLAGGED, or add TIMED_OUT (a schema change). Blocks: AC-7a, AC-19. | Tech Lead | Medium |
| Q5: Should a PROCESSING transaction be refunded after only T_processing, even though fraud-detection may just be slow and its result could arrive later? Proposed: yes, refund; the late event is ignored (AC-12, AC-13). Alternative: a longer PROCESSING timeout. | Product Owner, Tech Lead | High |
| Q6: Should the sweep also pick up rows that `US-DRAFT-03` AC-13 marks as "reversal outstanding"? Proposed: yes if those rows stay PROCESSING; otherwise a separate rule. | Tech Lead | Low |
| Q7: Is more than one transaction-service instance run (F14, unknown)? If yes, exactly-once needs a guard across instances, not only in one process. Blocks: the multi-instance case of AC-9. | Dev Lead, Architect | High |
| Q8: Does the customer also need the notification when a late fraud or OTP event is ignored? Proposed: no, only the refund alert. | Product Owner | Low |
| Q9: Is the sender refund the right outcome for a PROCESSING transaction that was in fact approved by fraud check just before the timeout (the receiver credit may already be in flight), and, for PENDING_VERIFICATION, when verify-OTP and the timeout meet at the same moment? Proposed: the status check and credit rely on one atomic transition (design), so one outcome wins. Needs the Tech Lead's view on which wins. Blocks: AC-26, AC-27. | Tech Lead | Blocker |
| Q10: Does the demo need a manual trigger or an operator view of stuck transactions? Proposed: no, out of scope. | Product Owner | Low |
| Q11: A transaction in PENDING is never set by the code read (F2). Should the timeout ignore it (AC-4 does not list it), or time it out like PROCESSING? Proposed: ignore it, since no code path produces it. | Tech Lead | Low |
| Q12: Should a transaction whose sender account is CLOSED at timeout be refunded? (CLOSED can exist only through direct data, F10; the BLOCKED case is AC-14.) Proposed: refund anyway, as the money must go back somewhere; the alternative is to hold it for manual handling. Affects: AC-14. | Product Owner, Tech Lead | Medium |
| Q13: If the refund keeps failing (for example account-service stays down), is it retried at every check without limit (AC-16 as written), or limited, and what happens at the limit (log only, a status, an alert)? Proposed: retry at every check, no limit, for the demo. Blocks: any limit in AC-16. | Tech Lead | Medium |

Out of scope, noted in one line: a status-by-age index and its cost on a large table are a Phase 02 matter.

## Revision History
Not applicable inside a spec; changes are recorded in `spec_sync_log` above.
