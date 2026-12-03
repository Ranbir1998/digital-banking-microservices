# Requirement — Authentication and Customer Identity (prerequisite for the Credit Card Details API)

> Draft produced by Ada (Phase 01) from the Story template (`framework/specs/_TEMPLATE_story.md`), adapted to a single `requirement-auth-identity.md`.
> ADO is not used on this project (logged override): no work item exists. Status is `requirements_approved` (Tech Lead, 2026-12-02). Phase 02 design is drafted in Section 12 and ADR-0001 to ADR-0006 (all `proposed`); `design_approved` is the Tech Lead's decision and is not given.
> Prerequisite of `requirement.md` (Customer Credit Card Details API). Ada drafts, the Tech Lead decides.
> AC IDs in this file are `AC-n`. References to the credit card story are written `CC AC-n` / `CC OQ-n`.

## id

- **level**: `story` (provisional. It touches the gateway, account-service and every service that needs ownership. The Tech Lead may split it into a Feature with child Stories, see OQ-12.)
- **ado_id**: TBD — pending ADO
- **spec file name when created**: `specs/US-####.md` (rename from this file once the ADO ID exists)
- **parent_feature**: `null` (stand-alone, needs Tech Lead approval)
- **type**: `feature`
- **owner**: TBD
- **tech_lead**: TBD
- **status**: `requirements_approved`
- **brownfield_mode**: true (`agent.md §12.10`). New backlog work, so it gets a full spec, not a lite spec.

---

## 1. Summary

Today anyone who can reach the API Gateway, or any service port, can call every banking endpoint: read balances, block an account, deduct or credit money, create transfers. There is no login check, no notion of "who is calling", and no way to tell which customer owns which account.

This story gives the platform a verified caller identity. The API Gateway checks a credential on every request and rejects missing, invalid or expired ones with 401. The gateway then passes a **verified customer ID** to the services, and never trusts a customer ID sent by the client. Accounts are linked to the customer who owns them, so a service can answer "does this caller own this resource?". Reusable ownership and role checks, per-customer rate limiting, audit logging of authentication events and config-driven key handling are included.

Why it matters: the credit card details API (`requirement.md`) cannot ship without it (AGENTS.md Hard limit: a security control is never left out "for now"), and the existing account, transaction and payment endpoints are open today.

This story builds the mechanism. It does not build a sign-up or login screen, or MFA (see Out of scope and OQ-8).

## 2. Findings from the current codebase (inputs to the requirements)

Read from the repo on 2026-12-02.

| # | Finding | Source | Impact |
|---|---|---|---|
| A1F | No Spring Security, JWT or OAuth2 library in any `pom.xml` (gateway, account, transaction, payment, fraud, notification). | all `pom.xml` | Any auth library is a new dependency and needs an accepted ADR before a build-file edit. |
| A2F | The gateway has three routes (`/api/v1/accounts/**`, `/transactions/**`, `/payments/**`), each with only a `RequestRateLimiter` filter. No auth filter, no global filter. | `api-gateway/src/main/resources/application.yml` | There is nothing to extend. The gateway is Spring Cloud Gateway 2023.0.0 on Boot 3.2.0 (reactive). |
| A3F | The rate-limit `KeyResolver` returns the client IP via `getRemoteAddress().getAddress().getHostAddress()`. It has no null guard (`getRemoteAddress()` can be null). | `RateLimiterConfig.java` | Per-customer limiting needs a new key. The null case is a latent defect to confirm at design. |
| A4F | `Account` has `accountNumber`, `accountHolderName`, `email`, `phone`, type, status, balance, daily limit. **No customer or owner ID.** `existsByEmail` is the only uniqueness link to a person. | `Account.java`, `AccountService.createAccount` | Ownership cannot be checked today. |
| A5F | `POST /api/v1/accounts` takes name, email, phone, type and deposit from the body. Nothing says who may create an account or for whom. | `AccountController`, `CreateAccountRequest` | Account creation must derive the owner from the verified identity (AC-15), and who may call it is OQ-9. |
| A6F | Money-moving endpoints are plain HTTP with no caller check: `PUT /accounts/{n}/deduct`, `/credit`, `/block`, and `POST /transactions/transfer`. The transfer takes the account number from the request body. | `AccountController`, `TransactionController` | These need ownership checks (customer endpoints) or a service-only restriction (SAGA endpoints). |
| A7F | Service-to-service calls exist: transaction-service and fraud-detection-service call account-service through Feign with no credentials. `deduct` and `credit` are "SAGA" endpoints called by transaction-service. | `transaction-service/.../client/AccountServiceClient.java`, `fraud-detection-service/.../client/AccountServiceClient.java` | Turning on auth must not break these calls, and they must not be callable by an end customer. Needs a service identity (AC-13). |
| A8F | `docker-compose.yml` publishes every service port to the host (8081 account, 8082 transaction, 8083 payment, 8084 fraud, 8085 notification) as well as the gateway on 8080. Plain HTTP everywhere. | `docker-compose.yml` | The gateway is not the only way in. A header set by the gateway is worthless if a caller can reach a service directly (AC-11, AC-12). |
| A9F | `POST /api/v1/payments/webhook` is called by Razorpay, not by a customer, so it cannot carry a customer token. | `PaymentController`, `razorpay.webhook-secret` | Needs an explicit, narrow exemption from customer authentication, protected by the existing webhook secret (AC-7, OQ-10). |
| A10F | Gateway Actuator exposes `health,info,gateway`. The `gateway` endpoint lists routes and can show filters. | `api-gateway/application.yml` | The `gateway` endpoint must not be public (AC-7). |
| A11F | `payment-service` `CorsConfig` allows origin `*` on `/api/**`. | `CorsConfig.java` | Wide-open CORS in front of authenticated endpoints. Decide at design whether CORS moves to the gateway (OQ-11). |
| A12F | No database migration tool (no Flyway or Liquibase) in any `pom.xml`. Services use `ddl-auto: update`. | `*/pom.xml`, `application.yml` | Adding a non-null `customerId` to populated tables cannot be done safely by `ddl-auto`. A migration tool is a new dependency needing an ADR (OQ-5). |
| A13F | Secrets are read from env (`${DB_PASSWORD}`, `${RAZORPAY_KEY_SECRET}`, compose `${MYSQL_ROOT_PASSWORD}`). Services connect to MySQL as `root`. `payment-service` has `key-id: rzp_` written in `application.yml`. | `application.yml`, `docker-compose.yml` | Pattern to follow for auth keys. The root DB user and the hard-coded prefix are existing issues outside this story (recorded in the report to Lex for `docs/deferred-work.md`, not fixed here). |
| A14F | `docs/adr/` and `specs/` are empty. `docs/api/openapi.yaml` is an empty scaffold. | repo | No accepted ADR exists for anything below. Every structural choice here needs one. |
| A15F | `AccountService.createAccount` returns an error message containing the submitted email on duplicates. | `AccountService.java` | Mild information leak. Error hygiene is a design topic (NFR-5). Noted, not in scope. |

## 3. User story and persona

As a **retail banking customer** using the digital banking front end,
I want **my requests to be tied to my verified identity, and only my own accounts and data to be reachable**,
so that nobody else can see or change my money, and services I use (such as my credit card details) can safely show me only what is mine.

Secondary persona: **Developer building a service** who wants one tested way to get "who is the caller" and "do they own this".

Persona (assumed, `product-context.md` is empty): *Retail customer*, signed in on web or mobile. Also assumed: *bank staff / operations* and *internal services* as non-customer callers (OQ-9).

## 4. Scope

### In scope
- Credential validation at `api-gateway` on every request (default deny), 401 on missing, invalid or expired credentials.
- Passing a **verified customer identity** from the gateway to downstream services. Client-supplied identity values are never trusted.
- A customer identity model and the link between customers and accounts (options in Section 8; recommendation included).
- Migration of existing accounts to the new link (fail closed for accounts that cannot be linked).
- Reusable authorization primitives (caller identity, ownership check, role/scope check) that other services use.
- Service-to-service identity so the SAGA calls keep working and cannot be called by customers.
- Per-customer rate-limit key at the gateway.
- Audit logging of authentication and authorisation events.
- Key and secret handling: config-driven, nothing in the repo, fail closed.
- Retrofitting default-deny to the three existing gateway routes. Applying ownership checks to the existing account endpoints is proposed in scope (OQ-12).

### Out of scope (each is an open question, not a silent omission)
- User registration, sign-up and login screens, password-reset and profile management UI (OQ-8). Faye owns screens.
- Multi-factor authentication and step-up authentication (OQ-8). Transaction OTP (`/transactions/{id}/verify`) already exists and is unchanged.
- Joint accounts and delegated access (one owner per account in v1, OQ-6).
- Fine-grained roles beyond customer, staff and service (role list is OQ-9).
- Federation, social login, SSO with the bank's workforce directory (OQ-1).
- A dedicated customer-service (structural, needs an ADR, only if option C is chosen).
- Fixing the unrelated findings A11F (CORS), A13F (root DB user, `rzp_` literal) and A15F, except as the Tech Lead decides in OQ-11.
- TLS termination and network policy as deliverables (NFR-4 states the requirement; the platform work is Rex's).
- Credit card endpoints (`requirement.md`).
- Editing `docs/api/openapi.yaml` now. The implementing PR adds the 401/403/429 contract.

## 5. Acceptance criteria

All ACs are GIVEN/WHEN/THEN, atomic and independent. Mechanism details (token format, provider, internal trust method) are `pending_design` and depend on ADRs (OQ-1, OQ-2).

### Authentication at the gateway

```
AC-1  Valid credential is accepted
  GIVEN a request to a protected gateway route with a valid, unexpired credential
        issued by the trusted issuer for this audience
  WHEN  it reaches the API Gateway
  THEN  the request is forwarded to the target service
   AND  the gateway establishes the caller's verified customer identity for that request

AC-2  Missing credential
  GIVEN a request to a protected gateway route with no credential
  WHEN  it reaches the API Gateway
  THEN  the response is 401
   AND  the request is not forwarded to any service

AC-3  Invalid credential
  GIVEN a request whose credential is malformed, has a bad signature, uses a disallowed
        signing algorithm (including "none"), or comes from an untrusted issuer
  WHEN  it reaches the API Gateway
  THEN  the response is 401
   AND  the request is not forwarded

AC-4  Expired credential
  GIVEN a request whose credential has expired (beyond the configured clock skew)
  WHEN  it reaches the API Gateway
  THEN  the response is 401
   AND  the request is not forwarded

AC-5  Credential for another audience
  GIVEN a request whose credential is validly signed but not issued for this platform
        (wrong audience or client)
  WHEN  it reaches the API Gateway
  THEN  the response is 401

AC-6  401 response does not help an attacker
  GIVEN any 401 from the gateway
  WHEN  the response is produced
  THEN  the body uses the standard error format with a generic message
   AND  it does not say which check failed (bad signature, expired, wrong issuer)
   AND  it does not echo the submitted credential

AC-7  Default deny and the allow-list
  GIVEN a gateway route or path that is not on the configured public allow-list
  WHEN  a request without a valid credential calls it
  THEN  the response is 401
   AND  a newly added route is protected without anyone having to remember to switch auth on
   AND  the allow-list contains only: health check, and the payment provider webhook
        (which is protected by its own signature, OQ-10)
   AND  the gateway "gateway" Actuator endpoint is not on the allow-list

AC-8  Credential only in the standard header
  GIVEN a request that carries a credential in a query string or request body, not the
        Authorization header
  WHEN  it reaches the API Gateway
  THEN  the response is 401
   AND  that credential value is not written to any log
```

### Propagating a verified identity

```
AC-9  Client-supplied identity headers are stripped
  GIVEN a request that carries identity headers or fields the platform uses internally
        (for example a customer ID or role header)
  WHEN  it passes through the gateway
  THEN  those client-supplied values are removed before forwarding
   AND  the values downstream services see come only from the verified credential

AC-10  Verified customer ID reaches the service
  GIVEN an authenticated customer
  WHEN  the gateway forwards the request
  THEN  the service receives the verified internal customer ID in the agreed form
   AND  the service can read it through the shared caller-identity primitive (AC-17)

AC-11  Services do not trust unproven identity
  GIVEN a request that reaches a service without the proof that it came through the gateway
        (for example a direct call to the service port carrying a forged customer ID)
  WHEN  the service handles it
  THEN  the request is rejected (401) and no data is read or changed

AC-12  Client-supplied customer ID is ignored for authorisation
  GIVEN an authenticated customer A
  WHEN  customer A puts a customer ID, account owner or user ID of customer B in the path,
        query, header or body
  THEN  authorisation decisions use only customer A's verified ID
   AND  customer B's data is neither returned nor changed

AC-13  Service-to-service calls carry a service identity
  GIVEN transaction-service or fraud-detection-service calling account-service
        (balance, deduct, credit)
  WHEN  the call is made
  THEN  it presents a service identity, not a customer identity and not no identity
   AND  account-service accepts it for the endpoints marked service-only
   AND  the same endpoints reject a customer credential with 403
```

### Customer identity model

```
AC-14  An account has exactly one owning customer
  GIVEN a newly created account
  WHEN  it is stored
  THEN  it is linked to exactly one customer
   AND  the link is non-null and enforced by the data store

AC-15  Account owner comes from the verified identity
  GIVEN an authenticated customer creating an account
  WHEN  the create-account request is processed
  THEN  the owning customer is the verified caller
   AND  an owner ID in the request body is ignored or rejected
   (who may create accounts for others, such as staff, is OQ-9)

AC-16  Existing accounts are linked by migration, unlinked ones fail closed
  GIVEN accounts that exist before this story, with name, email and phone but no customer
  WHEN  the migration runs
  THEN  each account that can be matched to a customer is linked
   AND  an account that cannot be matched is reported in a migration report
   AND  an unlinked account cannot be read or changed through a customer-facing endpoint
   AND  the migration can be run again without creating duplicates or changing linked accounts

AC-17  Caller identity primitive
  GIVEN a service that imports the shared authorisation component
  WHEN  it asks for the current caller
  THEN  it gets the verified customer ID, the caller type (customer, staff or service)
        and the granted roles or scopes
   AND  it gets "unauthenticated" and no data when the identity proof is absent or invalid
```

### Authorisation primitives

```
AC-18  Ownership check
  GIVEN customer A is authenticated and account X is owned by customer B
  WHEN  customer A calls a customer endpoint for account X (read, block, transfer from)
  THEN  the call is denied with the agreed denial status (404 or 403, OQ-7 of the credit card story)
   AND  the response does not reveal whether account X exists
   AND  no state changes

AC-19  Owner can reach their own account
  GIVEN customer A is authenticated and account X is owned by customer A
  WHEN  customer A calls a customer endpoint for account X
  THEN  the call is authorised and behaves as it does today

AC-20  Role or scope check
  GIVEN an endpoint marked for a role (for example block account for staff only,
        deduct and credit for services only)
  WHEN  a caller without that role calls it
  THEN  the response is 403
   AND  the attempt is recorded in the audit log

AC-21  Reusable and testable without the gateway
  GIVEN the shared authorisation component
  WHEN  a service team writes a test with a fake caller identity
  THEN  they can exercise the ownership and role checks without running the gateway or an identity provider
```

### Per-customer rate limiting

```
AC-22  Rate-limit key is the customer
  GIVEN an authenticated request on a rate-limited route
  WHEN  the gateway chooses the rate-limit key
  THEN  the key is the verified customer ID
   AND  an unauthenticated request (which gets 401) does not consume a customer's allowance

AC-23  Customers behind one IP are limited independently
  GIVEN two different customers sending requests from the same client IP
  WHEN  one of them exceeds the configured rate
  THEN  that customer gets 429
   AND  the other customer is not throttled

AC-24  Hook usable by other routes
  GIVEN a gateway route configured with the per-customer key resolver
  WHEN  the route sets its own replenish rate and burst capacity
  THEN  the limit applies per customer for that route
   AND  no gateway code change is needed (the credit card story relies on this, CC AC-17)
```

### Audit logging

```
AC-25  Authentication events are logged
  GIVEN any authentication attempt at the gateway (success or failure)
  WHEN  it completes
  THEN  an audit record is written with timestamp, outcome, an internal failure reason code,
        customer ID (when known), request path and method, correlation ID and source IP
   AND  the record contains no credential, no signing key and no password

AC-26  Authorisation denials are logged
  GIVEN an ownership or role check that denies a call
  WHEN  the denial happens
  THEN  an audit record is written with timestamp, caller ID, caller type, resource type,
        the opaque resource ID, the check that failed, correlation ID and source IP

AC-27  Correlation ID end to end
  GIVEN any request entering the gateway
  WHEN  it is forwarded
  THEN  a correlation ID (taken from the request if valid, otherwise generated) is attached,
        returned to the caller and included in every audit record for that request
```

### Secrets and key handling

```
AC-28  No secrets in the repository
  GIVEN the repository after this story
  WHEN  a secret scan runs (gitleaks at G1)
  THEN  it finds no signing key, client secret, token or shared secret
   AND  every such value is read from configuration or a secret store at runtime (FP-05)

AC-29  Fail closed on missing configuration
  GIVEN the gateway or a service starts without its trust configuration
        (issuer, key source or shared secret)
  WHEN  startup runs
  THEN  it fails to start with a clear message that names the missing setting, not its value
   AND  it never falls back to "allow all"

AC-30  Key rotation without downtime
  GIVEN the issuer rotates its signing key
  WHEN  tokens signed with the new key arrive
  THEN  they validate without a gateway restart
   AND  tokens signed with the previous key stay valid until they expire or the overlap window ends
```

## 6. Edge cases

Phase 01 view. Each must map to a negative test in Phase 02 `test_preview`.

```
EC-1   Clock skew between issuer and gateway: tokens within the configured skew are accepted, beyond it 401
EC-2   Identity provider or key endpoint unreachable: the gateway fails closed (new unknown keys -> 401/503), never accepts unverifiable tokens;
       already cached keys keep working for a bounded time
EC-3   Valid token for a person with no customer record (not yet onboarded): 403 with a standard body, no data, audited
EC-4   Valid token whose customer is blocked or disabled after issue: next request denied (revocation window decided at design, OQ-4)
EC-5   Two Authorization headers, or a header with a very large value: 401 (or 400), not a server error
EC-6   Header names in different case ("x-customer-id") or repeated identity headers from the client: all stripped (AC-9)
EC-7   CORS preflight (OPTIONS) from the front end: answered without credentials, and does not open any data endpoint
EC-8   Redis down for the rate limiter: behaviour is explicit and tested (the Spring default is to allow the request; fail-open vs fail-closed is OQ-13)
EC-9   Client IP unavailable (null remote address): the resolver does not throw; unauthenticated requests are limited by a fallback key
EC-10  A token carrying more than one customer, or no subject claim: 401, not "pick the first"
EC-11  Account migration finds two customers matching one email, or one customer with many accounts: reported, not guessed (AC-16)
EC-12  Staff or service token calls a customer endpoint for any account: allowed only where the role grants it, and always audited
EC-13  Internal call arrives with a customer token forwarded from the gateway to a service-only endpoint (deduct): 403
EC-14  Request path trickery (double slash, encoded characters, trailing slash, case) to dodge the allow-list or route match: still 401
EC-15  Webhook endpoint called without a valid provider signature: rejected by the payment service, not treated as authenticated
EC-16  Replay of a captured valid token within its lifetime: accepted by design for stateless tokens (an accepted risk), limited by short lifetime and TLS (OQ-4)
EC-17  Actuator `health` stays reachable for container health checks without leaking details
```

## 7. Non-functional and security requirements

| ID | Requirement | Note |
|---|---|---|
| NFR-1 | Gateway token validation adds <= 10 ms p95 per request on top of today | Assumption, not measurable until a baseline exists (OQ-14). |
| NFR-2 | Token validation uses cached keys and does not call the identity provider on every request (unless opaque tokens are chosen, OQ-1) | Latency and availability. |
| NFR-3 | Access token lifetime is short and configured, not hard-coded (proposal 5 to 15 minutes, to confirm) | Limits replay (EC-16). |
| NFR-4 | TLS from client to gateway; internal hops per environment standard. Compose is plain HTTP today | PCI-DSS Req. 4 and ASVS. Environment gap, Rex's platform work. |
| NFR-5 | Errors from auth use one standard error body (code, message, correlation ID) with no stack trace and no echo of input | Shared `ErrorResponse` is decided at design. |
| NFR-6 | Only the gateway is reachable from outside the platform network; service ports are not published | Closes A8F. Compose change is Rex's. |
| NFR-7 | Audit records are structured, append-only and kept per the retention in OQ-7 | PCI-DSS Req. 10 (12 months, 3 online) if cards are in scope. |
| NFR-8 | Security baseline is OWASP ASVS 5.0 Level 2 (`agent.md §12.5` default), V2/V3/V4 (authentication, session or token, access control) | Design is checked against it. |
| NFR-9 | The auth component adds no new SAST finding of Medium or above | G3-Static. |

### Security intent (final design is Phase 02)

- **auth**: signed, short-lived, gateway-validated token carrying a stable customer subject. Mechanism undecided (OQ-1).
- **data_classification**: `restricted` (customer identity and financial access).
- **pii**: customer ID, name, email, phone, source IP in audit records.
- **compliance**: ASVS L2; PCI-DSS Req. 7, 8 and 10 as inputs to the credit card story. Compliance owner is OQ-7 of `requirement.md` (CC OQ-12).
- **threat_notes**: token forgery and algorithm confusion (AC-3), token replay (EC-16), header spoofing of identity (AC-9, AC-11), IDOR on account numbers (AC-18), privilege escalation to SAGA endpoints (AC-13, AC-20), direct service access (A8F), key leakage (AC-28), identity provider outage (EC-2), allow-list bypass by path tricks (EC-14), account enumeration through differing errors (AC-6, AC-18).
- **Hard limits that apply**: a security control is never removed, weakened or left out "for now". This story must not ship with an "off" switch that disables authentication in any environment that holds real data.

## 8. Customer identity model — options and recommendation

The token will carry a subject from the identity mechanism. Services need a stable internal customer ID that does not change if the provider changes.

| | Option A: `customerId` column on `Account` only | Option B: `Customer` entity in account-service, `Account.customerId` references it | Option C: new `customer-service` |
|---|---|---|---|
| What changes | One new column on `accounts`. The ID value equals the token subject, or a UUID stored beside it | New `customers` table (internal ID, identity-provider subject, name, email, phone, status). Accounts reference it | New deployable, DB, route, ADR |
| Pros | Smallest change. Unblocks ownership fastest | One place for customer facts. The internal ID is independent of the provider. A natural home for the subject-to-customer mapping and the "customer blocked" check (EC-4). Later joint accounts need only a link table | Cleanest boundary, can serve every service |
| Cons | Name, email and phone stay duplicated per account, so one person with two accounts has two copies. The provider subject leaks into every table. No place for customer status. Joint accounts need a redesign | More work now: a migration, matching existing accounts to customers (EC-11) | Largest scope. New inter-service dependency and failure mode. Structural, needs its own ADR. Overkill for v1 |
| Migration | Backfill by email/phone match | Create customers from distinct accounts, then link | As B, plus a data move |

**Recommendation (Ada, for the Tech Lead to confirm): Option B**, kept minimal: `Customer` in account-service holding the internal customer ID, the identity-provider subject and the existing name/email/phone; `Account` gets a `customerId` reference; one owner per account in v1; the denormalised name, email and phone on `Account` stay for now so existing API responses do not change. Reason: the credit card story and later services need a join key that is stable and owned by the bank, and Option A would be rebuilt as soon as a customer has two accounts or the provider changes. If the Tech Lead wants the smallest first step, Option A is acceptable only with an explicit ADR note that it is temporary and a dated follow-up story to reach B.

Either option needs a migration approach that `ddl-auto: update` cannot do safely (A12F): a migration tool (new dependency, ADR) or a controlled one-off script (OQ-5).

## 9. Assumptions

| ID | Assumption | If wrong |
|---|---|---|
| AS-1 | Customers authenticate somewhere before reaching the gateway (an identity mechanism the bank controls or buys) and present a bearer credential in the `Authorization` header | Sign-in must be built in-house and the story grows (OQ-1, OQ-8) |
| AS-2 | A person has one customer record, and an account has one owner in v1 | Joint accounts widen the data model (OQ-6) |
| AS-3 | The existing accounts have a usable email or phone that can be matched to a customer for migration | More accounts become "unlinked" and need manual work (AC-16) |
| AS-4 | The FE is the only customer-facing client; staff tooling does not exist yet | Staff roles and a second client need design (OQ-9) |
| AS-5 | The gateway is the only intended entry point from outside the platform network | NFR-6 and AC-11 are weakened |
| AS-6 | The platform runs on Spring Boot 3.2.0 and Spring Cloud Gateway 2023.0.0 (reactive), so the gateway filter must be reactive | A different gateway invalidates the approach |
| AS-7 | The same trust and ownership mechanism is later applied to transaction-service and payment-service, in later stories | Scope per service is then one story each |
| AS-8 | Single environment configuration style (env vars like `${DB_PASSWORD}`) is acceptable for key material in non-production | A secret store is needed earlier (OQ-3) |

## 10. Dependencies (names only, no design)

- **ADR: authentication approach** (identity provider and token format). No accepted ADR exists. Blocks all build-file edits (A1F, OQ-1).
- **ADR: internal trust model** between gateway and services, and service identity (OQ-2).
- **ADR: customer identity model** (Section 8, OQ-5), and the schema-migration approach (A12F).
- **New libraries** (for example a security library for the gateway and the services, a token library, a migration tool): none may be added to a `pom.xml` before its ADR is accepted by the Tech Lead.
- **Identity provider / issuer** and its test tenant or test keys (OQ-1).
- **Secret store or env-var handling** for keys per environment (OQ-3), Rex.
- **Compose and network change** to stop publishing service ports (NFR-6), Rex.
- **A shared authorisation module** location (library vs per-service copy), decided at design (OQ-12).
- `docs/integrations.md` gets a row for the identity provider at Phase 02.
- **Unblocks**: `requirement.md` (the credit card story). See Section 11.

## 11. What this story unblocks in `requirement.md`

| Item in `requirement.md` | How this story unblocks it |
|---|---|
| **CC OQ-2** (who delivers authentication) | This story is the answer. CC OQ-2 closes when this story is `requirements_approved` and its ADR is accepted. |
| **CC OQ-3** (how a customer is identified) | Section 8 and AC-14 to AC-17: a customer ID and the account link. Closes when the Tech Lead picks the option. |
| **CC AC-12** (authentication required, 401) | AC-1 to AC-8, AC-25. The card route inherits default deny (AC-7). |
| **CC AC-13** (identity from the credential, not the request) | AC-9 to AC-12, AC-17. |
| **CC AC-14** (ownership check on a single card) | AC-18, AC-19, AC-21 and the ownership primitive. The card story then adds only its own "card belongs to customer" rule. |
| **CC AC-15 and AC-16** (audit, log hygiene) | AC-25 to AC-27 provide the audit mechanism and correlation ID the card story reuses. Card-specific fields stay in the card story. |
| **CC AC-17** (rate limiting per customer) | AC-22 to AC-24: the key resolver. The card route only sets its own numbers (CC OQ-13). |
| **CC AC-18** (exposed only through the gateway) | AC-11 and NFR-6 (partial). The compose and network part is Rex's. |
| **CC EC-6** (credential expires mid-flight) | AC-4 and EC-1/EC-4. |
| **CC A2, A3** (assumptions about identity and customer ID) | AS-1, AS-2 here replace them. |

CC OQ-4, 5, 6 to 14 are not affected.

## 12. Phase 02 fields

> **Phase 02 DRAFT by Aldo, 2026-12-02. Status stays `requirements_approved`.** This design is a proposal built on six ADRs that are all `proposed` (ADR-0001 to ADR-0006). Nothing below is decided until the Tech Lead accepts the ADRs. `design_approved` is the Tech Lead's decision and is not given. The design uses the recommended option of each ADR; where the Tech Lead picks differently, the affected field changes (the dependent ADR is named in each place).
> Section 12.9 lists the decisions the Tech Lead must make and the exit-gate items still open.

### 12.1 data_model

Persistent entities live in account-service (MySQL `account_db`). Types are Java/JPA-level: UUID ids are strings, as `Account.id` is today.

```yaml
entities:
  Customer:                      # NEW table customers (ADR-0003)
    fields:
      id: uuid-string (pk, generated)
      idp_issuer: varchar(255) (nullable until bound)
      idp_subject: varchar(128) (nullable until bound)
      name: varchar(255) (not null)
      email: varchar(255) (not null, stored as entered; matching uses lower(trim(email)))
      phone: varchar(32) (not null)
      status: enum[PENDING_BINDING, ACTIVE, BLOCKED, QUARANTINED] (not null)
      created_at: timestamp (utc, not null)
      updated_at: timestamp (utc, not null)
    constraints:
      - unique(idp_issuer, idp_subject)            # MySQL allows many NULL pairs
      - check(status <> 'ACTIVE' or idp_subject is not null)
      - index(lower(email))                          # functional index, or a stored normalised column; confirm at implementation
    rules:
      - QUARANTINED customers are never bound to an identity and never reach ACTIVE
      - only ACTIVE customers pass a customer-facing check (AC-16, EC-3, EC-4)
  Account:                       # EXISTING table accounts (delta only)
    new_fields:
      customer_id: uuid-string (fk -> Customer.id, not null after V4)   # AC-14
    unchanged: [id, account_number, account_holder_name, email, phone, account_type, status, balance, daily_transaction_limit, created_at, updated_at]
    constraints:
      - index(customer_id)
  CustomerMigrationReport:       # NEW table customer_migration_report (ADR-0004, AC-16)
    fields:
      id: bigint (pk, auto)
      account_number: varchar(12) (not null)       # no email, phone or name: PII-free
      reason: enum[CONFLICTING_PHONE, CONFLICTING_NAME, MISSING_EMAIL] (not null)
      created_at: timestamp (utc, not null)
    constraints:
      - unique(account_number, reason)             # rerun creates no duplicates
non_persistent:
  CallerIdentity:                # shared library banking-auth-commons (ADR-0006, AC-17)
    fields:
      authenticated: boolean
      caller_type: enum[CUSTOMER, STAFF, SERVICE, NONE]
      subject: string (the verified token sub; empty for NONE)
      customer_id: string (set only after the Customer lookup, CUSTOMER only)
      roles: set<string>
      client_id: string (SERVICE callers: the calling client)
    rule: NONE carries no data; built only from a validated token
  AuditRecord:                   # one single-line log event per entry, logger "banking.audit" (AC-25, AC-26)
    fields:
      ts: instant (utc)
      event: enum[AUTHN_SUCCESS, AUTHN_FAILURE, AUTHZ_DENIED]
      outcome: enum[SUCCESS, FAILURE]
      reason_code: enum[MISSING, MALFORMED, BAD_SIGNATURE, ALG_NOT_ALLOWED, EXPIRED, NOT_YET_VALID, ISSUER, AUDIENCE, LIFETIME_TOO_LONG, BAD_SUBJECT, DUPLICATE_HEADER, CREDENTIAL_IN_QUERY, NOT_ONBOARDED, CUSTOMER_BLOCKED, NOT_OWNER, MISSING_ROLE, NONE]   # internal only, never returned to the caller
      customer_id_or_subject: string (nullable)
      caller_type: enum
      resource_type: string (nullable)     # for AUTHZ_DENIED
      resource_id: string (nullable)       # opaque: account id, not account number, not name
      method: string
      path: string                          # path only, never the query string
      correlation_id: string
      source_ip: string
    never_contains: [credential, token, signing key, password, query string, request body]
  ErrorResponse:                 # shared body for 401, 403, 404, 429, 503 (NFR-5, RFC 9457 shape)
    fields:
      type: string (default "about:blank")
      title: string
      status: int
      error_code: enum[UNAUTHENTICATED, FORBIDDEN, CUSTOMER_NOT_ONBOARDED, NOT_FOUND, RATE_LIMITED, SERVICE_UNAVAILABLE]
      instance: string (request path)
      correlation_id: string
    rule: no detail text on a 401; no stack trace; never echoes input
configuration:                   # all config-driven (AC-28, AC-29); no default for the first four
  auth.jwt.issuer-uri: required
  auth.jwt.audience: required
  auth.jwt.jwk-set-uri: required if the issuer discovery is not used
  auth.jwt.algorithms: [RS256]    # pinned; "none" and HMAC never allowed
  auth.jwt.clock-skew-seconds: 30 (max 60 enforced)
  auth.jwt.max-lifetime-seconds: 900 (ADR-0005)
  auth.claims.roles: name of the roles claim in the token (provider specific)
  auth.public-paths: fixed list in code and config, exactly: GET /actuator/health/**, POST /api/v1/payments/webhook
  auth.cors.allowed-origins: explicit list, no "*"
  ratelimit.fail-mode: closed for POST/PUT/PATCH/DELETE, open for GET/HEAD (default, OQ-13)
  service.client.id / service.client.secret / service.token-uri: per calling service (ADR-0002)
```

ER diagram and flow: see `architecture_diagrams` below.

### 12.2 api_contract

This is the delta. It is **not yet written into `docs/api/openapi.yaml`** (the file is an empty scaffold and this task was told not to edit it; the implementing PR adds it, as Section 4 says). `ErrorResponse` above becomes `components/schemas/ErrorResponse`.

**Gateway, all protected routes** (every route, present and future, default deny):

```yaml
responses added to every operation behind the gateway:
  401: ErrorResponse code UNAUTHENTICATED, header WWW-Authenticate: Bearer   # no error=, no description (AC-6)
  403: ErrorResponse code FORBIDDEN | CUSTOMER_NOT_ONBOARDED
  429: ErrorResponse code RATE_LIMITED, header Retry-After
  503: ErrorResponse code SERVICE_UNAVAILABLE   # rate limiter fail-closed for state-changing calls only (OQ-13)
request headers: Authorization: Bearer <jwt> (the only accepted place for a credential, AC-8)
                 X-Correlation-ID: optional, ^[A-Za-z0-9-]{8,64}$ else replaced (AC-27)
response headers: X-Correlation-ID on every response
public (no credential): GET /actuator/health/** (status only, no details), POST /api/v1/payments/webhook (see DEC-1: only after signature verification exists)
not exposed at all: /actuator/gateway (removed from exposure; AC-7), any other actuator endpoint
blocked at the gateway: PUT /api/v1/accounts/*/deduct, PUT /api/v1/accounts/*/credit -> 404 (service-only, ADR-0002)
```

**account-service operations** (all behind the same JWT validation, ADR-0002):

| Operation | Allowed callers | Ownership rule | Denial |
|---|---|---|---|
| `POST /api/v1/accounts` | CUSTOMER (ACTIVE) | owner = caller's Customer; any owner field in the body is ignored (AC-15). Staff creating for others: not in v1 (OQ-9 default) | 403 for STAFF/SERVICE (AC-20), 403 `CUSTOMER_NOT_ONBOARDED` if no ACTIVE Customer (EC-3) |
| `GET /api/v1/accounts/{n}` | CUSTOMER owner; STAFF (audited, EC-12) | `account.customerId == caller.customerId` | 404 for foreign or unknown (AC-18) |
| `GET /api/v1/accounts/{n}/balance` | CUSTOMER owner; STAFF (audited); SERVICE (fraud, transaction) | as above for CUSTOMER | 404 |
| `PUT /api/v1/accounts/{n}/block` | CUSTOMER owner or STAFF (decision D-5) | as above | 404 for foreign customer; 403 for SERVICE |
| `PUT /api/v1/accounts/{n}/deduct` | SERVICE only | none (service role) | 403 for CUSTOMER/STAFF (AC-13, EC-13), audited |
| `PUT /api/v1/accounts/{n}/credit` | SERVICE only | none | 403, audited |
| new `GET /api/v1/accounts/{n}/ownership` | SERVICE only | returns 204 if `customerId` query param is the owner and ACTIVE, else 404; used by transaction-service for transfer-from checks (D-6) | 403 for non-service |

Existing behaviour changes to call out (release note, Section 13): a not-found account now returns 404 with `ErrorResponse` (today it escapes as an unhandled `RuntimeException`, so a 500); unauthenticated callers get 401; foreign accounts return 404.

`fraud-detection-service` and `transaction-service` calls to account-service keep their paths and add `Authorization: Bearer <service token>`.

### 12.3 edge_cases (technical)

`EC-1` to `EC-17` in Section 6 stay. Design adds these, numbered `DEC-n`; every one has a test row in 12.7.

```
DEC-1   Webhook exempt from the gateway but payment-service does not verify the provider signature today.
        Finding: PaymentController/PaymentService.handleWebhook read the body and act on it; razorpay.webhook-secret
        is configured but never used. Left as is, the allow-list entry would let anyone mark a payment COMPLETED
        (and publish payment.completed). Design: the allow-list entry for the webhook is only valid together with a
        fix in payment-service that verifies X-Razorpay-Signature (HMAC-SHA256 of the raw body, constant-time compare,
        raw body read as String before JSON parsing) and rejects with 401, no state change. The two ship together
        or the webhook route stays default-deny. (extends EC-15)
DEC-2   Redis unavailable while rate limiting: POST/PUT/PATCH/DELETE -> 503 SERVICE_UNAVAILABLE (fail closed);
        GET/HEAD -> allowed (fail open); an audit/warn log line either way. Default pending OQ-13.
DEC-3   Two Authorization headers: 401 at a filter that runs before authentication, because the default converter
        would read only the first (extends EC-5). Header larger than the server limit: rejected by the server (4xx), never 500.
DEC-4   Subject is empty, missing, or not a single plain value (for example contains a comma, so an array was flattened):
        401 (EC-10). Subject must match a configured pattern (default ^[A-Za-z0-9._:@-]{1,128}$, confirm against the chosen provider).
DEC-5   Token lifetime (exp minus iat) above the configured ceiling, or iat in the future beyond skew: 401 (ADR-0005).
DEC-6   Service token presented on a customer endpoint, or customer token on a service endpoint: 403 each way, audited
        (AC-13, EC-12, EC-13).
DEC-7   Service cannot obtain a service token (provider down, wrong secret): the Feign call fails, the caller's existing
        error handling applies, and no unauthenticated call is made. Known weakness unchanged by this story:
        TransactionEventConsumer logs and swallows credit failures, so a failed credit can be silently lost.
        Reported to Lex; not fixed here.
DEC-8   Customer BLOCKED or QUARANTINED while holding a valid token: the next account-owned request returns 403
        CUSTOMER_NOT_ONBOARDED/FORBIDDEN (not 404 for own account), audited (EC-4).
DEC-9   Migration group with the same email and conflicting phone or name: every account in the group gets its own
        QUARANTINED customer and a report row; no guess (EC-11, AC-16).
DEC-10  Migration run twice, or interrupted halfway and rerun: same end state, no duplicate customers or report rows (AC-16).
DEC-11  Account number in the path with different case, spaces, URL-encoded characters or a trailing slash:
        looked up by exact value only; no match means 404 identical to a foreign account (no existence signal, AC-18).
DEC-12  Request to a service-only operation through the gateway with a valid customer or service token: 404 at the gateway.
DEC-13  CORS: a preflight OPTIONS from an allowed origin is answered by the gateway without credentials and carries no
        data; from an unlisted origin it gets no CORS headers. When both gateway and service add CORS headers the
        duplicate is removed so the browser does not reject the response (EC-7, OQ-11).
DEC-14  X-Forwarded-For or Forwarded sent by a client: not trusted for the rate-limit fallback key unless a trusted
        proxy is configured; the remote address is used (EC-9).
DEC-15  A customer with an ACTIVE record creates a second account: behaviour depends on D-8 (see 12.9). Today the email
        uniqueness check forbids it and echoes the email (A15F).
```

### 12.4 security (technical)

- **auth**: JWT bearer access token (RS256, pinned) validated at the gateway and again in every service (ADR-0001, ADR-0002); validated: signature against the provider's keys, issuer, audience, `exp`, `nbf`, maximum lifetime, subject shape. Roles from a configured claim mapped to `CUSTOMER`, `STAFF`, `SERVICE` (the exact role and scope names are D-9). Default deny everywhere; public: health and the verified webhook only. Customer data access is by ownership (`Account.customerId == caller`), with the Customer status read from the database each time; foreign resources return 404. SAGA endpoints: SERVICE only, blocked at the gateway. Services authenticate to each other with client-credentials tokens. No authentication "off" switch exists in any profile.
- **data_classification**: `restricted` (customer identity linked to financial access and balances; ADR-0003).
- **pii**: customer name, email, phone, provider subject, internal customer ID, source IP (audit); account number is a financial identifier. Audit records carry opaque IDs and no credentials; the migration report carries no email or phone.
- **compliance**: OWASP ASVS 5.0 Level 2 (`agent.md §12.5` default; `asvs_level` is not set in §12.5, so the default applies). Mapping, written from memory and not checked against the standard text (verify): ASVS 5.0 groups these controls as authentication (V6), session management (V7), authorization (V8), self-contained tokens (V9), OAuth and OIDC (V10), security logging and error handling (V16). Section 7 of this file cites V2/V3/V4, which is the older 4.0 numbering; the intent is unchanged. PCI-DSS Req. 7, 8, 10 as inputs for the card story; the compliance owner is still open (CC OQ-12).
- **threat_notes** (design view, what addresses each):
  - Token forgery, algorithm confusion, `alg: none`: pinned algorithm, signature against provider keys, no HMAC (DEC-4, AC-3).
  - Replay of a stolen token: accepted risk, bounded by lifetime ceiling and TLS (ADR-0005, EC-16). **Needs the Tech Lead's written acceptance.**
  - Header spoofing of identity: no trusted header exists; client identity headers are stripped; services verify the token (ADR-0002, AC-9, AC-11).
  - IDOR on account numbers: ownership by Customer, 404 for foreign (AC-18); the transfer, history and payment routes have **no ownership check in this story** (see risk R-1).
  - Privilege escalation to SAGA endpoints: SERVICE role plus gateway 404 (AC-13).
  - Direct service port access: tokens required by the service itself (AC-11); ports still published until Rex's change (NFR-6).
  - Key leakage: keys and secrets from configuration or a secret store only; gitleaks at G1 (AC-28).
  - Provider outage: cached keys keep working; unknown keys fail closed; the cache expiry behaviour is to be proven by a test (EC-2, ADR-0001).
  - Allow-list bypass by path tricks: the allow-list is two exact entries and everything else is authenticated, so a trick that fails to match the allow-list ends in 401 (EC-14). The reverse trick (a protected route that the allow-list matcher mistakes for public) is covered by tests on double slash, encoded slash, dot segments, semicolon parameters, trailing slash, case.
  - Account enumeration: identical 404 for unknown and foreign; generic 401 body; WWW-Authenticate without error detail (the framework default adds the failure reason and must be overridden, AC-6).
  - Credential in logs: only the Authorization header is accepted; query strings are never logged; audit records have no credential (AC-8, AC-25).
  - Rate-limit evasion by IP rotation or sharing: key by verified subject; a fallback by remote address for unauthenticated routes (webhook). No limit exists on unauthenticated 401 traffic itself (see risk R-4).
  - Webhook forgery: DEC-1.
  - Audit tamper resistance (NFR-7): single-line logs are not tamper-resistant; the store and retention are OQ-7 and not met by logs alone.

### 12.5 dependencies

All names; versions are those managed by the Boot 3.2.0 BOM unless a version is stated. **None may be added to a build file until the ADR that authorises it is `accepted`.** Cody stops an AC whose design needs one that is not accepted.

```
- adr:     ADR-0001..ADR-0006 must be accepted before any build-file edit
- lib:     spring-boot-starter-oauth2-resource-server   gateway (reactive), account-service, later transaction/payment   [ADR-0001]
- lib:     spring-boot-starter-security                  comes with the above; account-service needs it explicitly if absent  [ADR-0001]
- lib:     spring-boot-starter-oauth2-client             transaction-service, fraud-detection-service (client credentials)    [ADR-0002]
- lib:     flyway-core (+ flyway-mysql if the managed version needs it; confirm)  account-service                            [ADR-0004]
- lib:     banking-auth-commons (new module, plain Java)  gateway (model only), account, transaction, fraud                    [ADR-0006]
- test:    spring-security-test                          [ADR-0001]
- test:    a MySQL 8 instance for migration tests: Testcontainers (needs its own ADR) or a CI service container (Rex)  [ADR-0004, D-7]
- test:    JDK built-in HTTP server as a stub JWKS endpoint (no dependency); RSA test keys generated at test time (no key in the repo)
- not added: a JSON log encoder. v1 audit lines are single-line key=value through the logging framework already present. Structured JSON on Boot 3.2.0 would need a dependency (separate ADR).
- service: identity provider (issuer, JWKS, client-credentials clients; test tenant)                     [ADR-0001, Rex]
- service: Redis (rate limiter; exists)
- config:  trust settings and service client secrets per environment, from env vars or a secret store (OQ-3, Rex)
- infra:   Rex: stop publishing service ports (NFR-6), TLS to the gateway (NFR-4), provider in compose, Docker build contexts for ADR-0006
- ado:     none (ADO not used)
- pred:    requirement.md depends on this story reaching design_approved
```

Out-of-support base: Boot 3.2.0 and Spring Cloud 2023.0.0 are past open-source support (see ADR-0001). Not fixed here.

### 12.6 architecture_diagrams

```
Selected: 1 (ER), 2 (API flow). Standalone C4/deployment diagrams not produced (offer: sdlc-draw-architecture-diagrams after the ADRs are accepted).
```

#### Data model (ER)

```mermaid
erDiagram
    CUSTOMER ||--o{ ACCOUNT : owns
    CUSTOMER {
        string id PK
        string idp_issuer
        string idp_subject
        string name
        string email
        string phone
        string status
    }
    ACCOUNT {
        string id PK
        string account_number UK
        string customer_id FK
        string account_holder_name
        string email
        string phone
        string status
        decimal balance
    }
    CUSTOMER_MIGRATION_REPORT {
        long id PK
        string account_number
        string reason
    }
```

#### API flow (sequence)

```mermaid
sequenceDiagram
    participant C as Customer client
    participant G as API Gateway
    participant A as account-service
    participant D as MySQL
    participant T as transaction-service
    C->>G: GET /api/v1/accounts/{n} + Bearer token
    G->>G: strip identity headers, check header, validate token, audit
    G->>A: forward Authorization unchanged, X-Correlation-ID
    A->>A: validate token again, build CallerIdentity
    A->>D: find Customer by issuer+subject, check ACTIVE
    A->>D: find account by number, compare customerId
    alt owner
        A-->>C: 200 account
    else foreign or unknown
        A-->>C: 404 ErrorResponse (audited as AUTHZ_DENIED if foreign)
    end
    Note over T,A: SAGA: transaction-service gets a client-credentials token,<br/>calls deduct/credit with it, account-service requires SERVICE role
```

### 12.7 test_preview

Tools: JUnit 5 with Spring Boot Test (`WebTestClient` for the reactive gateway, `MockMvc` for account-service), the stub JWKS server and generated keys described in 12.5, JMeter for the performance row. No test exists in any service today, so the test base is part of the work. Test ID prefix `AUTH.`. Every AC and every edge case has at least one row.

| Source | Test ID | Layer | Tool |
|---|---|---|---|
| AC-1 | `AUTH.AC-1.gateway` | Integration | JUnit 5 + WebTestClient |
| AC-2 | `AUTH.AC-2.gateway` (every existing route) | Integration | JUnit 5 + WebTestClient |
| AC-3 | `AUTH.AC-3.gateway` (malformed, bad signature, `alg:none`, HS256, wrong issuer) | Integration | JUnit 5 + WebTestClient |
| AC-4 | `AUTH.AC-4.gateway` (just inside and just outside skew) | Integration | JUnit 5 + WebTestClient |
| AC-5 | `AUTH.AC-5.gateway` | Integration | JUnit 5 + WebTestClient |
| AC-6 | `AUTH.AC-6.body` (generic body, WWW-Authenticate has no error detail, no credential echo) | Integration | JUnit 5 + WebTestClient |
| AC-7 | `AUTH.AC-7.defaultdeny` (new route without auth config still 401; allow-list is exactly two entries; `/actuator/gateway` not served) | Integration | JUnit 5 + WebTestClient |
| AC-8 | `AUTH.AC-8.channel` (query and body credential rejected; log capture has no credential) | Integration | JUnit 5 + WebTestClient + log capture |
| AC-9 | `AUTH.AC-9.strip` | Integration | JUnit 5 + WebTestClient |
| AC-10 | `AUTH.AC-10.identity` (downstream sees caller built from token) | Integration | JUnit 5 + MockMvc |
| AC-11 | `AUTH.AC-11.direct` (forged header, no token, to the service) | Integration | JUnit 5 + MockMvc |
| AC-12 | `AUTH.AC-12.paramsurf` (path, query, header, body each) | Integration | JUnit 5 + MockMvc |
| AC-13 | `AUTH.AC-13.s2s` (token fetch, Feign call, account accepts; customer token gets 403) | Integration | JUnit 5 + MockMvc + stub token endpoint |
| AC-14 | `AUTH.AC-14.constraint` (insert without customer fails at the database) | Integration | JUnit 5 + MySQL 8 |
| AC-15 | `AUTH.AC-15.owner` | Integration | JUnit 5 + MockMvc |
| AC-16 | `AUTH.AC-16.migration` (twice on representative data, report content) | Integration | JUnit 5 + MySQL 8 |
| AC-17 | `AUTH.AC-17.primitive` (valid, absent, invalid) | Unit | JUnit 5 |
| AC-18 | `AUTH.AC-18.idor` (foreign equals unknown response, no state change) | Integration | JUnit 5 + MockMvc |
| AC-19 | `AUTH.AC-19.owner` | Integration | JUnit 5 + MockMvc |
| AC-20 | `AUTH.AC-20.role` (403 and audit record) | Integration | JUnit 5 + MockMvc |
| AC-21 | `AUTH.AC-21.fakecaller` (checks run with `FakeCaller`, no gateway or provider) | Unit | JUnit 5 |
| AC-22 | `AUTH.AC-22.key` (key is subject; 401 consumes nothing) | Integration | JUnit 5 + WebTestClient + Redis test instance |
| AC-23 | `AUTH.AC-23.sameip` | Integration | JUnit 5 + WebTestClient + Redis test instance |
| AC-24 | `AUTH.AC-24.hook` (a test route with its own numbers needs no code change) | Integration | JUnit 5 + WebTestClient |
| AC-25 | `AUTH.AC-25.audit` | Integration | JUnit 5 + log capture |
| AC-26 | `AUTH.AC-26.audit` | Integration | JUnit 5 + log capture |
| AC-27 | `AUTH.AC-27.correlation` (valid kept, invalid replaced, returned, in audit) | Integration | JUnit 5 + WebTestClient |
| AC-28 | `AUTH.AC-28.secrets` (gitleaks at G1; no key or secret in test resources) | Pipeline | gitleaks (G1) |
| AC-29 | `AUTH.AC-29.failclosed` (each missing setting: startup fails, message names the setting, not its value) | Integration | JUnit 5 |
| AC-30 | `AUTH.AC-30.rotation` (new key accepted without restart; old key until expiry) | Integration | JUnit 5 + stub JWKS |
| EC-1 | `AUTH.EC-1.skew` | Integration | JUnit 5 |
| EC-2 | `AUTH.EC-2.idp-down` (cached key works; unknown key fails closed; behaviour after cache expiry proven, not assumed) | Integration | JUnit 5 + stub JWKS |
| EC-3 | `AUTH.EC-3.notonboarded` | Integration | JUnit 5 + MockMvc |
| EC-4 | `AUTH.EC-4.blocked` | Integration | JUnit 5 + MockMvc |
| EC-5 | `AUTH.EC-5.headers` (duplicate, oversized) | Integration | JUnit 5 + WebTestClient |
| EC-6 | `AUTH.EC-6.casing` | Integration | JUnit 5 + WebTestClient |
| EC-7 | `AUTH.EC-7.cors` | Integration | JUnit 5 + WebTestClient |
| EC-8 | `AUTH.EC-8.redis-down` | Integration | JUnit 5 + WebTestClient |
| EC-9 | `AUTH.EC-9.noip` (no exception, fallback key) | Unit | JUnit 5 |
| EC-10 | `AUTH.EC-10.subject` | Integration | JUnit 5 + WebTestClient |
| EC-11 | `AUTH.EC-11.migration` | Integration | JUnit 5 + MySQL 8 |
| EC-12 | `AUTH.EC-12.staff` (allowed only by role, always audited) | Integration | JUnit 5 + MockMvc |
| EC-13 | `AUTH.EC-13.forwarded` | Integration | JUnit 5 + MockMvc |
| EC-14 | `AUTH.EC-14.paths` (double slash, `%2f`, `..`, `;x`, trailing slash, case, on every route) | Integration | JUnit 5 + WebTestClient |
| EC-15 | `AUTH.EC-15.webhook` (no or bad signature rejected, no state change; valid one accepted) | Integration | JUnit 5 + MockMvc (payment-service) |
| EC-16 | `AUTH.EC-16.replay` (documents accepted risk: valid replay inside lifetime accepted; beyond lifetime rejected) | Integration | JUnit 5 |
| EC-17 | `AUTH.EC-17.health` (reachable, no details) | Integration | JUnit 5 + WebTestClient |
| DEC-1 | `AUTH.DEC-1.webhook-signature` (also unit test of the HMAC compare) | Unit and Integration | JUnit 5 |
| DEC-2 | `AUTH.DEC-2.failmode` (per method) | Integration | JUnit 5 + WebTestClient |
| DEC-3 | `AUTH.DEC-3.dupheader` | Integration | JUnit 5 + WebTestClient |
| DEC-4 | `AUTH.DEC-4.subject-shape` | Unit | JUnit 5 |
| DEC-5 | `AUTH.DEC-5.lifetime` | Unit | JUnit 5 |
| DEC-6 | `AUTH.DEC-6.crosscaller` | Integration | JUnit 5 + MockMvc |
| DEC-7 | `AUTH.DEC-7.nosvctoken` | Integration | JUnit 5 + stub token endpoint |
| DEC-8 | `AUTH.DEC-8.blocked-own` | Integration | JUnit 5 + MockMvc |
| DEC-9 | `AUTH.DEC-9.quarantine` | Integration | JUnit 5 + MySQL 8 |
| DEC-10 | `AUTH.DEC-10.rerun` (twice, and after an interrupted run) | Integration | JUnit 5 + MySQL 8 |
| DEC-11 | `AUTH.DEC-11.numbers` | Integration | JUnit 5 + MockMvc |
| DEC-12 | `AUTH.DEC-12.blocked-route` | Integration | JUnit 5 + WebTestClient |
| DEC-13 | `AUTH.DEC-13.cors-dedupe` | Integration | JUnit 5 + WebTestClient |
| DEC-14 | `AUTH.DEC-14.xff` | Unit | JUnit 5 |
| DEC-15 | `AUTH.DEC-15.second-account` | Integration | JUnit 5 + MockMvc |
| NFR-1 | `AUTH.perf` (token validation overhead; target undefined, OQ-14) | Load | JMeter |
| NFR-9 | `AUTH.sast` (no new Medium or higher finding) | Pipeline | Opengrep (G3-Static) |
| Security posture | `AUTH.authz.matrix` (every operation in 12.2 against every caller type, plus no-token and expired) | Integration | JUnit 5 + MockMvc / WebTestClient |

Tess's `test_preview` audit has **not** been done.

### 12.8 ux

`n/a — no screens in this story; sign-in screens are out of scope (OQ-8)`

### 12.9 Decisions for the Tech Lead, open exit-gate items, risks, self-review

**Decisions the Tech Lead must make** (nothing is assumed accepted):

| ID | Decision | Aldo's recommendation | Where | Status |
|---|---|---|---|---|
| D-1 | Accept, change or reject ADR-0001 (provider and token format), and D-1b: Keycloak or managed service for production | OIDC with signed JWT, validated at the gateway; Keycloak for dev/test; production provider per bank procurement | ADR-0001 | decided: recommendation accepted (option b) for provider and token format (ADR-0001 accepted; Keycloak for dev/test only). D-1b production provider: open - needs Tech Lead answer (no answer given) |
| D-2 | ADR-0002 (service trust and service identity) | Services validate the forwarded token; client-credentials service tokens; gateway 404 for service-only paths | ADR-0002 | decided: recommendation accepted (option b) |
| D-3 | ADR-0003 (customer model, subject mapping by lookup) and rate-limit key = token subject (AC-22 says "customer ID") | Option B; lookup mapping; key by subject | ADR-0003 | decided: recommendation accepted (option b) |
| D-4 | How an identity is bound to a migrated customer (onboarding) and who does it | Audited staff-run binding; no automatic bind on an unverified email | ADR-0003, OQ-8 | decided: recommendation accepted (option b) |
| D-5 | Who may block an account: AC-18 lists block as a customer action, AC-20 uses it as a staff-only example | Owner or staff | 12.2 | open - needs Tech Lead answer (no answer given) |
| D-6 | Include transfer-from ownership (and history, verify, payment order creation) in this story, or accept that those routes are authenticated but not ownership-checked until later stories | Include transfer, history and verify now, or release only together with the sibling story | R-1 | open - needs Tech Lead answer (no answer given) |
| D-7 | Migration test database: Testcontainers (needs ADR) or a pipeline MySQL container | Pipeline container (Rex), no new test dependency | ADR-0004 | decided: recommendation accepted (option b) |
| D-8 | May one customer have several accounts? Today `existsByEmail` forbids a second account and echoes the email; after Option B this rule conflicts with the model | Allow several, remove the email check, stop echoing the email (Ada to amend the AC) | DEC-15 | open - needs Tech Lead answer (no answer given) |
| D-9 | Role and scope names per caller type and per endpoint (OQ-9) | `CUSTOMER`, `STAFF`, `SERVICE` as in 12.2 | 12.4 | decided: recommendation accepted (option b) |
| D-10 | ADR-0004 (Flyway for account-service) | Accept | ADR-0004 | decided: recommendation accepted (option b) |
| D-11 | ADR-0005 (lifetime, no deny-list) and **written acceptance of the replay risk** | Accept, 10 minutes, ceiling 15 | ADR-0005 | decided: recommendation accepted (option b); replay risk accepted in writing: Tech Lead, 2026-12-02: "accept all" -> "option b" (10 minutes, ceiling 15, no deny-list) |
| D-12 | ADR-0006 (shared library, Docker context change) | Accept | ADR-0006 | decided: recommendation accepted (option b) |
| D-13 | OQ-12: one story or a Feature with child stories; the design spans gateway, account-service, a shared module, a migration and the payment-service webhook fix | Feature with four child stories (Ada's recommendation); this design splits cleanly along them | Section 14 | decided: recommendation accepted (option b) (spec-structure decision, recorded as accepted per option b) |
| D-14 | OQ-13 fail mode of the rate limiter, OQ-7 audit store and retention, OQ-11 CORS and the payment-service change | Defaults as stated in 12.1 and DEC-2, DEC-13 | Section 14 | decided: recommendation accepted (option b) |
| D-15 | Webhook: confirm it ships only together with the signature verification (DEC-1) | Yes | DEC-1 | decided: recommendation accepted (option b); webhook ships only together with signature verification: Tech Lead, 2026-12-02: "accept all" -> "option b" |

**Exit-gate items still open (why `design_approved` cannot be recorded yet):**
1. ADR-0001 to ADR-0006 are now `accepted` (Tech Lead, "accept all" -> "option b", 2026-12-02). ADR-0001 covers Keycloak for dev/test only; production provider D-1b is open.
2. The OpenAPI delta is in 12.2 only; `docs/api/openapi.yaml` is untouched and has not been linted (this task was told not to edit it). The framework quality bar wants it written in the same edit; the Tech Lead either accepts the implementing-PR route (as Section 4 says) or asks for it before approval.
3. Tess's `test_preview` audit is not done.
4. Decisions: D-1 to D-15 are recorded as accepted per option b except D-1b, D-5, D-6, D-8, which stay open and need the Tech Lead's own answer (status column above). D-5, D-6 and D-8 can change the ACs and the design (block endpoint, ownership routes in or out of this story, several accounts per customer).
5. `agent.md §12` still has placeholders for domain, backend language and framework, datastores, cloud, SLOs, cross-project registry. Aldo took Java 17, Boot 3.2.0, MySQL 8, Redis, Kafka from the code and compose file, not from §12. The Dev Lead fills §12.

**Risks left open:**
- R-1: after this story, transaction-service and payment-service routes require a valid token but do not check ownership (AS-7 defers them): any authenticated customer could transfer from, read the history of, or create payment orders for another customer's account number. Highest residual risk (D-6).
- R-2: the payment webhook accepts unsigned requests today (DEC-1). The spec marked this "not assessed"; the code shows no verification. It is a live defect independent of this story.
- R-3: Kafka consumers act on any message with no authentication (account credit and block). Not covered by any ADR here.
- R-4: no limit on unauthenticated 401 traffic or token-validation CPU; needs an edge limit or WAF (Rex).
- R-5: Boot 3.2.0 and Spring Cloud 2023.0.0 are out of open-source support; the security layer is built on top. SCA was not run.
- R-6: until onboarding and binding exist (OQ-8, D-4) no customer can use the API; the story is not releasable alone.
- R-7: several framework behaviours were assumed from knowledge, not tested here: default bearer-token converter reading only the first Authorization header, flattening of an array `sub`, the default `WWW-Authenticate` content, JWKS cache behaviour when the provider is down, the default Redis rate-limiter failure behaviour (fail open), and path-pattern handling of trailing slashes and encoded characters. Each has a named test row; the implementer must confirm the behaviour and adjust.

**Design self-review (Design Compliance checklist, Aldo's run, 2026-12-02):**

| Check | Result |
|---|---|
| `data_model` typed entities, no prose or ORM stubs | Pass |
| `api_contract` written to `docs/api/openapi.yaml` | **Not met** (inline only, by instruction) |
| `edge_cases` at least 3, unique IDs, each with a negative test | Pass (EC-1 to EC-17, DEC-1 to DEC-15) |
| `security` five sub-fields filled; posture not below a parent Feature | Pass (no parent Feature; stand-alone) |
| `dependencies` complete, no unknowns | Partly: versions are BOM-managed; `flyway-mysql` need and test database are open (D-7) |
| `test_preview` covers every AC, every edge case, security posture, perf | Pass on coverage; **audit by Tess not done** |
| An ADR at `accepted` for every structural decision | **Not met** (six `proposed`) |
| Each ADR has at least two real alternatives and a recommendation | Pass |
| `docs/integrations.md` row for the identity provider | Pass (added as `proposed`) |
| No pending_design left in this file | Pass (replaced by the fields above) |
| Approved requirements text unchanged | Pass, except the header line fix at the user's request |
| Anything compiled, run or scanned | **No.** Design only: no code written, nothing built, no scanner or test run, no dependency or build file touched |

Result: the exit gate is **not** passed. Aldo does not ask for `design_approved`.

## 13. definition_of_done

```
[ ] All ACs (AC-1 to AC-30) have passing automated tests; each AC maps to at least one test
[ ] Each edge case (EC-1 to EC-17) that the design keeps has a negative test
[ ] Tests prove that a request with no, invalid, expired, wrong-audience and algorithm-"none" credentials
    gets 401 on every existing gateway route (AC-2 to AC-5, AC-7)
[ ] A test proves that customer A cannot read or change customer B's account by any of path, query,
    header or body (AC-12, AC-18)
[ ] A test proves a direct call to a service with a forged identity header is rejected (AC-11)
[ ] A test proves transaction-service and fraud-detection-service still reach account-service (AC-13)
[ ] A test proves two customers behind one IP are limited independently (AC-23)
[ ] A secret scan (gitleaks) is clean and a test proves startup fails without trust configuration (AC-28, AC-29)
[ ] The account migration runs twice on a copy of representative data with the same result,
    and its report lists every unlinked account (AC-16)
[ ] docs/api/openapi.yaml contains the 401/403/429 responses and is Spectral lint-clean (if enabled in agent.md §12.5)
[ ] No new SAST finding of severity Medium or higher; no secret in the repository
[ ] Coverage on changed lines >= 80% (agent.md §6 default)
[ ] ADRs are accepted for the authentication approach, the internal trust model, the customer identity model,
    and every new dependency, before any build-file edit
[ ] docs/integrations.md has a row for the identity provider
[ ] Audit records for authentication success, failure and authorisation denial are visible in the chosen store (AC-25, AC-26)
[ ] Release note drafted, including the breaking change: unauthenticated callers of existing endpoints now get 401
[ ] ADO sync-back performed at each status transition (once ADO is connected)
```

## 14. Open questions for the Tech Lead

Blocking questions are marked **(blocks approval)**: they must be answered before `requirements_approved`, or the Tech Lead explicitly accepts the proposed default.

| ID | Question | Options (not decided here) | Proposed default | Blocks |
|---|---|---|---|---|
| OQ-1 | **(blocks approval)** What issues the credentials, and in what format? An ADR is required and no dependency may be added until it is accepted. | (a) Bank-run OIDC provider, for example Keycloak, with the gateway as an OAuth2 resource server validating signed JWTs. (b) Managed cloud identity service (for example Azure AD B2C / Entra External ID, Auth0, Okta). Same gateway validation. (c) A new in-house `auth-service` that issues JWTs (most code, most security risk, most PCI audit scope). (d) Opaque tokens checked by calling the provider's introspection endpoint on each request (simple to revoke, adds latency and a runtime dependency). | None. Ada recommends the choice be made among (a) and (b) for a bank, and that building an issuer in-house (c) be avoided, but this is the Tech Lead's decision. | AC-1 to AC-8, AC-30, all build-file edits |
| OQ-2 | **(blocks approval)** How do services know a request came through the gateway and who the caller is? | (a) Network isolation only (no published service ports) plus a trusted identity header. Weakest. (b) The gateway forwards the original token and each service validates it too (defence in depth, each service needs the security library). (c) The gateway issues a short-lived internal token or signed header that services verify. (d) mutual TLS between services. Also: how do services get a service identity for the SAGA calls (client credentials from the same provider, a per-service key, mTLS)? | Ada leans to (b) or (c) so that a direct call fails (AC-11) even if the network is misconfigured. Decision and ADR needed. | AC-10, AC-11, AC-13 |
| OQ-3 | Where do signing and trust keys and secrets live per environment? | Env vars as today, a secret manager, a Kubernetes or CI secret store. | Env vars locally and in CI; secret store for production, Rex confirms. | AC-28 to AC-30 |
| OQ-4 | **(blocks approval)** Token lifetime and revocation: how fast must a blocked customer or a stolen token stop working? | Short lifetime only; short lifetime plus a deny-list in Redis (Redis already exists); introspection (OQ-1d). Refresh-token handling belongs to the provider. | Short lifetime (5 to 15 min), no deny-list in v1, risk accepted in writing (EC-16). | EC-4, EC-16, NFR-3 |
| OQ-5 | **(blocks approval)** Customer model: Option A, B or C (Section 8)? And how is the schema change delivered given there is no migration tool and `ddl-auto: update` is used (A12F)? | Add a migration tool (new dependency, ADR); a one-off reviewed SQL script run by Rex; keep `ddl-auto` and a nullable column during migration then tighten. | Option B (minimal). Migration approach to be decided in the ADR. | AC-14 to AC-16 |
| OQ-6 | One owner per account, or joint accounts and delegated access in scope? | One owner (v1) or an `account_owner` link table now. | One owner in v1. | AC-14, EC-12 |
| OQ-7 | Where must audit records go and how long are they kept? Are they separated from application logs (tamper resistance)? | Log stack (ELK-style), a DB table, a Kafka topic (Kafka already exists), a mix. | Structured log lines to the platform log stack in v1. Retention per compliance (CC OQ-8, CC OQ-12). | AC-25, AC-26, NFR-7 |
| OQ-8 | Registration, sign-in screens, password reset and MFA: out of scope here, but who delivers them and when? Is MFA required before this goes to real customers? Does the existing transaction OTP count? | A separate Feature for onboarding and login; MFA handled by the provider (OQ-1); transaction OTP only. | Out of this story. Needs an owner and a Feature, otherwise customers cannot get a token. | Release, not coding |
| OQ-9 | Which caller types and roles exist? Who may create accounts, block accounts, call `deduct` and `credit`? | customer, staff/operations, service. Role names and the permission per endpoint. | Customer: own accounts only. Staff: block and read (to define). Service: `deduct`, `credit`, `balance`. Account creation by customer (self-service) unless the Tech Lead says staff-only. | AC-15, AC-20 |
| OQ-10 | The payment webhook cannot carry a customer token. Is it exempt from gateway authentication with the Razorpay signature as its only control? Is the signature check in `payment-service` already correct and tested? (not assessed here) | Exempt at gateway and verify signature in the service (as today); put the webhook on a separate public route with an IP allow-list as well. | Exempt, verify signature in the service, review as part of the security review. | AC-7, EC-15 |
| OQ-11 | Is fixing the wide-open CORS in `payment-service` and moving CORS to the gateway part of this story? | Include; or log in `docs/deferred-work.md` and do later. | Include a gateway-level CORS policy; Lex to decide whether the payment-service change is deferred. | EC-7 |
| OQ-12 | **(blocks approval)** Scope and size: is one story right? The change spans the gateway, account-service (model, migration, ownership on existing endpoints) and a shared authorisation module, and the existing endpoints become 401 without a token (a breaking change for the FE and tests). | One story as written; or a Feature with child stories: (1) gateway authentication and identity propagation, (2) customer identity model and migration, (3) authorisation primitives and ownership on account endpoints, (4) per-customer rate limiting and audit. Also, where does the shared module live (library vs copy per service)? A new shared module is a structural choice. | Ada recommends the Feature with four stories and a stand-alone approval for story (1) first, because (1) and (2) are the real blockers of the credit card story. Tech Lead decides. | Approval, ADO structure |
| OQ-13 | When Redis (rate limiter) is unavailable, should the gateway fail open (Spring default) or fail closed? | Fail open (availability) or fail closed (safety), maybe per route. | Fail closed for money-moving and card routes, fail open for read-only low-risk ones. Tech Lead decides. | EC-8 |
| OQ-14 | Latency, availability and peak load targets for the gateway after adding auth? | Numbers from the Tech Lead or SRE. | NFR-1 stays an assumption until given. | NFR-1 |
| OQ-15 | Who is the story's `owner` and `tech_lead`, and which Epic or Feature is the parent (or stand-alone)? | n/a | n/a | Approval |
| OQ-16 | Should failed-login patterns (many 401s from one source or for one customer) raise an alert or a temporary block? | Alert only; temporary block; nothing in v1. | Audit only in v1; alerting as a later story (needs an operations owner). | AC-25 follow-up |

## 15. Gap analysis (flags, not silent fixes)

- The brief for the credit card story assumed existing gateway authentication. It does not exist (A1F, A2F). This story is therefore a **blocking prerequisite**, and it changes the behaviour of every existing endpoint (401 for unauthenticated callers). The FE and any scripts that call the gateway today will break until they present a credential.
- Without a decision on OQ-2 the gateway check can be bypassed through the published service ports (A8F). The gateway-only work would give a false sense of security.
- The ownership AC only has real meaning once existing accounts are linked to customers (AC-16). The share of accounts that can be matched automatically is unknown and may need business input.
- This story does not define how a customer gets their first credential (OQ-8). Without that, the feature cannot be used by real customers even if every AC passes.
- `product-context.md` is still the empty template, so the personas and the "staff" and "service" callers are assumed.
- Findings for `docs/deferred-work.md` (unrelated, not fixed here): root MySQL user in compose and services (A13F), `key-id: rzp_` literal in `payment-service/application.yml` (FP-05 candidate), error message with email echo (A15F), null remote-address dereference in `RateLimiterConfig` (A3F; touched by AC-22 and EC-9, so it will be fixed in this story).
- No Phase 02 field has been invented. `data_model`, `api_contract`, `security` (technical) and `test_preview` are `pending_design`.

## 16. effort_tracking

```yaml
effort_tracking:
  - phase: requirements
    buddy: Ada
    estimated_hours: 2.5   # draft plus code reading, based on 30 ACs and 16 open questions; no prior data
    actual_hours:
    started: 2026-12-02
    completed:
  - phase: design
    buddy: Aldo
    estimated_hours: null   # no prior data and no estimate was given before the work started; not invented
    actual_hours: null      # not measured by the buddy; the Tech Lead or Sam fills it if wanted
    started: 2026-12-02
    completed:              # open: design not approved
```

## Approval record (Phase 01)

- **decision**: `requirements_approved`
- **approver**: Tech Lead (self-identified by the user in the chat)
- **date**: 2026-12-02
- **approval evidence (verbatim)**: the Tech Lead said "approve it"; Lex asked which document; the Tech Lead answered "both". ("approve it" -> "both")
- **recorded by**: Ada, on Lex's request
- **Open questions remain open.** This approval does not resolve OQ-1 to OQ-16 (including the ones marked "blocks approval": OQ-1, OQ-2, OQ-4, OQ-5, OQ-12). They are inputs to Aldo's Phase 02 design and ADRs, where the proposed defaults are not decisions until recorded there.
- **Dependency**: `requirement.md` (Customer Credit Card Details API) depends on this story. The card API cannot reach `design_approved` or implementation before this story's design is approved (`design_approved`).

## 17. ado_sync_log

```
2026-12-02  No sync. ADO is not connected and no work item exists. Status stays draft.
2026-12-02  Status draft -> requirements_approved. Approval: Tech Lead (self-identified), "approve it" -> "both".
            ADO not used on this project; sync skipped. Decision: user said 'we dont have azure for now so ignore that' (2026-12-02)
```

## 18. Revision History

| Rev | Date | Author | Summary of changes |
|-----|------|--------|--------------------|
| 1.0 | 2026-12-02 | Ada (for Lex) + Ranbir Singh | Initial draft: authentication at the gateway, verified identity propagation, customer identity model options (recommend Option B), authorisation primitives, per-customer rate limiting, audit logging, key handling. 30 GIVEN/WHEN/THEN ACs, 17 edge cases, NFRs, 16 open questions, and the list of requirement.md ACs and open questions it unblocks. |
| 1.1 | 2026-12-02 | Ada (for Lex) + Ranbir Singh | Recorded Tech Lead requirements approval ("approve it" -> "both"): status draft -> requirements_approved, approval record added, ado_sync_log entry (ADO not used, sync skipped). Open questions remain open as inputs to Aldo's design. No other content changed. |
| 1.2 | 2026-12-02 | Aldo (for Lex) + Ranbir Singh | Header line 2 corrected: it said "Nothing here is approved", which no longer matched `requirements_approved`. No other content changed. |
| 1.3 | 2026-12-02 | Aldo (for Lex) + Ranbir Singh | Phase 02 design DRAFT: Section 12 replaced `pending_design` with data_model, api_contract delta, technical edge cases DEC-1 to DEC-15, security, dependencies, ER and sequence diagrams, test_preview for every AC and edge case, Tech Lead decision list (D-1 to D-15), open exit-gate items, risks and design self-review. Added effort_tracking row. Six ADRs written as `proposed` (0001 to 0006). Status unchanged (`requirements_approved`); `design_approved` not given. Requirements text in Sections 1 to 11 and 13 to 15 untouched (Section 15's last bullet about `pending_design` is now historical). |
| 1.4 | 2026-12-02 | Aldo (for Lex) + Ranbir Singh | Recorded Tech Lead decisions in 12.9 ("accept all" -> "option b"): D-1..D-15 marked accepted (D-11 replay risk and D-15 webhook-with-signature quoted) except D-1b, D-5, D-6, D-8, left open (no answer given). ADR-0001..0006 set to accepted. design_approved NOT set. No design content changed. |
