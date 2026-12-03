# Feature Spec — `F-DRAFT-01`

> **Status: draft.** Written by Ada (sub-agent mode, for Lex) on 2026-12-02; refined 2026-12-02 (revision 2). Nothing is approved. Nothing was built, run, committed or synced.
> **Placeholder ID.** `F-DRAFT-01` is a placeholder: ADO is not configured, so no real ADO work-item ID exists. Rename the file and the references to the real ID once the ADO Feature exists.
> Status lifecycle: `draft → requirements_approved → design_approved → implemented → archived`.
> **Revision 2** grounds the child Stories in the source code and adds the Open decisions table below. Every AC that follows a recommended default is marked `[PROPOSED DEFAULT, Qn: awaiting Tech Lead]`; every AC added because of something the code showed is marked `[NEW FROM CODE, Nn: scope awaiting Tech Lead]`.

---

## id
- **level**: `feature`
- **ado_id**: `F-DRAFT-01` (placeholder; no ADO item exists. Real ID: unknown)
- **parent_epic**: `null` — no Epic exists on this project. Tech Lead to confirm stand-alone, or name an Epic (Q12)
- **tech_lead**: `<unset — not filled in agent.md §12.1; Tech Lead to provide handle>`
- **architect**: `<unset>`
- **status**: `draft`
- **revision**: 2 (1 = initial draft)
- **child_stories**: `US-DRAFT-01`, `US-DRAFT-02`, `US-DRAFT-03`, `US-DRAFT-04`

---

## Phase 01 — Required at Requirements approval

### summary
Payments and transfer integrity. A customer's money must move exactly once, only when the movement is valid, and only when the payment provider's confirmation is genuine. Today (confirmed from code, see the child Stories' `code_facts`) a forged webhook can mark a payment COMPLETED (C-1), a client retry or Kafka redelivery can credit a receiver twice (C-2), a failed Kafka listener drops the event and a failed transfer can leave the sender debited with no record (C-3), and a transfer to oneself or to a missing, blocked or closed account is not rejected before the debit (C-7).

A Feature-level spec exists because the four gaps share one outcome ("money moves once, validly, and is never silently lost") and cross three services (payment-service, transaction-service, account-service), fraud-detection-service's listener, and the Kafka boundary between them. They share a failure vocabulary (what is rejected, what is retried, what is dead-lettered) that the Stories must agree on.

Scope is **demo scope**: this is a demo project, not a production bank. Controls are sized for a convincing, correct demo, not for regulatory or production-scale operation. Anything heavier is listed under `out_of_scope`.

**Vertical-slice check.** The Stories are grouped by the user outcome "a transfer or payment is applied correctly, exactly once", cutting through REST entry, business validation, persistence and the event bus across several services. They are not grouped by one technical layer. Flag for the Tech Lead: US-DRAFT-01 (webhook) is on a different flow (payment) than the other three (transfer). The code shows that a COMPLETED payment does not credit any account today (US-DRAFT-01 F8), so the payment path is only loosely coupled to the transfer path. Ada recommends keeping it here (Q9); the Tech Lead may move it to its own Feature.

**AC conventions used by all four Stories.** (1) GIVEN/WHEN/THEN, each AC one outcome. (2) A rejection AC asserts the status and that no stored state or event changed; that is one outcome, "rejected without effect". (3) Where the code already defines a status, the AC uses it; where it defines none, the status and error code are a proposal (Q7). (4) AC IDs from revision 1 survive where the AC survives; splits use a letter (AC-1a). The old-to-new map is in each Story's `spec_sync_log`.

### user_journey
```
1. Customer starts a transfer; the system validates it before any money moves     (US-DRAFT-04)
2. A client retry of the same transfer returns the original result, no second debit (US-DRAFT-02)
3. The debit, the transaction record and the event are recorded together, or the
   debit is reversed; a failed event is retried, then dead-lettered, never dropped   (US-DRAFT-03)
4. The receiver is credited exactly once, even if the event is delivered twice       (US-DRAFT-02, US-DRAFT-03)
5. Customer pays through Razorpay; only a correctly signed provider callback marks
   the payment COMPLETED, and a repeated callback changes nothing                    (US-DRAFT-01)
```

### child_stories

| Story | Title | Scope | Gap | ACs rev 1 -> rev 2 |
|---|---|---|---|---|
| `US-DRAFT-01` | Verify Razorpay webhook signature | payment-service rejects unsigned or wrongly signed webhooks; replay-safe | C-1 | 6 -> 14 |
| `US-DRAFT-02` | Idempotent transfers and credits | A repeated transfer request and a redelivered `transaction.completed` event do not move money twice; verify-OTP cannot refund a completed transfer | C-2 | 7 -> 14 |
| `US-DRAFT-03` | Reliable event handling and transfer atomicity | Retry, dead-letter, no silent drop; no debit without a saved, published transaction. **Proposed split in two (Q11)** | C-3 | 8 -> 19 |
| `US-DRAFT-04` | Transfer validation | Same-account, receiver and sender existence and status, amount and funds rejected before any debit; account-service refuses bad amounts | C-7 | 9 -> 20 |

### in_scope
- The four gaps above, at demo scope.
- Tests for every AC (FP-11: code ships with tests in the same change).

### out_of_scope
- Authentication, ownership checks, service identity (already specified in `requirement-auth-identity.md`; this Feature must not weaken or duplicate it).
- Daily transaction limit enforcement (C-6), payment refund and ledger link (C-8), real notification delivery (C-4, including the OTP appearing in the notification log), transaction history (C-5).
- Double-entry ledger, reconciliation, general concurrency control on balances (I-5, I-7: re-rated Low / Out of scope for the demo). Concurrent duplicates of one idempotency key are in scope (US-DRAFT-02 AC-6).
- Multi-currency (currency stays implicit; Q8).
- Automatic recovery of a transaction left PROCESSING after its event is dead-lettered (N-4): manual recovery from the dead-letter record is the demo default.
- Production-grade operations: broker clustering, dead-letter replay tooling or dashboards.

### definition_of_done (feature-level)
```
[ ] US-DRAFT-01 to US-DRAFT-04 are each design_approved or merged
[ ] Each AC of each child Story has at least one passing automated test, mapped in its test_preview
[ ] A cross-service integration test shows: a duplicate transaction.completed event credits the receiver once
[ ] A cross-service integration test shows: a failed Kafka publish leaves the sender's balance unchanged
[ ] A test posts a webhook with no signature and with a wrong signature and asserts the payment status is unchanged
[ ] A test posts the same valid payment.captured webhook twice and asserts one payment.completed event in total
[ ] A test shows a transfer rejected for each validation reason leaves the sender's balance and the transaction table unchanged
[ ] Coverage on changed lines >= 80% (agent.md §6 default) for the changed services
[ ] No new SAST finding of severity >= Medium
[ ] No new dependency added without an accepted ADR
[ ] docs/api/openapi.yaml updated and lint-clean for every changed endpoint
[ ] ADO sync-back performed at each status transition (blocked until ADO is configured)
```

### test_dependency_note (flag for Phase 02, not decided here)
None of the four services has a `src/test` folder, and no pom contains a Kafka test library (`spring-kafka-test`, Testcontainers) or an in-memory database (verified by directory listing and grep of the poms). The Kafka integration tests in the DoD above will need a test library that is not yet a dependency. Under the project rule a test library also needs an accepted ADR before the build file is edited. Aldo should raise that ADR at Phase 02, or the Tech Lead should choose an approach that needs no new library (for example mock-based listener tests only). Unknown until then.

---

## Open decisions (Q1 to Q12)

Ada's recommended default for each, with a one-line reason. Every AC that follows a default carries its `[PROPOSED DEFAULT, Qn: awaiting Tech Lead]` marker. The Tech Lead accepts or flips each row; a flipped row means Ada rewrites the marked ACs. Status stays "pending Tech Lead" until then.

| Q | Decision | Proposed default | Reason | Marked ACs | Former OQ | Status |
|---|---|---|---|---|---|---|
| Q1 | Webhook secret missing at startup | Fail startup (absent or blank) | One clear, testable outcome; a running service that rejects everything hides a misconfiguration | US-DRAFT-01 AC-8 | US-01 OQ-1 | pending Tech Lead |
| Q2 | Response to a valid webhook that needs no action (replay, unknown order id, unhandled event type) | 200 acknowledge, no state change, no event | The provider retries on non-2xx; acknowledging avoids retry storms and matches today's behaviour (200) | US-DRAFT-01 AC-9, AC-11, AC-12 | US-01 OQ-2 | pending Tech Lead |
| Q3 | Idempotency on transfer | Key required (400 when absent or blank); replay returns 200; key scoped per sender; credit and deduct duplicate check keyed by transaction id | An optional key leaves the double-debit hole open; the credit event already carries the transaction id | US-DRAFT-02 AC-2a, AC-5, AC-9, AC-10 | US-02 OQ-1, OQ-2 | pending Tech Lead |
| Q4 | Publish failure after the debit | Reverse the debit and mark the transaction FAILED (not the outbox) | Simplest for a demo: no new table, poller or dependency. Cost: the send result must be observed (sending is async today), the reversal itself can fail (AC-13), and the reversal must not rely on Kafka. The outbox would give eventual delivery but needs a table, a publisher job and likely an ADR | US-DRAFT-03 AC-12a/b/c, AC-13, AC-14a/b | US-03 OQ-1 | pending Tech Lead |
| Q5 | Which listeners get retry and a dead-letter topic | The five money-moving listeners (account: `transaction.completed`, `fraud.detected`; transaction: `verification.required`, `fraud.check.clean`; fraud-detection: `transaction.initiated`). notification-service keeps log-and-continue | Notifications are stubs that only log, and their payloads include the OTP, so parking them adds exposure and no money safety | US-DRAFT-03 AC-3, AC-8, AC-9 | US-03 OQ-2 | pending Tech Lead |
| Q6 | Retry count and delay | 3 attempts in total, 1 second apart; permanent failures (bad payload, unknown account) go straight to dead-letter | Enough to show recovery in a demo without long waits; poison events must not stall the listener | US-DRAFT-03 AC-1, AC-6 | US-03 OQ-3 | pending Tech Lead |
| Q7 | Keep the sender, amount and funds ACs in US-DRAFT-04, and the status and error codes | Keep. Codes: SAME_ACCOUNT, INVALID_AMOUNT (400); SENDER_NOT_FOUND, RECEIVER_NOT_FOUND (404); SENDER_NOT_ACTIVE, RECEIVER_NOT_ACTIVE, INSUFFICIENT_FUNDS (422) | The checks already exist but surface as 500; the ACs fix the contract the user sees. The code defines no codes (no `@ControllerAdvice`), so these are proposals | US-DRAFT-04 AC-5, AC-6, AC-7, AC-11, AC-14a/b | US-04 OQ-1 | pending Tech Lead |
| Q8 | Currency | Out of scope (INR implicit) | Currency is not modelled; I-12 re-rated out of scope for the demo | none (exclusion) | US-04 OQ-2 | pending Tech Lead |
| Q9 | Keep US-DRAFT-01 in this Feature | Keep | Same integrity outcome; avoids a one-Story Feature. Note it is loosely coupled (a COMPLETED payment credits nothing today) | n/a | Feature OQ-3 | pending Tech Lead |
| Q10 | Stories or bugfix path | Stories | Traceability and ACs per defect; the bugfix path needs the same work items | n/a | Feature OQ-4 | pending Tech Lead |
| Q11 | Split US-DRAFT-03 | Split into (A) listener reliability and (B) transfer atomicity. Not applied; the file stays one Story until decided | 19 ACs across two independent groups exceeds a sensible Story; the groups share no AC | US-DRAFT-03 (all) | gap_analysis note | pending Tech Lead |
| Q12 | Parent Epic, Tech Lead and architect handles, ADO project | Stand-alone Feature with no Epic for the demo; Tech Lead supplies the handles and the ADO project | No Epic exists; a one-off Epic adds nothing for a demo. The ADO project is never guessed | all `tech_lead` / `owner` / `ado_id` | Feature OQ-1, OQ-2 | pending Tech Lead |

### Findings from the code that the gap report did not list (decisions needed on scope)

| N | Finding | Evidence | Where it is in the specs |
|---|---|---|---|
| N-1 | Calling verify-OTP on a transaction that is already COMPLETED (or has no OTP) refunds the sender although the receiver was credited: money is created. | `TransactionService.java:99-114`, `:135-162` | US-DRAFT-02 AC-12 |
| N-2 | A blanket "reject credit to a non-ACTIVE account" would break the wrong-OTP refund, which credits a sender who has just been blocked. | `TransactionService.java:164-178`; `AccountService.java:99-106`, `:124-134` | US-DRAFT-04 AC-16, AC-17 |
| N-3 | A `payment.failed` webhook overwrites a COMPLETED payment with FAILED. | `PaymentService.java:127-146` | US-DRAFT-01 AC-10 |
| N-4 | A lost or dead-lettered `transaction.initiated` or `fraud.check.clean` event leaves the transaction PROCESSING with the sender debited; nothing refunds it. | `TransactionService.java:60`, `:206-211` | No AC (out of scope by default); US-DRAFT-03 gap_analysis |
| N-5 | account-service `deduct` and `credit` accept zero or negative amounts; a negative deduct adds money. | `AccountController.java:57-72`; `AccountService.java:80-106` | US-DRAFT-04 AC-15a/b |
| N-5b | The transfer amount has no scale or range limit although the stored column is 15 digits, 2 decimals. | `TransferRequest.java:23-25`; `Transaction.java:29-30` | US-DRAFT-04 AC-10 |
| N-6 | A second publish point: `transaction.completed` is sent after the row is saved COMPLETED; if the send fails the receiver is never credited. | `TransactionService.java:180-197` | US-DRAFT-03 AC-14a/b |
| N-7 | A dead-letter record of an OTP event would hold the OTP in clear. | `TransactionEventConsumer.java:71-76` | Reason for Q5 (notification excluded) |

### Contradictions with `docs/missing-features-gap-analysis.md`
- C-1: the report frames the forged webhook as a money risk. In the code a COMPLETED payment credits no account (US-DRAFT-01 F8); the harm is a false status and a false alert. The control is still required.
- C-2: the report lists retry and redelivery as the double-credit paths. A third path exists with no retry at all (N-1).
- C-3: the report names the transfer's single send. There are two publish points that lose money (N-6) and a stuck-transaction consequence of dead-lettering (N-4).
- C-7: the report implies sender status and funds are unchecked. They are checked in account-service (as a 500); the unchecked parts are same-account, receiver existence and receiver status, and a missing receiver means money is lost (not only "not rejected").

---

## Phase 02 — Required at Design approval

### shared_security_posture
`pending_design`

### shared_data_model_intent
`pending_design`

### shared_api_intent
`pending_design`

### feature_level_adrs
`pending_design`

### dependencies (feature-level)
`pending_design`

### test_strategy (feature-level)
`pending_design`

---

## effort_tracking
```yaml
effort_tracking:
  - phase: requirements
    buddy: Ada
    estimated_hours: 3      # Ada's estimate for the Feature plus four Stories; first spec set on this project, so low confidence
    actual_hours:
    started: 2026-12-02
    completed:
  - phase: requirements (refinement, revision 2)
    buddy: Ada
    estimated_hours: 1      # Feature file, Open decisions table and the findings; Stories logged in their own files. Low confidence
    actual_hours:
    started: 2026-12-02
    completed:
```

## ado_sync_log
Append-only.

```
2026-12-02  NOT SYNCED — ADO is not configured (agent.md §12.1 ADO organization and ADO project are
            placeholders; project-setup.json has no mcp_servers). Placeholder ID F-DRAFT-01.
            Sync is pending until ADO exists. No status change made; spec remains draft.
2026-12-02  Revision 2: still NOT SYNCED (ADO not configured). Status remains draft.
```

## spec_sync_log
Append-only.

```
2026-12-02  Rev 1: Initial draft by Ada for Tech Lead review. Gap source: docs/missing-features-gap-analysis.md C-1, C-2, C-3, C-7.
2026-12-02  Rev 2: Refined by Ada (for Lex) after reading the source of payment-, account-, transaction-,
            fraud-detection- and notification-service. Added: AC conventions, the Open decisions table Q1-Q12
            with proposed defaults (all "pending Tech Lead"), the findings table N-1..N-7, the contradictions with
            the gap report, the test-dependency note, two DoD items, the AC counts per Story. Open questions OQ-1..OQ-4
            replaced by Q9, Q10, Q12 (and Q11 added). Child Stories refined: AC counts 6->14, 7->14, 8->19, 9->20.
            Phase 02 fields remain pending_design. No status change. Nothing committed or pushed.
```

## open_questions
Superseded by the Open decisions table above (Q1 to Q12). Former mapping: OQ-1 and OQ-2 -> Q12; OQ-3 -> Q9; OQ-4 -> Q10.
