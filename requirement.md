# Requirement — Customer Credit Card Details API (read-only)

> Draft produced by Ada (Phase 01) from the Story template (`framework/specs/_TEMPLATE_story.md`), adapted to a single `requirement.md`.
> ADO is not used on this project (logged override): no work item exists. Status is `requirements_approved` (Tech Lead, 2026-12-02); `design_approved` is not given. Open questions remain open (see the approval record).
> **Depends on**: `requirement-auth-identity.md` (Authentication and Customer Identity). It unblocks OQ-2, OQ-3 and AC-12, AC-13, AC-14 (also AC-15 and AC-17 mechanisms) of this file.

## id

- **level**: `story` (provisional, confirm when the ADO item is created)
- **ado_id**: TBD — pending ADO
- **spec file name when created**: `specs/US-####.md` (rename from this file once the ADO ID exists)
- **parent_feature**: `null` (stand-alone, needs Tech Lead approval)
- **type**: `feature`
- **owner**: TBD
- **tech_lead**: TBD
- **status**: `requirements_approved`
- **brownfield_mode**: true (`agent.md §12.10`). This is new backlog work, so it gets a full spec, not a lite spec.

---

## 1. Summary

The front end (FE) needs to show a logged-in customer their credit card details. This story adds a **read-only** REST API, reached through the API Gateway, that returns the customer's own credit cards: card holder name, **masked** card number (last 4 digits only), expiry, card type/network, credit limit, available balance and status.

Why it matters: customers can see their card at a glance without calling support. Because card data is regulated (PCI-DSS), the API is designed so the full card number (PAN) and CVV can never leave the backend.

The API only reads. Adding, blocking, updating or deleting cards is out of scope.

## 2. Findings from the current codebase (inputs to the requirements)

These were read from the repo on 2026-12-02. They shape the assumptions and open questions below.

| # | Finding | Source | Impact |
|---|---|---|---|
| F1 | There is **no credit card concept** anywhere: no entity, table, DTO or endpoint. | `account-service/.../model/` has only `Account`, `AccountStatus`, `AccountType` | The data source for card details is an open question (OQ-1). |
| F2 | There is **no authentication** in the gateway or in any service. `api-gateway` has no Spring Security / JWT dependency, and its `application.yml` has no auth filter. `account-service` has no Spring Security either. | `api-gateway/pom.xml`, `application.yml`, `account-service/pom.xml` | The brief assumed "existing gateway auth". It does not exist. Authentication and a caller identity are a prerequisite (OQ-2). Any existing account endpoint is currently open to anyone who can reach it. |
| F3 | `Account` has **no customer / owner ID**. It holds `accountHolderName`, `email`, `phone` only. | `account-service/.../model/Account.java` | The ownership check (customer sees only their own cards) has no key to join on. A customer identifier is needed (OQ-3). |
| F4 | The gateway rate limiter keys on the **client IP address**. | `api-gateway/.../RateLimiterConfig.java` | IP-based limiting is weak for a per-customer sensitive read (shared NAT, proxies). Per-user limiting is wanted (AC-13). |
| F5 | The gateway routes `/api/v1/accounts/**` to `account-service:8081` with 10 req/s, burst 20. There is no `/api/v1/cards` route. | `api-gateway/src/main/resources/application.yml` | A new gateway route (or a nested path under `/accounts`) is needed (OQ-4). |
| F6 | `docs/api/openapi.yaml` is an empty scaffold (`paths: {}`). | `docs/api/openapi.yaml` | No contract to extend. The implementing PR adds this one (not edited now). |
| F7 | Existing controllers return domain DTOs and plain strings. There is no shared `ErrorResponse`. | `AccountController.java` | The error format for this API is decided at design (Phase 02). |
| F8 | `account-service` uses Java 17, Spring Boot 3.2.0, JPA/MySQL (`account_db`), Lombok, Actuator, Validation. | `account-service/pom.xml` | Stack is `java`. |
| F9 | `product-context.md` is still the unfilled template: no personas or glossary. | `product-context.md` | Persona below is assumed. |

### Owning service recommendation

**Recommended: `account-service`** for this story. It already owns customer and account data and the `account_db` MySQL schema, and the gateway already routes to it. This keeps the first version small: no new deployable, no new route target, no new inter-service call.

**Alternative worth an ADR: a dedicated `card-service`.** Card data is PCI-scoped, and keeping it in its own service narrows the PCI audit boundary (separate DB credentials, separate network policy, smaller blast radius). `account-service` currently has no security controls at all (F2), so putting PCI-scoped data there enlarges the audit scope. The Tech Lead should decide before design starts (OQ-5). Creating a new service is a structural decision and needs an accepted ADR.

## 3. User story and persona

As an **authenticated retail banking customer** using the digital banking front end,
I want to **see the details of my credit card(s) without the full card number being shown**,
so that I can check my limit, available balance, expiry and card status safely.

Persona (assumed, `product-context.md` is empty): *Retail customer*, signed in on web or mobile, holds one or more credit cards.

## 4. Scope

### In scope
- Read-only API through the API Gateway returning the authenticated customer's own credit card(s).
- Fields returned: card holder name, masked card number (last 4 only), expiry (month/year), card type/network, credit limit, available balance, status.
- Authentication, ownership check, audit logging, log hygiene, rate limiting, no-store caching headers.
- Intent-level security and PCI-DSS considerations (Section 8).

### Out of scope
- Adding, issuing, activating, blocking, freezing, updating or deleting a card.
- Returning full PAN, CVV/CVC, PIN, magnetic stripe/track data or any authentication data. Never, in any version of this API.
- Card transactions, statements, rewards, payment of the card bill (the Transaction and Payment services own those).
- Debit cards and prepaid cards (confirm: OQ-6).
- The FE screens (Faye owns UX; this story is the API only). No `ux:` block is written here.
- Building the authentication system itself (F2). It is a **dependency**, tracked as its own work item (OQ-2).
- Editing `docs/api/openapi.yaml` now. The implementing PR adds the contract.

## 5. Acceptance criteria

All ACs are GIVEN/WHEN/THEN, atomic and independent. Provisional resource paths are intent only; the final contract is Phase 02 (`pending_design`).

### Functional

```
AC-1  Customer with cards sees their cards
  GIVEN an authenticated customer who owns two credit cards
  WHEN  the FE requests the customer's card list through the API Gateway
  THEN  the response is 200
   AND  the body contains exactly those two cards and no other customer's cards

AC-2  Fields returned per card
  GIVEN an authenticated customer who owns a credit card
  WHEN  the FE requests that card's details
  THEN  the response contains cardHolderName, maskedCardNumber, expiryMonth, expiryYear,
        cardNetwork/type, creditLimit, availableBalance and status
   AND  creditLimit and availableBalance are decimal amounts with a currency code

AC-3  Masked card number format
  GIVEN a card whose real number ends in 4321
  WHEN  the card details are returned
  THEN  maskedCardNumber exposes only the last 4 digits (for example "**** **** **** 4321")
   AND  no other digit of the card number appears in the response

AC-4  Available balance rule
  GIVEN a card with credit limit 100000.00 and outstanding amount 25000.00
  WHEN  the card details are returned
  THEN  availableBalance is 75000.00
   AND  availableBalance is never negative and never greater than creditLimit

AC-5  Card status is exposed, blocked cards are still shown
  GIVEN a customer whose card status is BLOCKED (or EXPIRED, INACTIVE)
  WHEN  the card list is requested
  THEN  the card is returned with that status value
   AND  it is not omitted from the list

AC-6  Customer with no cards
  GIVEN an authenticated customer who has no credit card
  WHEN  the FE requests the card list
  THEN  the response is 200 with an empty list
   AND  it is not 404

AC-7  Single card by identifier
  GIVEN an authenticated customer who owns card C1
  WHEN  the FE requests the details of C1 by its card identifier
  THEN  the response is 200 with that card's details
   AND  the card identifier is an opaque ID, not the card number

AC-8  Unknown card identifier
  GIVEN an authenticated customer
  WHEN  the FE requests a card identifier that does not exist
  THEN  the response is 404 with a standard error body

AC-9  Malformed identifier
  GIVEN an authenticated customer
  WHEN  the FE requests a card identifier in an invalid format
  THEN  the response is 400 with a standard error body
   AND  the error body does not echo the raw input
```

### Read-only

```
AC-10  No write operations
  GIVEN the card endpoints exist
  WHEN  a client sends POST, PUT, PATCH or DELETE to a card resource path
  THEN  the response is 405 and no card data changes
```

### Security (mandatory)

```
AC-11  Full card number and CVV never returned
  GIVEN any card, in any status
  WHEN  any card endpoint responds (success or error)
  THEN  the response body, headers and error messages contain neither the full card number
        nor the CVV/CVC nor any PIN

AC-12  Authentication required
  GIVEN a request with no credentials, or an invalid or expired credential
  WHEN  it calls any card endpoint through the API Gateway
  THEN  the response is 401
   AND  no card data is returned

AC-13  Caller identity comes from the credential, not the request
  GIVEN an authenticated customer A
  WHEN  customer A sends a customer or user identifier of customer B in a path, query,
        header or body
  THEN  the identifier is ignored (or rejected)
   AND  only customer A's cards are ever returned

AC-14  Ownership check on a single card
  GIVEN customer A is authenticated and card X belongs to customer B
  WHEN  customer A requests card X by its identifier
  THEN  the response is 404 (403 if the Tech Lead prefers, see OQ-7)
   AND  the response does not reveal that card X exists
   AND  the attempt is recorded in the audit log

AC-15  Audit log of access
  GIVEN any call to a card endpoint (success, denied or failed)
  WHEN  the call completes
  THEN  an audit record is written with timestamp, customer ID, card ID(s) accessed (never the
        card number), action, outcome, correlation/request ID and source IP
   AND  the audit record contains no card number and no CVV

AC-16  No card data in application logs
  GIVEN any card request, success or error
  WHEN  application, access, gateway and exception logs are written
  THEN  they contain no full card number, no CVV, and no full response body of card endpoints
   AND  masked values and opaque card IDs are the only card identifiers logged

AC-17  Rate limiting per customer
  GIVEN an authenticated customer who exceeds the configured request rate for the card endpoints
  WHEN  the next request arrives
  THEN  the response is 429
   AND  the limit is applied per authenticated customer, not per client IP only

AC-18  Exposed only through the gateway
  GIVEN the deployed system
  WHEN  a client outside the internal network calls the card service port directly
  THEN  the call is not reachable
   AND  the same call through the API Gateway route is served

AC-19  Responses are not cacheable
  GIVEN any successful card response
  WHEN  it is returned
  THEN  it carries Cache-Control: no-store (and Pragma: no-cache)
```

## 6. Edge cases

Phase 01 view. Each must map to a negative test in Phase 02 `test_preview`.

```
EC-1   Customer has many cards (for example 10+): list is returned in a stable, documented order
EC-2   Card expiry date is in the past: returned with status EXPIRED, not hidden
EC-3   Outstanding amount exceeds credit limit (over-limit): availableBalance is shown as 0.00, not negative
EC-4   Card exists but its data source (card store / upstream) is unavailable: 503 with a standard
       error body, no stale or partial card data, no stack trace
EC-5   Upstream returns a card record with a missing field (null limit or balance): the API does not
       return a partial card as if complete; behaviour decided at design (OQ-9)
EC-6   Credential expires between gateway check and service call: 401, not a cached success
EC-7   Customer's account is closed or blocked: cards are still readable with the proper status
       (confirm: OQ-10)
EC-8   Concurrent balance change while reading: the response is internally consistent
       (limit, outstanding and available come from one read)
EC-9   Very large number of requests with random card IDs (enumeration attempt): rate limit applies and
       every miss is audited
EC-10  Card holder name contains non-ASCII characters: returned as UTF-8 without corruption
EC-11  Same request replayed (idempotent read): same result, no side effects, no audit gap
```

## 7. Non-functional requirements

| ID | Requirement | Note |
|---|---|---|
| NFR-1 | p95 latency of the card list through the gateway <= 300 ms at 50 requests/s | Assumption, confirm (OQ-11). Not measurable until a baseline exists. |
| NFR-2 | Availability of the endpoint follows the account-service target | Target not defined in the repo: unknown. |
| NFR-3 | Read-only database access for this API (a read-only DB user or read-only transaction) | Limits the damage of a bug or injection. |
| NFR-4 | Transport encryption (TLS) from client to gateway; internal hops per environment standard | PCI-DSS Req. 4. Docker Compose is plain HTTP today (F5), so this is an environment gap. |
| NFR-5 | Pagination is not required for v1 (cards per customer is small). If lists grow, add pagination before returning more than 50 | Assumption. |
| NFR-6 | API is versioned under `/api/v1/` like existing endpoints | Matches `AccountController`. |
| NFR-7 | Responses use JSON, UTF-8, with a standard error body (code, message, correlation ID) | Shared `ErrorResponse` decided at design. |

## 8. Security, privacy and PCI-DSS considerations (intent level)

Final design is Phase 02. These constrain it and must not be weakened.

- **auth**: gateway-validated credential (for example a signed JWT with a customer subject claim). The service must not trust a customer ID sent by the FE. **Does not exist today (F2).**
- **data_classification**: `restricted` (cardholder data).
- **pii**: card holder name, masked card number, expiry, credit limit and balance (financial), customer ID.
- **never stored or returned by this API**: full PAN, CVV/CVC, PIN, track data (PCI-DSS Req. 3.3, 3.2: no sensitive authentication data after authorisation).
- **PAN at rest**: this API needs only the last 4 digits. The preferred design is to store only last-4 plus an opaque token/reference, not the PAN. If a PAN is stored, Req. 3.5 (strong encryption, key management) applies and widens the audit scope.
- **PCI-DSS requirements noted**: 1 and 2 (network segmentation, secure config), 3 (protect stored data), 4 (encrypt in transit), 6 (secure development, input validation), 7 (least privilege, need to know), 8 (identification and authentication), 10 (log and monitor all access to cardholder data: AC-15 and AC-16), 11 (testing). Whether the organisation must be assessed, and at what level, is a compliance decision (OQ-12).
- **threat_notes**: IDOR / broken object-level authorisation (AC-13, AC-14), enumeration of card IDs (EC-9, opaque IDs), data leakage through logs, errors and caches (AC-11, AC-16, AC-19), direct service access bypassing the gateway (AC-18), credential theft or replay (AC-12), excessive data exposure (explicit response DTO, never the entity), injection (parameterised queries only, FP-10).
- **Hard limits that apply**: a security control is never removed or left out "for now". If authentication cannot be delivered with this story, the story cannot ship (AGENTS.md Hard limits).

## 9. Assumptions

| ID | Assumption | If wrong |
|---|---|---|
| A1 | Credit card data will be stored or sourced by the backend; the FE never talks to an external card processor | Integration scope changes (OQ-1) |
| A2 | The customer can be identified from a validated credential issued by an authentication mechanism that will be added (F2) | Story blocked until identity exists |
| A3 | Cards map to a customer by a stable customer ID | Ownership check not possible (F3) |
| A4 | Currency is a single configured currency (assumed INR, matching the Razorpay payment integration) but is returned explicitly as a code | Multi-currency needs design |
| A5 | "Available balance" = credit limit minus outstanding amount, computed in the backend | Another formula (for example including holds) changes AC-4 |
| A6 | One FE-facing consumer (the digital banking FE); no third-party or partner access | A partner API needs scopes and a separate contract |
| A7 | Statuses are ACTIVE, BLOCKED, EXPIRED, INACTIVE (to confirm) | Update AC-5 |
| A8 | Phase 02 design will give a data model, OpenAPI contract and ADRs | n/a |

## 10. Dependencies (names only, no design)

- **Authentication / identity** for the gateway and services: does not exist (F2). Blocking dependency. Introducing a security library or identity provider needs an accepted ADR.
- **Customer identifier** on accounts or a customer entity (F3).
- **Card data source**: new card table in `account_db`, a new `card-service`, or an external card management system (OQ-1, OQ-5).
- **API Gateway**: a new route and per-user rate-limit key resolver (F4, F5).
- **Audit log store**: where audit records go is `pending_design` (OQ-8). Nothing in the repo does audit logging today.
- Any new library (for example a security or token library) requires an accepted ADR before a build-file edit.

## 11. Phase 02 fields

`data_model`: pending_design
`api_contract`: pending_design (provisional intent: a list operation for the caller's cards and a get-by-card-ID operation; paths decided at design; the implementing PR writes them into `docs/api/openapi.yaml`)
`edge_cases` (technical): pending_design (Section 6 is the Phase 01 starting list)
`security` (technical): pending_design (Section 8 is the intent-level posture)
`test_preview`: pending_design
`ux`: n/a — API only; the FE screens are Faye's

## 12. definition_of_done

```
[ ] All ACs (AC-1 to AC-19) have passing automated tests; each AC maps to at least one test
[ ] Each edge case (EC-1 to EC-11) that the design keeps has a negative test
[ ] Authorisation tests prove AC-13 and AC-14 (customer A cannot read customer B's cards)
[ ] A test or scan proves AC-11 and AC-16: no full card number or CVV in responses, logs or errors
[ ] docs/api/openapi.yaml contains the new operations and is Spectral lint-clean (if enabled in agent.md §12.5)
[ ] No new SAST finding of severity Medium or higher, and no secret in the repository
[ ] Coverage on changed lines >= 80% (agent.md §6 default)
[ ] An ADR is accepted for the owning-service decision (OQ-5), the authentication approach (OQ-2) and any new dependency
[ ] Audit records for success, denied and failed calls are visible in the chosen audit store (AC-15)
[ ] Gateway route and per-user rate limit are configured and tested with a 429 case (AC-17)
[ ] docs/integrations.md updated if a new upstream or downstream system is added
[ ] Release note entry drafted
[ ] ADO sync-back performed at each status transition (once ADO is connected)
```

## 13. Open questions for the Tech Lead

| ID | Question | Why it matters | Blocks |
|---|---|---|---|
| OQ-1 | Where does credit card data come from today? There is no card entity in the repo. New table in `account_db`, a new service, or an external card processor? | Decides data model, PCI scope and effort | Phase 02 |
| OQ-2 | The brief assumed existing gateway authentication, but none exists (no Spring Security/JWT in gateway or services). Who delivers authentication (Spring Security + JWT at the gateway, or an identity provider)? Separate work item first? | The ownership and 401 ACs cannot be met without it. Shipping "public for now" is not allowed. | AC-12 to AC-14, coding start |
| OQ-3 | How is a customer identified? `Account` has no customer ID (only name, email, phone). Add a `customerId`, or introduce a Customer entity? | Ownership check needs a join key | AC-13, AC-14 |
| OQ-4 | Path and route: new top-level `/api/v1/cards` route in the gateway, or nested under `/api/v1/accounts/**` (already routed)? | Gateway config and naming | Phase 02 |
| OQ-5 | Owning service: `account-service` (recommended for v1 speed) or a new `card-service` (narrower PCI scope)? | PCI boundary, ADR needed | Phase 02 |
| OQ-6 | Are debit and prepaid cards in scope, or credit cards only? | Field set and statuses | Scope |
| OQ-7 | For another customer's card ID: 404 (hides existence, proposed) or 403? | Consistent with other APIs | AC-14 |
| OQ-8 | Where must the audit log go (a DB table, Kafka topic, or the log stack), and how long is it retained? | PCI Req. 10 retention (12 months, 3 months online) | AC-15 |
| OQ-9 | When a card record has missing fields, fail the whole request or return the card with the field omitted? | Contract behaviour | EC-5 |
| OQ-10 | Should a closed or blocked account still expose its cards? | Business rule | EC-7 |
| OQ-11 | Real latency and availability targets, and the expected peak requests per second? | NFR-1 is an assumption | NFR |
| OQ-12 | Compliance owner: is the system in PCI-DSS scope, and at what level (SAQ type)? Does a compliance review need to sign off? | May require extra controls beyond this list | Release |
| OQ-13 | Rate limit values for the card endpoints (proposal: stricter than accounts' 10 req/s per user)? | AC-17 numbers | Phase 02 |
| OQ-14 | Who is the story's `owner` and `tech_lead`, and which Feature or Epic is the parent (or is it stand-alone)? | Template requires `parent_feature` or TL-approved stand-alone | Approval |

## 14. Gap analysis (flags, not silent fixes)

- Finding F2 (no authentication) conflicts with the brief's "existing gateway auth". It is the largest risk to this story and probably needs its own Feature or Story first.
- The ownership AC cannot be satisfied until the customer ID exists (F3).
- AC-4 depends on an "outstanding amount" value that nothing in the repo provides.
- `docs/integrations.md` is not touched by this draft; a row is added at Phase 02 if a new integration appears.
- The Transaction and Payment services may later need to update card outstanding amounts. That coupling is out of scope here and should be a separate story.

## 15. effort_tracking

```yaml
effort_tracking:
  - phase: requirements
    buddy: Ada
    estimated_hours: 2   # draft plus clarification, based on 19 ACs and 14 open questions; no prior data
    actual_hours:
    started: 2026-12-02
    completed:
```

## Approval record (Phase 01)

- **decision**: `requirements_approved`
- **approver**: Tech Lead (self-identified by the user in the chat)
- **date**: 2026-12-02
- **approval evidence (verbatim)**: the Tech Lead said "approve it"; Lex asked which document; the Tech Lead answered "both". ("approve it" -> "both")
- **recorded by**: Ada, on Lex's request
- **Open questions remain open.** This approval does not resolve OQ-1 to OQ-14. They are inputs to Aldo's Phase 02 design and ADRs.
- **Dependency**: this story depends on `requirement-auth-identity.md`. The card API cannot reach `design_approved` or implementation before the auth story's design is approved (`design_approved`).

## 16. ado_sync_log

```
2026-12-02  No sync. ADO is not connected and no work item exists. Status stays draft.
2026-12-02  Status draft -> requirements_approved. Approval: Tech Lead (self-identified), "approve it" -> "both".
            ADO not used on this project; sync skipped. Decision: user said 'we dont have azure for now so ignore that' (2026-12-02)
```

## 17. Revision History

| Rev | Date | Author | Summary of changes |
|-----|------|--------|--------------------|
| 1.0 | 2026-12-02 | Ada (for Lex) + Ranbir Singh | Initial draft: read-only credit card details API. Scope, 19 GIVEN/WHEN/THEN ACs, 11 edge cases, NFRs, security and PCI-DSS intent, assumptions, 14 open questions. Includes codebase findings F1 to F9 (no card model, no authentication, no customer ID). |
| 1.1 | 2026-12-02 | Ada (for Lex) + Ranbir Singh | Added "Depends on" cross-reference to `requirement-auth-identity.md` (the prerequisite story for OQ-2, OQ-3, AC-12 to AC-14). No other change. |
| 1.2 | 2026-12-02 | Ada (for Lex) + Ranbir Singh | Recorded Tech Lead requirements approval ("approve it" -> "both"): status draft -> requirements_approved, approval record added, ado_sync_log entry (ADO not used, sync skipped). Open questions remain open as inputs to Aldo's design. Design and implementation stay gated on the auth story's design approval. No other content changed. |
| 1.3 | 2026-12-02 | Aldo (for Lex) + Ranbir Singh | Header line 2 corrected: it said "Nothing here is approved", which no longer matched the `requirements_approved` status. No other content changed. |
