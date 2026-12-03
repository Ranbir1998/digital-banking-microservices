# Missing Features Gap Analysis

> **Status: draft** · Written by Ada (sub-agent mode, for Lex) · 2026-12-02 · Read-only analysis. Nothing was built, run, committed or synced.
> Not a spec. It does not change any spec status and carries no ADO sync (ADO is not used on this project, see `docs/brownfield-missing-requirements.md`).

## 1. Basis and limits

- **No approved spec baseline.** `specs/` is empty. The only approved requirement texts are the two root files `requirement.md` (credit card details API) and `requirement-auth-identity.md` (authentication and identity), both marked `requirements_approved` and neither `design_approved`. No spec IDs (`US-####`, `F-####`) exist yet, so none are invented here. Row numbers (C-n, I-n) are local to this report.
- `docs/api/openapi.yaml` is an empty scaffold (`paths: {}`), so there is no API contract to compare against. The implemented endpoints below come from the controllers.
- Read: all `src/main` Java and `application.yml` of the six services, `docker-compose.yml`, `.env.example`, all six `pom.xml` (dependency names only), `README.md`, `docs/*.md`, `product-context.md` (an unfilled template), both requirement files, `docs/integrations.md`, and the ADR file list.
- **Not verified (unknown):** runtime behaviour (nothing was built or run); the Dockerfiles; the contents of `.env` (not read); the README claim that an end-to-end transfer and payment integration "Passed"; whether any test exists outside `src/test` (no `src/test` directory and no `*Test*.java` found, `framework/` excluded); contents of ADR-0002 to ADR-0006 beyond their titles; `docs/ops/gate-config.md`.
- Severity is the analyst's judgement for a retail bank (High = money, security or regulatory exposure, or a promised feature missing; Med = expected product or operability capability; Low = nice to have). It is not a Tech Lead decision.

## 2. What exists today (confirmed from code)

| Service | Implemented |
|---|---|
| account-service | `POST /api/v1/accounts`, `GET /{n}`, `GET /{n}/balance`, `PUT /{n}/block`, `PUT /{n}/deduct`, `PUT /{n}/credit`; Kafka listeners `transaction.completed` (credit receiver) and `fraud.detected` (block account). Statuses ACTIVE/BLOCKED/CLOSED; types SAVINGS/CURRENT/FIXED_DEPOSIT. |
| transaction-service | `POST /transfer`, `GET /{id}`, `GET /account/{n}` (sender side only), `POST /{id}/verify?otp=`; SAGA with OTP step; Kafka producers/consumers. |
| payment-service | `POST /create-order` (Razorpay order), `POST /webhook`; publishes `payment.completed` / `payment.failed`. |
| fraud-detection-service | Kafka consumer only. Three rules: velocity (5 per 60 s), amount over 3x running average, amount over 90% of balance. No REST. |
| notification-service | Kafka consumers only; every alert is written to the log (`sendAlert` logs). No REST. |
| api-gateway | Three routes with Redis IP-keyed rate limiting. Actuator `health,info,gateway`. |

## 3. Already specified but not built (tracked elsewhere, not re-counted as new gaps)

| Item | Where specified | State |
|---|---|---|
| Authentication, customer identity, ownership checks, service identity, per-customer rate limit, auth audit | `requirement-auth-identity.md`, ADR-0001..0006 | `requirements_approved`; ADRs partly accepted (ADR-0001 accepted, production IdP D-1b open); no code, no `design_approved`. |
| Read-only credit card details API | `requirement.md` | `requirements_approved`; blocked on the auth story; 14 open questions. |

## 4. Confirmed missing (cited evidence)

| # | Missing feature | Service | Evidence (file or doc cited) | Severity | Suggested next spec level |
|---|---|---|---|---|---|
| C-1 | Webhook signature verification. `razorpay.webhook-secret` is configured but never read, so anyone can post a forged `payment.captured` and mark a payment COMPLETED. | payment-service | `payment-service/src/main/resources/application.yml` line 29 defines it; grep finds no use in any `.java` file; `PaymentController.handleWebhook` takes a raw `Map` with no header check. Auth story AC-7 and OQ-10 assume this protection exists. | High | Story |
| C-2 | Idempotency on money-moving calls. Transfer, `deduct`, `credit` and the Kafka credit listener have no idempotency key or duplicate check. A client retry or Kafka redelivery of `transaction.completed` credits the receiver twice. | transaction-service, account-service | `TransactionController.transfer` and `TransferRequest` (no key field); `AccountService.consumeTransactionCompleted`/`creditBalance`; `Transaction.referenceNumber` is a random UUID generated server-side, not a client key. | High | Feature |
| C-3 | Reliable event handling: retry, dead-letter topic, outbox. Every Kafka listener catches `Exception` and only logs. A failed credit, block or fraud check is dropped. In `transfer`, the sender is debited before the transaction row and the Kafka send, with no rollback if either fails. | account-, transaction-, fraud-, notification-service | `AccountService.consumeTransactionCompleted` and `consumeFraudDetected`; both `TransactionEventConsumer` classes; `TransactionService.transfer` (deduct first, then save, then `kafkaTemplate.send`). README "Planned Improvements" lists only "Resilience testing for asynchronous event processing". | High | Feature |
| C-4 | Real notification delivery (email, SMS, push). `sendAlert` only writes log lines. `spring-boot-starter-mail` is a dependency but unused (no `JavaMailSender`, no `spring.mail` config). OTP text is logged in clear. | notification-service | `NotificationService.sendAlert`; `notification-service/pom.xml` (mail starter); grep for `JavaMailSender`/`spring.mail` finds nothing. README says "Event-driven transaction notifications". | Med (was High; demo scope, see Section 9) | Feature |
| C-5 | Customer-facing transaction history and statements: receiver-side history, filters (date, type, status), pagination, statement or export. History returns only transfers where the account is the sender, unbounded. | transaction-service | `TransactionRepository.findBySenderAccountNumberOrderByCreatedAtDesc` used by `getTransactionHistory`; `TransactionController` has no query params or paging; README lists "Transaction history" only. | Med (was High; demo scope, see Section 9) | Feature |
| C-6 | Enforcement of the daily transaction limit. The limit is stored and returned but never checked in deduct or transfer. | account-, transaction-service | `Account.dailyTransactionLimit` and `AccountService.createAccount` set it; the only other references are the DTO and `mapToResponse`; `deductBalance` and `transfer` do not read it. | Med (was High; demo scope, see Section 9) | Story |
| C-7 | Transfer business validation: sender and receiver may be the same account; receiver existence and status are not checked before debit; a CLOSED or BLOCKED receiver is not rejected; currency is not modelled. | transaction-service, account-service | `TransactionService.transfer` (only calls `deductBalance`); `TransferRequest` (two strings and an amount); `AccountService.creditBalance` has no status check; `AccountStatus.CLOSED` exists but no operation sets it. | High | Story |
| C-8 | Payment lifecycle: no query of payment status or history, no cancel or refund (`PaymentStatus.REFUNDED` exists, nothing sets it), no linking of a completed payment to a ledger movement. `payment.completed` is consumed only by notification-service, so no account balance changes. Amount converted with `.intValue()` (overflow and sub-paisa truncation). | payment-service | `PaymentController` has only two endpoints; `PaymentStatus.REFUNDED`; README consumer table lists only Notification for `payment.completed`; `PaymentService.createPaymentOrder`. | Med (was High; demo scope, see Section 9) | Feature |
| C-9 | Global error handling and a standard error contract. No `@ControllerAdvice`; services throw `RuntimeException`, so callers get generic 500s, and the duplicate-email error echoes the email. | all REST services | grep for `ControllerAdvice`/`ExceptionHandler` returns nothing; `AccountService.createAccount`; `requirement.md` F7 and NFR-7; `requirement-auth-identity.md` A15F. | Med | Story |
| C-10 | Database schema migrations. All services use `ddl-auto: update`; no Flyway or Liquibase. Services connect to MySQL as `root`. | account-, transaction-, payment-service | `*/application.yml`; `requirement-auth-identity.md` A12F, A13F; ADR-0004 (schema migration approach) exists. | Med | Story (enabler Task) |
| C-11 | Automated tests. No `src/test` directory and no test class in any service. README itself says the flow "has not yet been validated through end-to-end testing". | all | No `src/test` found; README "Planned Improvements" (integration testing); `docs/api-documentation.md` "API Verification Status". | High | Epic (quality) with Stories per service |
| C-12 | CI/CD pipeline. No `.github/workflows`, no `azure-pipelines.yml`. | repo | `.github/` holds only agent files; README "Planned Improvements" (CI/CD automation). Rex owns this (enablement work). | Med | Task (Rex, enabler) |
| C-13 | API contract. `docs/api/openapi.yaml` is empty; `docs/api-documentation.md` says transaction, payment, fraud and notification routes "require confirmation". | repo | `docs/api/openapi.yaml`; `docs/api-documentation.md`. | Med | Story |
| C-14 | Observability: distributed tracing, metrics, centralised logs, correlation IDs. Actuator exposes only `health,info`; no micrometer, tracing or logging config; `show-sql: true` is on in three services. | all | All `application.yml`; `pom.xml` grep for micrometer, zipkin, opentelemetry finds nothing; README "Planned Improvements" (tracing, monitoring). | Med | Feature |
| C-15 | Resilience on synchronous calls: timeouts, retries, circuit breaker for Feign calls to account-service and for Razorpay. | transaction-, fraud-service, payment-service | Feign clients in `transaction-service/.../client` and `fraud-detection-service/.../client` have no fallback; no `resilience4j` in any `pom.xml`; fraud check runs a Feign call per event. | Med | Story |
| C-16 | Fraud service has no operator surface and weak rules: no REST API, no rule management, no case review queue, no blocklist, no device or geo signals; the running average is a two-point moving average that never decays. Rules are three hard-coded checks. | fraud-detection-service | `FraudDetectionService.performFraudChecks`, `isAmountSuspicious`; only Kafka consumer, no controller; README "Enhanced fraud risk scoring" listed as planned. | Med | Feature |
| C-17 | Account lifecycle beyond create and block: unblock, close, update profile (email, phone, name), list accounts of a customer, and block by a staff role. Closing is a status with no operation. | account-service | `AccountController` (six endpoints only); `AccountStatus.CLOSED` unused. `requirement-auth-identity.md` out-of-scope list excludes profile UI but not the API. | Med | Feature |
| C-18 | Gateway hardening: auth filter (specified, not built), TLS, CORS at the gateway, null-guard in the rate-limit key resolver, `gateway` Actuator endpoint exposed, all service ports published to the host. | api-gateway, docker-compose | `RateLimiterConfig` (no null check); `api-gateway/application.yml` (`include: ...gateway`); `docker-compose.yml` publishes 8081 to 8085; `payment-service/.../CorsConfig` allows `*`; auth story A2F, A3F, A8F, A10F, A11F. | High | Covered by the auth story (Section 3) for auth; separate Story for TLS and CORS |
| C-19 | Documentation drift. README and `docs/transaction-flow.md` name the topic `fraud.check.result` and show `fraud.detected` published by the fraud service; the code uses `fraud.check.clean`, `verification.required`, `transaction.otp.generated`, `transaction.refunded`, `payment.failed`, and `fraud.detected` is published by transaction-service after a wrong OTP. README says an end-to-end transfer "Passed" while `docs/api-documentation.md` says it was not functionally tested. | docs | `README.md` Kafka topics table and verification table; `docs/api-documentation.md` last section; `FraudDetectionService`, `TransactionService` topic constants. | Low | Task |
| C-20 | OTP handling quality: OTP generated with `Math.random()`, no attempt counter (one wrong OTP blocks the account and refunds), OTP carried in a Kafka event in clear, and the format `%06d` of a value 100000..999999 is redundant. Redis key lacks a separator (`verification:otp<id>`). | transaction-service | `TransactionEventConsumer.consumeVerificationRequired`; `TransactionService.verifyOTP`, `blockAccountAndCompensate`. | Med | Story |

## 5. Inferred / typical digital-bank gaps (not stated in any repo document)

These are not promised by any file read. They are what a retail digital bank typically needs. Each is a candidate for product discussion, not a defect.

| # | Missing feature | Service | Basis | Severity | Suggested next spec level |
|---|---|---|---|---|---|
| I-1 | Customer registration, KYC/AML onboarding and a Customer entity (the auth story excludes sign-up and treats a customer model as a design option, ADR-0003). | new or account-service | Typical bank; `requirement-auth-identity.md` out of scope, OQ-8. | Out of scope (was High) | Epic |
| I-2 | Cards beyond the read-only credit card view: issue, activate, block/freeze, limits, PIN, debit cards. | new card capability | `requirement.md` out of scope list; typical bank. | Out of scope (was Med) | Epic |
| I-3 | Beneficiary (payee) management with cooling-off and per-payee limits. | transaction-service | Typical bank; transfers take a raw account number. | Low (was Med) | Feature |
| I-4 | Scheduled and recurring transfers, standing instructions. | transaction-service | Typical bank. | Out of scope (was Med) | Feature |
| I-5 | Double-entry ledger, general ledger, reconciliation with Razorpay and end-of-day settlement. Balance is a single mutable column. | account-, payment-service | `Account.balance`; typical bank. | Out of scope (was High) | Epic |
| I-6 | Interest accrual, fees and charges, fixed-deposit maturity handling (`FIXED_DEPOSIT` type exists with no behaviour). | account-service | `AccountType.FIXED_DEPOSIT`; typical bank. | Out of scope (was Med) | Feature |
| I-7 | Concurrency control on balances (optimistic version or row lock): `Account` has no `@Version` and updates are read-modify-write. | account-service | `Account.java`, `AccountService.deductBalance`. Behaviour under load: unknown, not tested. | Low (was High) | Story |
| I-8 | Admin / back-office operations: staff roles, account review, unblock, fraud case handling, dispute and chargeback handling. | all | Typical bank; auth story lists a staff role only as an assumption (OQ-9). | Low (was Med) | Epic |
| I-9 | Immutable audit trail of financial and admin actions (beyond the auth-event audit in the auth story), with retention. | all | `requirement.md` OQ-8 notes nothing audits today; typical bank and regulatory need. | Low (was High) | Feature |
| I-10 | Customer preferences for notifications (channels, opt-out, templates, localisation) and in-app inbox. | notification-service | Depends on C-4. | Out of scope (was Low) | Feature |
| I-11 | Regulatory reporting and data protection: PII encryption at rest, data retention and erasure, consent. Email, phone and name stored in clear. | account-service | `Account.java`; typical bank. | Out of scope (was Med) | Epic |
| I-12 | Multi-currency and FX. Currency is hard-coded INR in payments. | payment-, account-service | `PaymentService` literal "INR"; `requirement.md` A4. | Out of scope (was Low) | Epic |
| I-13 | Pagination, sorting and search on any list endpoint, and API versioning policy beyond `/v1`. | all | Related to C-5. | Low (was Low) | Story |
| I-14 | Environment and operations: secrets manager, Kafka topic provisioning (auto-create is on), backup and restore, health and readiness probes per service, non-root DB users. | platform | `docker-compose.yml` (`KAFKA_AUTO_CREATE_TOPICS_ENABLE`, root DB user, `redis:latest`); Rex's area. | Low (was Med) | Task (Rex) |
| I-15 | Fraud: customer-confirmable alerts, step-up beyond OTP (device binding), and unblock flow after a fraud block. A wrong OTP blocks the account with no self-service or staff unblock path. | fraud-, account-service | `TransactionService.blockAccountAndCompensate`; no unblock endpoint (C-17). | Low (was Med) | Feature |

## 6. Top 10 by priority (analyst view)

1. C-1 Webhook signature verification absent (forgeable payment completion).
2. C-18 / Section 3 Authentication absent; every money endpoint open (specified, not built).
3. C-2 No idempotency on transfers or credit events (double credit).
4. C-3 Swallowed Kafka errors and no outbox/DLQ (lost credits, stuck SAGA).
5. C-7 Missing transfer validation (same-account, receiver checks).
6. C-6 Daily limit stored but not enforced.
7. C-11 No automated tests anywhere.
8. C-4 Notifications are log lines only.
9. C-8 Payments have no status query, refund or ledger effect.
10. C-5 History is sender-only, unpaged, with no statements.

## 7. Open questions

1. Is the README "Passed" end-to-end result real (who ran it, when)? It conflicts with `docs/api-documentation.md`. Unknown until confirmed.
2. Is this system meant to be a production bank or a reference or demo platform? It changes the severity of I-1, I-5, I-9 and I-11.
3. Who is the Tech Lead and owner, and which Epic or Feature will parent the follow-up specs? (Same as `requirement.md` OQ-14.)
4. Should the idempotency, DLQ/outbox and webhook-signature items (C-1 to C-3) be raised as defects against the existing code (`bugfix/` path) or as new Stories? Both need a work item, and ADO is not connected.
5. Are the Dockerfiles and the real `.env` consistent with the findings (for example `docker-compose` passes `RAZORPAY_KEY_ID`, but `application.yml` hard-codes `rzp_`)? Not verified.
6. Which of the inferred gaps (Section 5) are in scope for this product? Ada will draft Epic or Feature specs only for the ones the Tech Lead confirms.

## 8. Findings to log in `docs/deferred-work.md` (offered, not written)

Lex's brief was read-only, so nothing was written there. Candidates: C-1 (webhook), C-2 (double credit), C-3 (silent loss), C-20 (OTP with `Math.random()`), CORS `*`, `show-sql: true`, `redis:latest`.

## 9. Demo-scope re-rating

> Added 2026-12-02 by Ada (for Lex) at the Tech Lead's request. The project is a **demo**, not a production bank (this answers open question 2 for the purposes of this re-rating; the Tech Lead has not confirmed it in a spec). Draft judgement, not a Tech Lead decision. Nothing built or approved.

**Inferred gaps (I-n).** Each is now Low or Out of scope. The Severity cell in Section 5 shows the new rating and the old one.

| # | New rating | One-line reason |
|---|---|---|
| I-1 | Out of scope | Demo has no real customers; identity model is covered by the auth story and ADR-0003 |
| I-2 | Out of scope | Product expansion, not integrity of the demo flows |
| I-3 | Low | Nice-to-have; raw account numbers suffice for a demo |
| I-4 | Out of scope | Scheduling is a product extension, not needed to demo a transfer |
| I-5 | Out of scope | Production accounting and Razorpay reconciliation; a demo does not settle real money |
| I-6 | Out of scope | No behaviour is needed for FIXED_DEPOSIT in a demo |
| I-7 | Low | Single-user demo load; races are unlikely, revisit if a load demo is planned (US-DRAFT-02 covers duplicates only) |
| I-8 | Low | A demo needs at most one staff action; auth story lists staff role as an assumption |
| I-9 | Low | Regulatory audit retention is not a demo need; log-based traceability is enough |
| I-10 | Out of scope | Depends on C-4, itself demo-optional |
| I-11 | Out of scope | Compliance regime does not apply to a demo with synthetic data |
| I-12 | Out of scope | INR only is acceptable for a demo |
| I-13 | Low | Cosmetic for demo data volumes |
| I-14 | Low | Ops hardening is Rex-owned; only needed if the demo is hosted beyond a laptop |
| I-15 | Low | Self-service unblock is polish; staff can unblock in the database for a demo |

**Confirmed gaps (C-n).** Unchanged unless listed. Changed, with the old rating in the Section 4 cell:

| # | Old | New | Reason |
|---|---|---|---|
| C-4 | High | Med | Log-only alerts are acceptable to demo the event flow; real delivery is optional |
| C-5 | High | Med | Sender-side history is enough for a demo; statements and paging are polish |
| C-6 | High | Med | A daily limit is a visible rule but not an integrity defect for a demo |
| C-8 | High | Med | Refund and ledger link are extensions; the payment path itself is covered by C-1 |

C-1, C-2, C-3 and C-7 stay High: they are the integrity defects in the demo's core money flows and are drafted as `F-DRAFT-01` (`specs/`). C-11 (no tests) and C-18 (gateway hardening, mainly the auth story) stay as rated.

## Revision History

| Rev | Date | Author | Summary of changes |
|-----|------|--------|--------------------|
| 1.0 | 2026-12-02 | Ada (for Lex) | Initial draft: 20 confirmed gaps with cited evidence, 15 inferred gaps, top 10, open questions. Read-only; no code run. |
| 1.1 | 2026-12-02 | Ada (for Lex) | Added Section 9 demo-scope re-rating: I-1..I-15 set to Low or Out of scope; C-4, C-5, C-6, C-8 lowered High to Med. Specs F-DRAFT-01 and US-DRAFT-01..04 drafted for C-1, C-2, C-3, C-7. |
