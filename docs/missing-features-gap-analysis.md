# Missing Features Gap Analysis

> **Status: draft** · Rev 1.2 · Written by Ada (sub-agent mode, for Lex) · rev 1.0 on 2026-12-02, re-verified 2026-12-03 · Read-only analysis. Nothing was built, run, committed or synced. Not compiled, tests not run.
> Not a spec. It does not change any spec status and carries no ADO sync (ADO is not used on this project, see `docs/brownfield-missing-requirements.md`).

## 1. Basis and limits

- **No approved spec baseline.** `specs/` is empty. The only approved requirement texts are the two root files `requirement.md` (credit card details API) and `requirement-auth-identity.md` (authentication and identity), both marked `requirements_approved` and neither `design_approved`. No spec IDs (`US-####`, `F-####`) exist yet, so none are invented here. Row numbers (C-n, I-n) are local to this report.
- `docs/api/openapi.yaml` is an empty scaffold (`paths: {}`), so there is no API contract to compare against. The implemented endpoints below come from the controllers.
- Read: all `src/main` Java and `application.yml` of the six services, `docker-compose.yml`, `.env.example`, all six `pom.xml` (dependency names only), `README.md`, `docs/*.md`, `product-context.md` (an unfilled template), both requirement files, `docs/integrations.md`, and the ADR file list.
- **Not verified (unknown):** runtime behaviour (nothing was built or run); the Dockerfiles; the contents of `.env` (not read); the README claim that an end-to-end transfer and payment integration "Passed"; whether any test exists outside `src/test` (no `src/test` directory and no `*Test*.java` found, `framework/` excluded); contents of ADR-0002 to ADR-0006 beyond their titles; `docs/ops/gate-config.md`.
- **Rev 1.2 re-read (2026-12-03):** every `src/main` Java file of the six services, all six `application.yml`, `docker-compose.yml`, `.env.example`, the six Dockerfiles, `.gitignore`, `pom.xml` dependency names, `docs/api/openapi.yaml`, `docs/deferred-work.md`, ADR status lines, the five draft specs (headers, AC lists, line references), README and `docs/*flow*.md` claims. Still not verified: runtime behaviour, the real `.env`, `docs/ops/gate-config.md`, ADR bodies beyond status and approval lines.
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
| Authentication, customer identity, ownership checks, service identity, per-customer rate limit, auth audit | `requirement-auth-identity.md`, ADR-0001..0006 | `requirements_approved`; ADR-0001 to ADR-0005 carry `Status: accepted` (ADR-0006 not re-read in rev 1.2; the rev 1.0 text said "partly accepted", so the ADR state has moved or was under-read); production IdP D-1b still open per ADR-0001; no auth code in any `src/main` (re-checked: no security starter in any `pom.xml`), no `design_approved`. |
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
| C-21 | **New (rev 1.2).** Verify-OTP does not check the transaction status. Calling `POST /{id}/verify` on a transaction that is already COMPLETED (no OTP in Redis, so `storedOtp == null`) runs the compensation: the sender is credited back although the receiver was already credited, so money is created. The call is also open to anyone who knows a transaction id. | transaction-service | `TransactionService.java` lines 99-114 (no status guard before the Redis lookup) and 135-149 (`compensateTransaction` credits the sender, no status check). Also drafted as N-1 in `F-DRAFT-01` / `US-DRAFT-02` AC-12, but absent from the gap report. | High | Covered by `US-DRAFT-02` AC-12 (scope awaiting Tech Lead) |
| C-22 | **New (rev 1.2).** Webhook state handling: a `payment.failed` webhook overwrites a COMPLETED payment with FAILED, and a repeated `payment.captured` re-publishes `payment.completed`. An unknown order id is only logged. | payment-service | `PaymentService.java` lines 96-125 and 127-153 (no current-status check; the `catch (Exception)` swallows errors). Drafted as N-3 and `US-DRAFT-01` AC-9 to AC-12. | Med | Covered by `US-DRAFT-01` (scope awaiting Tech Lead) |
| C-23 | **New (rev 1.2).** account-service `deduct` and `credit` accept zero or negative amounts; a negative `deduct` adds money. Only the transfer DTO has `@Positive`. | account-service | `AccountController.java` lines 57-72 (`@RequestParam BigDecimal amount`, no constraint); `AccountService.java` lines 80-106 (no sign check). Drafted as N-5 / `US-DRAFT-04` AC-15a/b. | High (money) while the account endpoints are unauthenticated | Covered by `US-DRAFT-04` AC-15 (scope awaiting Tech Lead) |
| C-24 | **New (rev 1.2).** No timeout for stuck transactions. A transaction left PROCESSING (fraud or clean event lost) or PENDING_VERIFICATION (customer never calls verify) keeps the sender debited forever. OTP expiry is detected only lazily inside `verifyOTP`. The OTP alert text promises "cancelled and amount refunded automatically", but nothing does it. | transaction-service | grep for `@Scheduled`, `@EnableScheduling`, Redis key-expiry listeners finds nothing; `TransactionService.verifyOTP` lines 110-115 is the only expiry path; `NotificationService.consumeOtpGenerated` message text; `TransactionService.java` line 60 sets PROCESSING after the debit. Related to C-3 but not covered by any draft AC (`F-DRAFT-01` N-4, out of scope by default). | High | Story (scope awaiting Tech Lead) |
| C-25 | **New (rev 1.2).** Build and container hygiene. Five of six Dockerfiles `COPY target/<name>-0.0.1-SNAPSHOT.jar`, but `target/` is git-ignored, so a fresh clone cannot `docker compose build` until each service is built with Maven; the setup docs do not mention this (grep of README and `docs/setup-guide.md` for `mvn` finds nothing). Only account-service builds inside Docker. No Dockerfile sets a non-root `USER`; no compose `healthcheck`, and `depends_on` has no readiness condition. | repo, docker-compose | `*/Dockerfile` (`COPY` lines; `grep -L USER` lists all six); `.gitignore` lines 7-8; `docker-compose.yml` (no `healthcheck`). README states "Build all six application images: Passed" without that step. | Low | Task (Rex, enabler) |
| C-26 | **New (rev 1.2).** The payment route's gateway rate limit (5 requests per second, burst 10, keyed by remote IP) also covers `/api/v1/payments/webhook`, so provider callbacks share one limit and could be throttled. | api-gateway | `api-gateway/src/main/resources/application.yml` lines 34-43 (route `Path=/api/v1/payments/**`); `RateLimiterConfig`. Whether Razorpay would hit the limit: unknown, not tested. | Low | Story (with C-1) |
| C-27 | **New (rev 1.2).** Kafka JSON deserialisation trusts all packages (`spring.json.trusted.packages: "*"`) in four services' consumer config; mitigated by `use.type.headers: false` and a default type of `HashMap`, so impact is low, but there is no payload schema or validation: a malformed or hostile event is accepted as a raw map. | account-, transaction-, fraud-detection-, notification-service | `*/src/main/resources/application.yml` (`trusted: packages: "*"`, 4 matches). Event payloads are untyped `Map<String,Object>` in every listener. | Low | Story |
| C-28 | **New (rev 1.2).** Config defaults drift from the compose wiring: the Kafka bootstrap default is `localhost:9092` (account), `localhost:29092` (transaction, fraud, notification) or `kafka:29092` (payment); DB hosts are `localhost` or `host.docker.internal`; payment `razorpay.key-id` is the literal `rzp_`. Compose overrides these through environment variables (by Spring relaxed binding, not run), so the default values only matter outside compose. | all | `*/src/main/resources/application.yml`; `docker-compose.yml` environment blocks. This partly answers rev 1.0 open question 5; runtime behaviour still unverified. | Low | Task |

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

Rev 1.2: re-ranked after the re-verification; new items marked "(new)". Demo scope is unconfirmed by the Tech Lead (Section 9).

1. C-21 (new) Verify-OTP on a COMPLETED transaction refunds the sender: money is created.
2. C-23 (new) Zero or negative amounts accepted by `deduct` / `credit`; a negative deduct adds money.
3. C-1 Webhook signature verification absent (forged payment completion; false status and alert, no account credit today).
4. C-18 / Section 3 Authentication absent; every money endpoint open (specified, not built).
5. C-2 No idempotency on transfers or credit events (double credit).
6. C-3 Swallowed Kafka errors and no outbox/DLQ (lost credits, stuck SAGA).
7. C-24 (new) No timeout for transactions stuck PROCESSING or PENDING_VERIFICATION; the promised automatic refund does not exist.
8. C-7 Missing transfer validation (same-account, receiver existence and status).
9. C-11 No automated tests anywhere.
10. C-6 Daily limit stored but not enforced.

Dropped out of the Top 10 since rev 1.1: C-4 (notifications are log lines), C-8 (payments have no status query or refund), C-5 (history is sender-only). All three remain open and rated Med.

## 7. Open questions

1. Is the README "Passed" end-to-end result real (who ran it, when)? It conflicts with `docs/api-documentation.md`. Unknown until confirmed.
2. Is this system meant to be a production bank or a reference or demo platform? It changes the severity of I-1, I-5, I-9 and I-11.
3. Who is the Tech Lead and owner, and which Epic or Feature will parent the follow-up specs? (Same as `requirement.md` OQ-14.)
4. Should the idempotency, DLQ/outbox and webhook-signature items (C-1 to C-3) be raised as defects against the existing code (`bugfix/` path) or as new Stories? Both need a work item, and ADO is not connected.
5. Are the Dockerfiles and the real `.env` consistent with the findings (for example `docker-compose` passes `RAZORPAY_KEY_ID`, but `application.yml` hard-codes `rzp_`)? Not verified.
6. Which of the inferred gaps (Section 5) are in scope for this product? Ada will draft Epic or Feature specs only for the ones the Tech Lead confirms.
7. (Rev 1.2) Is the demo-scope framing in Section 9 confirmed by the Tech Lead? It is still unconfirmed; it changes the ratings of C-4, C-5, C-6, C-8 and every I-n.
8. (Rev 1.2) Do the new gaps C-21 (verify-OTP refund), C-23 (negative amounts) and C-24 (stuck transactions) go into `F-DRAFT-01`, or into a separate Story? C-21 and C-23 are already drafted as ACs marked "scope awaiting Tech Lead"; C-24 has no AC.

## 8. Findings to log in `docs/deferred-work.md` (offered, not written)

Lex's brief was read-only, so nothing was written there. Candidates: C-1 (webhook), C-2 (double credit), C-3 (silent loss), C-20 (OTP with `Math.random()`), CORS `*`, `show-sql: true`, `redis:latest`.

## 9. Demo-scope re-rating

> Added 2026-12-02 by Ada (for Lex) at the Tech Lead's request. The project is a **demo**, not a production bank (this answers open question 2 for the purposes of this re-rating; the Tech Lead has not confirmed it in a spec, and as of rev 1.2 that is still unconfirmed). Draft judgement, not a Tech Lead decision. Nothing built or approved.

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

## 10. Re-verification (rev 1.2)

> 2026-12-03, Ada (for Lex). Each C-n was re-checked against the current files, not against the rev 1.0 text. Method: full read of every `src/main` Java file, `application.yml`, `docker-compose.yml`, the Dockerfiles and poms, plus greps across the repo (`framework/` and `target/` excluded). Nothing was built or run: **not compiled, tests not run**. "Still open" means the code as written lacks the capability, not that behaviour was observed.
> **What changed in the repo since rev 1.1:** `git log` shows no commit touching `*.java`, `*.yml`, `pom.xml` or `docker-compose.yml` after the original product commits (latest dated 2026-10-30, `15d00c8`); the only later commits are framework upgrades (`TS-FRAMEWORK-MAINT`). Product code is unchanged, so the rev 1.0 findings were expected to hold, and the re-check confirmed it.
> **Demo scope:** the Section 9 framing is kept but is **unconfirmed by the Tech Lead**.

### Status of C-1 to C-20

| # | Status | Evidence checked 2026-12-03 |
|---|---|---|
| C-1 | still open | `webhook-secret` appears only at `payment-service/src/main/resources/application.yml:29`; grep for `HmacSHA`, `X-Razorpay`, `webhookSecret` in all `.java` returns nothing; `PaymentController.handleWebhook` (lines 34-40) takes a raw `Map`, no header. |
| C-2 | still open | grep for `idempot` in `.java` and `.yml` returns nothing; `TransferRequest` has no key field (lines 17-27); `referenceNumber` is `UUID.randomUUID()` (`TransactionService.java:62`); `AccountService.consumeTransactionCompleted` (109-121) credits with no duplicate check. |
| C-3 | still open | grep for `DefaultErrorHandler`, `DeadLetter`, `RetryTopic`, `outbox`, `DltHandler` finds nothing. Every listener catches `Exception` and only logs (`AccountService` lines 118 and 131; transaction `TransactionEventConsumer` 81 and 95; fraud `TransactionEventConsumer` 33; every `NotificationService` listener). `transfer` still deducts first (line 51), saves (64), then sends (76), with no rollback. |
| C-4 | still open | `NotificationService.sendAlert` (159-168) only logs; `spring-boot-starter-mail` at `notification-service/pom.xml:43`; grep for `JavaMailSender`, `spring.mail` finds nothing; the OTP is in the logged message (`consumeOtpGenerated`). |
| C-5 | still open | `getTransactionHistory` uses `findBySenderAccountNumberOrderByCreatedAtDesc` (`TransactionService.java:90-97`); `getHistory` has no query params (`TransactionController.java:40-45`). |
| C-6 | still open | `dailyTransactionLimit` appears only in `Account.java:48`, `AccountResponse.java:24`, `AccountService.java:47` and `:166` (grep); never read in `deductBalance` or `transfer`. |
| C-7 | still open (wording refined) | `transfer` (43-80) only calls `deductBalance`; no same-account or receiver check; `creditBalance` (99-106) has no status check. Refinement from `F-DRAFT-01`: sender status and funds are checked in account-service (`AccountService.java:85-91`) but surface as a 500; a missing receiver is not rejected, so the debited amount is lost at credit time (exception swallowed at `AccountService.java:118`). |
| C-8 | still open | `PaymentController` has two endpoints; `REFUNDED` is set nowhere; `.intValue()` at `PaymentService.java:52`; `payment.completed` is consumed only by `NotificationService.consumePaymentCompleted`. |
| C-9 | still open | grep for `ControllerAdvice`, `ExceptionHandler` finds nothing; services throw `RuntimeException`; the duplicate-email message echoes the email (`AccountService.java:35-36`). |
| C-10 | still open | `ddl-auto: update` in account, transaction, payment `application.yml`; `username: root` in the same three; grep for `flyway`, `liquibase` in poms finds nothing. ADR-0004 now carries `Status: accepted` (rev 1.0 said only "exists"); no code follows it. |
| C-11 | still open | `find` for a `test` directory and for `*Test*.java` (excluding `framework/`) returns nothing; every pom has only `spring-boot-starter-test`. |
| C-12 | still open (note) | No `.github/workflows`; `.github/` holds `agents`, `copilot-instructions.md`, `instructions`, `modernize`; no root `azure-pipelines.yml`. The framework stage templates exist in `framework/pipelines/azure-pipelines*.yml` but nothing includes them. |
| C-13 | still open | `docs/api/openapi.yaml` is `paths: {}` with "Auto-generated scaffold". |
| C-14 | still open | Actuator `include: health,info` in five services; no micrometer, zipkin, opentelemetry or prometheus in any pom (grep); `show-sql: true` in account, transaction, payment. |
| C-15 | still open | grep for `resilience4j`, `CircuitBreaker`, `@Retry` finds nothing; Feign clients have no `fallback`; no Feign timeout property (grep for `timeout`, `feign:` finds only `@EnableFeignClients`), so library defaults apply. |
| C-16 | still open | `FraudDetectionService` (lines 80-160): three hard-coded checks; running average is `(avg + amount) / 2` (lines 140-141); fraud-detection has no controller. |
| C-17 | still open | `AccountController` has six endpoints (create, get, balance, block, deduct, credit); `AccountStatus.CLOSED` is set nowhere. |
| C-18 | still open | No security starter in any pom (grep for `security`); `RateLimiterConfig` has no null guard (lines 13-18); gateway Actuator `include: health,info,gateway` (`api-gateway/application.yml:51`); `CorsConfig` `allowedOrigins("*")`; compose publishes 8080-8085 plus MySQL 3306, Kafka 9092 and Redis 6380 to the host. |
| C-19 | still open | README lines 139 and 161 and `docs/transaction-flow.md` lines 36, 66 and 87 still say `fraud.check.result`; code uses `fraud.check.clean`. README lines 229-234 still say end-to-end transfer and payment integration "Passed"; README line 154 and `docs/api-documentation.md` line 131 say not tested. |
| C-20 | still open | `Math.random()` at transaction `TransactionEventConsumer.java:57`; no attempt counter; OTP in the Kafka event (line 75); key `"verification:otp" + id` without separator (`TransactionEventConsumer.java:60`, `TransactionService.java:107`). |

**Counts, C-1 to C-20:** 20 still open (2 with refined wording or a note: C-7, C-12), 0 fixed, 0 changed in substance, 0 cannot verify. Runtime behaviour is unverified for all 20.

### New gaps found in rev 1.2

C-21 to C-28 are added to Section 4.

| # | One-line summary | Rated |
|---|---|---|
| C-21 | Verify-OTP on a completed transaction refunds the sender (money created) | High |
| C-22 | Webhook replay and `payment.failed` overwrite of a COMPLETED payment | Med |
| C-23 | Zero and negative amounts accepted by `deduct` and `credit` | High |
| C-24 | No timeout for stuck PROCESSING / PENDING_VERIFICATION transactions; promised automatic refund absent | High |
| C-25 | Five of six Dockerfiles need a prebuilt jar from the git-ignored `target/`; containers run as root; no healthchecks | Low |
| C-26 | Webhook route shares the payment IP rate limit | Low |
| C-27 | Kafka consumers trust all packages and accept untyped maps | Low |
| C-28 | Config defaults drift from compose wiring | Low |

C-21 to C-23 were first found while drafting the specs (`F-DRAFT-01` findings N-1, N-3, N-5) and are added so the report and the specs agree. C-24 to C-28 come from this re-read. Seen but not added: the `Account` entity has no `@Version` (already I-7); payment `create-order` does not check that the account exists (noted against C-8, not drafted).

### Draft specs against the findings

| Gap | Draft | Match | Notes |
|---|---|---|---|
| C-1 | `US-DRAFT-01` | Matches | Status `draft`, rev 2, 14 AC IDs. Cited lines still hold (`PaymentController.java:34-40`, `PaymentService.java:84-94`, `:96-117`, `:127-146`). The spec's point that a COMPLETED payment credits no account is confirmed. C-26 (rate limit on the webhook route) is not covered by any AC; a Phase 02 input. |
| C-2 | `US-DRAFT-02` | Matches | `draft`, rev 2, 14 AC IDs. AC-12 covers the new C-21. Cited lines (`TransactionService.java:99-114`, `:135-162`, `AccountService.java:109-121`) hold. |
| C-3 | `US-DRAFT-03` | Matches, one gap | `draft`, rev 2, 19 AC IDs. Retry, dead-letter, rollback and both publish points are covered. **C-24 (stuck PENDING_VERIFICATION and the OTP-expiry promise) has no AC**: N-4 covers only the dead-letter case and is out of scope by default. The Q11 split is still undecided. |
| C-7 | `US-DRAFT-04` | Matches | `draft`, rev 2, 20 AC IDs. AC-15a/b cover the new C-23. Cited lines (`TransferRequest.java:17-27`, `AccountService.java:80-106`, `AccountController.java:57-72`) hold. |
| all | `F-DRAFT-01` | Matches | `draft`, rev 2; child-story AC counts (14, 14, 19, 20) match the AC IDs in the four files. No `ado_id` (ADO not configured: `project-setup.json` has `mcp_servers: {}`). Q1 to Q12 are all still "pending Tech Lead", so the marked ACs stay marked. |

The draft specs need no correction from this re-verification. One addition is worth proposing (not made; specs are not edited in this task): an AC or Story for C-24.

### Housekeeping

- `docs/deferred-work.md` is still empty (header only); the Section 8 candidates remain offered, not written. New candidates: C-25, C-26, C-27, C-28.
- No ADO sync applies (no ADO connection). No spec status was changed. Nothing was committed or pushed.

### Rev 1.3 note: C-24 now has a draft Story

C-24 (stuck PROCESSING / PENDING_VERIFICATION transactions, promised automatic refund) is now covered by the draft Story `US-DRAFT-05` (`specs/US-DRAFT-05.md`, status `draft`, revision 1, 25 ACs, placeholder ID, ADO not connected). It supersedes the statement above that "C-24 has no AC" and the proposal "an AC or Story for C-24" in the Draft specs table. Relations:

- `US-DRAFT-03` still treats automatic recovery of stuck transactions (its N-4) as out of scope; it was not edited. `US-DRAFT-05` is the Story its gap analysis says would be needed.
- `US-DRAFT-05` depends on, or must be built with, `US-DRAFT-02` AC-9 (repeat-safe credit) and AC-12 (C-21: verify-OTP on a non-pending transaction returns 409), otherwise a late verify-OTP after a timeout refunds twice.
- Parent: proposed `F-DRAFT-01` (not edited, so its `child_stories` does not list it yet); the Tech Lead decides (Q1 in the Story).
- Timeout values (proposal: 2 min PROCESSING, 6 min PENDING_VERIFICATION, 30 s check) are Ada's proposals, not decisions. Ten open questions are in the Story; Q9 (which outcome wins when a fraud-clean result and the timeout race) is a Blocker for the Tech Lead.

Nothing was compiled or run; no status changed; nothing was committed, pushed or synced.

## Revision History

| Rev | Date | Author | Summary of changes |
|-----|------|--------|--------------------|
| 1.0 | 2026-12-02 | Ada (for Lex) | Initial draft: 20 confirmed gaps with cited evidence, 15 inferred gaps, top 10, open questions. Read-only; no code run. |
| 1.1 | 2026-12-02 | Ada (for Lex) | Added Section 9 demo-scope re-rating: I-1..I-15 set to Low or Out of scope; C-4, C-5, C-6, C-8 lowered High to Med. Specs F-DRAFT-01 and US-DRAFT-01..04 drafted for C-1, C-2, C-3, C-7. |
| 1.2 | 2026-12-03 | Ada (for Lex) | Re-verified C-1 to C-20 against current code: all 20 still open (C-7 wording refined, C-12 noted), none fixed; product code unchanged since 2026-10-30. Added C-21 to C-28 (C-21 to C-23 from draft-spec findings N-1, N-3, N-5; C-24 to C-28 from this re-read). New Section 10, re-ranked Top 10, open questions 7 and 8, ADR status in Section 3 updated. Section 9 demo framing kept and marked unconfirmed. Draft specs checked: no correction needed; C-24 has no AC. Not compiled, tests not run. |
| 1.3 | 2026-12-03 | Ada (for Lex) | C-24 now has a draft Story, `US-DRAFT-05` (25 ACs, placeholder ID, status draft). Added the Rev 1.3 note before this table; earlier rows and sections not rewritten (the rev 1.2 remark "C-24 has no AC" is superseded by that note). Not compiled, tests not run; nothing committed or synced. |
