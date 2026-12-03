# Security Patterns

> Aligned with the [Microsoft Azure Well-Architected Framework — Security pillar](https://learn.microsoft.com/en-us/azure/well-architected/security/design-patterns)
> and the **OWASP ASVS 5.0** requirement baseline (Level 2 by default — `agent.md §8`).
>
> Reference patterns for Aldo (Architect Buddy) when designing security controls within the
> spec-driven SDLC framework. Use these patterns to ensure authentication, encryption, secrets,
> and audit are addressed systematically during Technical Design Spec completion — not bolted on
> after implementation.

---

## Authentication Placement

### Context & forces

In a microservices architecture, every service could independently validate authentication tokens — but this distributes complexity, increases latency (each service calls the identity provider), and creates inconsistency in enforcement. Alternatively, the API gateway validates once, but backend services then blindly trust headers.

### Decision

Validate authentication at the API gateway (token signature, expiry, audience). Backend services validate authorization (permissions, scopes) using claims extracted from the validated token passed via internal headers.

### Trade-offs

| Pro | Con |
|-----|-----|
| Single token validation point — consistent enforcement | Gateway compromise exposes all services (mitigated by mTLS) |
| Backend services don't need IdP connectivity | Internal headers must be tamper-proof (require mTLS between gateway and services) |
| Reduced latency — no per-service IdP round-trips | Token revocation may not propagate instantly (cached validation) |
| Gateway handles token refresh/exchange complexity | Services cannot differentiate "no auth" from "gateway bypass" without mTLS |
| Clear separation: authn at edge, authz at service | Testing services in isolation requires mocking gateway headers |

### When to use

- Microservices behind an API gateway with unified identity
- When services share the same identity provider (SSO)
- High-throughput services where per-request IdP calls are unacceptable
- Organizations with a platform team owning the gateway

### When NOT to use

- Services exposed directly without a gateway (must validate themselves)
- Zero-trust environments requiring per-service full validation
- When different services use different identity providers
- Public endpoints that don't require authentication

### Worked example

```python
# Gateway validates JWT signature and expiry, forwards claims
# Internal service validates authorization using claims

from fastapi import Depends, HTTPException, Header
from typing import Annotated

class ServiceAuth:
    """Validates claims from gateway-forwarded headers."""
    
    async def require_permission(
        self,
        required_scope: str,
        x_user_id: Annotated[str, Header()],
        x_user_roles: Annotated[str, Header()],      # Comma-separated
        x_token_scopes: Annotated[str, Header()],     # Comma-separated
        x_gateway_verified: Annotated[str, Header()], # "true" if gateway validated
    ):
        if x_gateway_verified != "true":
            raise HTTPException(403, "Request must pass through gateway")
        
        scopes = x_token_scopes.split(",")
        if required_scope not in scopes:
            raise HTTPException(403, f"Missing required scope: {required_scope}")
        
        return AuthContext(user_id=x_user_id, roles=x_user_roles.split(","), scopes=scopes)

# Usage
auth = ServiceAuth()

@app.post("/orders")
async def create_order(
    ctx: AuthContext = Depends(auth.require_permission("orders:write")),
):
    ...
```

### Related ADR template

```markdown
# ADR-XXX: Authentication Placement Strategy

## Status: [Proposed | Accepted]
## Context: [Describe current auth inconsistency or latency from per-service validation]
## Decision: JWT validation at gateway, claims forwarded to services via headers over mTLS
## Consequences:
- Gateway validates: signature, expiry, audience, issuer
- Services validate: scopes, roles, resource-level permissions
- Internal communication secured by mTLS (services reject non-mTLS traffic)
- Token cache TTL at gateway: [X]s
- Revocation propagation SLA: [X]s via [webhook / polling / short-lived tokens]
```

---

## Token Lifecycle Management

### Context & forces

Access tokens must be short-lived to limit exposure from theft, but short lifetimes create friction if users must re-authenticate frequently. Refresh tokens extend sessions but introduce their own attack surface (theft, replay). Token storage location (cookie vs localStorage vs memory) affects XSS and CSRF exposure.

### Decision

Use short-lived access tokens (5-15 min) with rotating refresh tokens. Refresh token rotation detects theft (reuse invalidates the family). Store tokens appropriately per client type — and for browser apps, **keep them out of the browser**: a **backend-for-frontend (BFF)** holds the tokens server-side and gives the browser only an `HttpOnly`, `Secure`, `SameSite` session cookie. This is the architecture RFC 10017 (*OAuth 2.0 for Browser-Based Applications*) describes as the most secure, building on the OAuth 2.0 Security Best Current Practice (RFC 9700: authorization code + PKCE, no implicit flow, sender-constrained or rotating refresh tokens).

### Trade-offs

| Pro | Con |
|-----|-----|
| Short access token limits blast radius of theft | More frequent refresh calls increase IdP load |
| Refresh rotation detects token theft via reuse | Rotation requires stateful tracking of token families |
| HTTP-only secure cookies prevent XSS access | Cookie-based auth requires CSRF protection |
| Memory-only storage (SPA) eliminates persistence attacks | Page reload requires re-authentication or silent refresh |

### When to use

- User-facing web/mobile applications with session management
- OAuth 2.0 / OIDC implementations
- APIs where tokens are bearer credentials
- Multi-device scenarios where sessions must be revocable per-device

### When NOT to use

- Machine-to-machine communication (use client credentials with long-lived tokens)
- Internal service mesh (use mTLS identity instead)
- Systems where the identity provider handles all token lifecycle (fully managed IdP)

### Worked example

```python
# Token configuration
TOKEN_CONFIG = {
    "access_token_ttl": 900,      # 15 minutes
    "refresh_token_ttl": 604800,  # 7 days
    "refresh_rotation": True,
    "refresh_reuse_detection": True,
}

class TokenService:
    async def refresh(self, refresh_token: str) -> TokenPair:
        stored = await self.token_store.get(refresh_token)
        if not stored:
            raise InvalidTokenError("Token not found or expired")
        
        if stored.used:
            # Reuse detected — token family compromised
            await self.token_store.revoke_family(stored.family_id)
            raise TokenReuseDetectedError("Possible token theft — family revoked")
        
        # Mark current refresh token as used
        await self.token_store.mark_used(refresh_token)
        
        # Issue new pair
        new_access = self.create_access_token(stored.user_id, stored.scopes)
        new_refresh = self.create_refresh_token(
            user_id=stored.user_id,
            family_id=stored.family_id,  # Same family for reuse detection
        )
        
        return TokenPair(access_token=new_access, refresh_token=new_refresh)

# Client storage recommendations:
# Web SPA (default): BFF — tokens server-side; browser holds an HttpOnly+Secure+SameSite session
#                    cookie; CSRF protection on (RFC 10017). See guidelines/typescript-frontend.md.
# Web SPA (no BFF possible): access token in memory only, short-lived; refresh through the IdP with
#                    rotation; never localStorage/sessionStorage.
# Mobile:            Both in secure keychain/keystore; authorization code + PKCE (RFC 9700)
# Server-side:       Both in encrypted session store (Redis)
```

### Related ADR template

```markdown
# ADR-XXX: Token Lifecycle Management

## Status: [Proposed | Accepted]
## Context: [Describe session length requirements and threat model]
## Decision: Short-lived access tokens + rotating refresh tokens with reuse detection
## Consequences:
- Access token TTL: [X] minutes
- Refresh token TTL: [X] days
- Refresh rotation: enabled — reuse revokes entire family
- Storage: [BFF + HTTP-only session cookie (browser default) / secure keychain / memory-only fallback]
- Flow: authorization code + PKCE; no implicit or password grant (RFC 9700)
- Token revocation propagation: [X]s via [short TTL / blocklist]
- Monitoring: alert on token reuse detection events
```

---

## Zero-Trust Service Communication

### Context & forces

Traditional perimeter security assumes internal network traffic is trusted. In cloud-native environments with dynamic IPs, shared networks, and lateral movement risk, network location alone cannot establish trust. Every service-to-service call must be authenticated and encrypted.

### Decision

Enforce mutual TLS (mTLS) for all service-to-service communication. Use workload identities (SPIFFE/SPIRE or cloud-native identity) instead of shared secrets. A service mesh handles certificate lifecycle transparently.

### Trade-offs

| Pro | Con |
|-----|-----|
| Every call is authenticated and encrypted end-to-end | Certificate lifecycle management complexity |
| No shared secrets to rotate across services | mTLS handshake adds latency (~1-2ms per new connection) |
| Workload identity tied to deployment — not ambient network | Service mesh sidecar adds resource overhead (CPU/memory) |
| Eliminates lateral movement even within the network | Debugging encrypted traffic requires mesh-aware tooling |
| Policy enforcement at transport layer | Initial setup complexity is significant |

### When to use

- Production microservice environments (Kubernetes, cloud VMs)
- Environments processing sensitive data (PII, financial, healthcare)
- Multi-tenant platforms where isolation is critical
- Compliance requirements mandating encryption in transit

### When NOT to use

- Single-service monoliths (no service-to-service traffic)
- Development environments where debugging simplicity is paramount
- Extremely high-throughput, low-latency internal paths where mesh overhead matters
- Legacy systems that cannot participate in mTLS (use gateway termination instead)

### Worked example

```yaml
# Istio service mesh — mTLS policy (strict mode)
apiVersion: security.istio.io/v1beta1
kind: PeerAuthentication
metadata:
  name: default
  namespace: production
spec:
  mtls:
    mode: STRICT  # All traffic must be mTLS — plaintext rejected

---
# Authorization policy — service-level access control
apiVersion: security.istio.io/v1beta1
kind: AuthorizationPolicy
metadata:
  name: order-service-policy
  namespace: production
spec:
  selector:
    matchLabels:
      app: order-service
  rules:
    - from:
        - source:
            principals:
              - "cluster.local/ns/production/sa/api-gateway"
              - "cluster.local/ns/production/sa/payment-service"
      to:
        - operation:
            methods: ["GET", "POST"]
            paths: ["/v1/orders*"]
    # All other sources denied by default (deny-by-default)

---
# SPIFFE identity (assigned automatically by mesh)
# spiffe://cluster.local/ns/production/sa/order-service
```

### Related ADR template

```markdown
# ADR-XXX: Zero-Trust Service Communication

## Status: [Proposed | Accepted]
## Context: [Describe lateral movement risk or compliance requirement]
## Decision: mTLS via [Istio / Linkerd / Consul Connect] with workload identity
## Consequences:
- All inter-service traffic encrypted and authenticated
- Identity: SPIFFE IDs derived from Kubernetes service accounts
- Certificate rotation: automatic, [X]-hour TTL
- Authorization policies per-service (deny-by-default)
- Exception process for services that cannot participate: [PROCESS]
- Performance impact: ~[X]ms per new connection (pooled connections amortize)
```

---

## Data Classification & Encryption

### Context & forces

Not all data requires the same protection level. Encrypting everything with the same key and algorithm wastes resources and creates a single point of compromise. Regulatory requirements (GDPR, HIPAA, PCI-DSS) mandate specific handling for different data categories. Without classification, teams either over-protect (expensive) or under-protect (risky).

### Decision

Classify data into tiers (Public, Internal, Confidential, Restricted). Apply encryption controls proportional to classification: at-rest encryption for all tiers, field-level encryption for Restricted, and key rotation schedules by sensitivity.

### Trade-offs

| Pro | Con |
|-----|-----|
| Proportional controls — not over-engineering low-risk data | Classification requires initial data audit effort |
| Clear encryption requirements per tier for developers | Field-level encryption complicates queries (can't search encrypted fields) |
| Key rotation limited to appropriate scope | Multiple keys and rotation schedules to manage |
| Compliance evidence via classification metadata | Classification drift as data usage evolves |
| Breach impact scoped by what tier was exposed | Developer friction for Restricted-tier data access |

### When to use

- Systems handling PII, payment data, or health records
- Multi-regulatory-environment platforms (GDPR + HIPAA + PCI)
- When a data breach response plan must scope impact by data type
- Large organizations where different teams handle different data tiers

### When NOT to use

- Systems with only public/non-sensitive data
- Prototypes where data is synthetic/test only
- When a managed service handles all encryption transparently (e.g., managed DB with TDE)

### Worked example

```python
# Data classification tiers and encryption controls
from enum import Enum
from cryptography.fernet import Fernet

class DataTier(Enum):
    PUBLIC = "public"           # No encryption required
    INTERNAL = "internal"       # At-rest encryption (disk/DB TDE)
    CONFIDENTIAL = "confidential"  # At-rest + column-level encryption
    RESTRICTED = "restricted"   # At-rest + field-level + envelope encryption

# Field-level encryption for Restricted data
class FieldEncryptor:
    def __init__(self, key_provider):
        self._key_provider = key_provider

    async def encrypt_field(self, plaintext: str, data_tier: DataTier) -> str:
        if data_tier.value in ("public", "internal"):
            return plaintext  # Rely on infrastructure-level encryption
        
        dek = await self._key_provider.get_data_encryption_key(data_tier)
        fernet = Fernet(dek)
        return fernet.encrypt(plaintext.encode()).decode()

    async def decrypt_field(self, ciphertext: str, data_tier: DataTier) -> str:
        dek = await self._key_provider.get_data_encryption_key(data_tier)
        fernet = Fernet(dek)
        return fernet.decrypt(ciphertext.encode()).decode()

# Model with classification metadata
class UserProfile(BaseModel):
    user_id: str                                          # Internal
    email: str                                            # Confidential
    display_name: str                                     # Internal
    ssn_encrypted: str                                    # Restricted (field-encrypted)
    payment_token: str                                    # Restricted (field-encrypted)

    class DataClassification:
        user_id = DataTier.INTERNAL
        email = DataTier.CONFIDENTIAL
        display_name = DataTier.INTERNAL
        ssn_encrypted = DataTier.RESTRICTED
        payment_token = DataTier.RESTRICTED
```

### Related ADR template

```markdown
# ADR-XXX: Data Classification & Encryption Strategy

## Status: [Proposed | Accepted]
## Context: [Describe data types handled and regulatory requirements]
## Decision: 4-tier classification with proportional encryption controls
## Consequences:
- PUBLIC: no application-level encryption (infrastructure TLS suffices)
- INTERNAL: database TDE enabled, backups encrypted
- CONFIDENTIAL: column-level encryption, key rotation every [X] days
- RESTRICTED: field-level envelope encryption, key rotation every [X] days
- Key management: [Azure Key Vault / AWS KMS / HashiCorp Vault]
- Data audit: quarterly review of classification accuracy
- Searchability: encrypted fields require blind index or tokenization for queries
```

---

## Secrets Management

### Context & forces

Hard-coded secrets (API keys, database passwords, certificates) in code, config files, or environment variables are vulnerable to exposure via version control, logs, and process inspection. Manual rotation is error-prone and creates downtime risk. Different environments need different secrets without code changes.

### Decision

Store all secrets in a centralized vault. Applications retrieve secrets at startup or runtime via vault API. Secrets are rotated automatically on schedule. No secrets in code, config files, or CI/CD pipeline definitions.

### Trade-offs

| Pro | Con |
|-----|-----|
| Single source of truth — auditable access to all secrets | Vault availability becomes a critical dependency |
| Automatic rotation eliminates stale credentials | Initial integration complexity per application |
| Access policies enforce least-privilege per service | Cold-start latency for secret retrieval at boot |
| No secrets in code — eliminates accidental commits | Secret caching requires TTL management |
| Audit log of who/when accessed what secret | Emergency access procedures needed for vault outage |

### When to use

- Any production system with credentials, API keys, or certificates
- Regulated environments requiring secret access audit trails
- Multi-environment deployments (dev/staging/prod) needing isolation
- Teams larger than one person (prevents secret sharing via Slack/email)

### When NOT to use

- Local development with non-sensitive test credentials
- Ephemeral environments destroyed after each test run (use in-memory config)
- When the platform provides integrated secret injection (e.g., managed identity removes the secret entirely)

### Worked example

```python
# Secret injection patterns

# Pattern 1: Init-container / sidecar injection (Kubernetes)
# vault-agent-injector adds secrets as files in /vault/secrets/
import json
from pathlib import Path

def load_secret_from_file(secret_name: str) -> str:
    secret_path = Path(f"/vault/secrets/{secret_name}")
    return secret_path.read_text().strip()

# Pattern 2: SDK-based retrieval at startup
from azure.identity import DefaultAzureCredential
from azure.keyvault.secrets import SecretClient

class VaultSecretProvider:
    def __init__(self, vault_url: str):
        credential = DefaultAzureCredential()  # Managed identity — no secret needed
        self._client = SecretClient(vault_url=vault_url, credential=credential)
        self._cache: dict[str, tuple[str, float]] = {}

    async def get_secret(self, name: str, max_age: int = 300) -> str:
        cached = self._cache.get(name)
        if cached and (time.time() - cached[1]) < max_age:
            return cached[0]
        
        secret = self._client.get_secret(name)
        self._cache[name] = (secret.value, time.time())
        return secret.value

# Pattern 3: Environment variable injection via operator (12-factor compatible)
# ExternalSecret CRD syncs vault → Kubernetes Secret → env vars
```

```yaml
# Kubernetes ExternalSecret (syncs vault to k8s secret)
apiVersion: external-secrets.io/v1beta1
kind: ExternalSecret
metadata:
  name: order-service-secrets
spec:
  refreshInterval: 1h
  secretStoreRef:
    name: azure-keyvault
    kind: ClusterSecretStore
  target:
    name: order-service-secrets
  data:
    - secretKey: DB_PASSWORD
      remoteRef:
        key: order-service-db-password
    - secretKey: API_KEY
      remoteRef:
        key: order-service-api-key
```

### Related ADR template

```markdown
# ADR-XXX: Secrets Management Strategy

## Status: [Proposed | Accepted]
## Context: [Describe current secret sprawl — env vars, config files, shared credentials]
## Decision: Centralized vault ([Azure Key Vault / HashiCorp Vault]) with automatic rotation
## Consequences:
- All secrets stored in [VAULT] — none in code or config files
- Access: managed identity (no bootstrap secret needed)
- Rotation schedule: DB passwords every [X] days, API keys every [Y] days
- Injection method: [ExternalSecret CRD / init-container / SDK retrieval]
- Emergency access: break-glass procedure documented in [RUNBOOK]
- Monitoring: alert on secret access failures and rotation failures
```

---

## Audit Trail

### Context & forces

Regulatory compliance, security investigations, and debugging all require knowing WHO did WHAT, WHEN, and to WHICH resource. Standard application logs are mutable, unstructured, and deletable. An audit trail must be immutable, tamper-evident, and queryable over long time horizons.

### Decision

Implement an append-only audit log with correlation IDs linking related actions. Audit events are written to a tamper-evident store separate from application databases. Structured events enable automated anomaly detection.

### Trade-offs

| Pro | Con |
|-----|-----|
| Immutable record satisfies regulatory requirements | Storage costs grow continuously (append-only) |
| Correlation IDs enable request-spanning forensics | Write overhead on every auditable action |
| Tamper-evident log detects unauthorized modifications | Retention policies must balance compliance vs cost |
| Structured events enable automated anomaly detection | Sensitive data in audit logs requires its own classification |
| Decoupled store survives application compromise | Separate infrastructure to maintain and secure |

### When to use

- Systems with regulatory compliance requirements (SOX, HIPAA, GDPR, PCI)
- Admin actions that modify user data or system configuration
- Financial transactions or any irreversible state changes
- Multi-tenant platforms where tenants need activity reports

### When NOT to use

- Read-only operations with no security relevance
- High-frequency telemetry (use metrics/traces instead)
- Development environments with synthetic data
- When standard application logging meets all regulatory requirements

### Worked example

```python
from datetime import datetime
from pydantic import BaseModel
from enum import Enum
import hashlib

class AuditAction(str, Enum):
    CREATE = "create"
    UPDATE = "update"
    DELETE = "delete"
    ACCESS = "access"
    LOGIN = "login"
    PERMISSION_CHANGE = "permission_change"
    EXPORT = "data_export"

class AuditEvent(BaseModel):
    event_id: str
    timestamp: datetime
    correlation_id: str       # Links to request trace
    actor_id: str             # WHO
    actor_type: str           # "user" | "service" | "system"
    action: AuditAction       # WHAT
    resource_type: str        # "order" | "user" | "config"
    resource_id: str          # WHICH
    changes: dict | None      # Before/after for updates
    ip_address: str | None
    user_agent: str | None
    outcome: str              # "success" | "failure" | "denied"
    metadata: dict = {}

class AuditLogger:
    def __init__(self, audit_store, hash_chain):
        self._store = audit_store
        self._hash_chain = hash_chain

    async def log(self, event: AuditEvent):
        # Chain hash for tamper detection
        previous_hash = await self._hash_chain.get_latest()
        event_bytes = event.model_dump_json().encode()
        chain_hash = hashlib.sha256(previous_hash.encode() + event_bytes).hexdigest()
        
        await self._store.append(event, chain_hash=chain_hash)
        await self._hash_chain.set_latest(chain_hash)

    async def verify_integrity(self, start_seq: int, end_seq: int) -> bool:
        """Verify hash chain integrity for tamper detection."""
        events = await self._store.get_range(start_seq, end_seq)
        prev_hash = events[0].chain_hash_input
        for event in events:
            expected = hashlib.sha256(
                prev_hash.encode() + event.payload.encode()
            ).hexdigest()
            if expected != event.chain_hash:
                return False
            prev_hash = event.chain_hash
        return True

# Middleware captures audit context automatically
async def audit_middleware(request: Request, call_next):
    response = await call_next(request)
    if request.method in ("POST", "PUT", "PATCH", "DELETE"):
        await audit_logger.log(AuditEvent(
            event_id=str(uuid4()),
            timestamp=datetime.utcnow(),
            correlation_id=request.state.correlation_id,
            actor_id=request.state.user_id,
            actor_type="user",
            action=method_to_action(request.method),
            resource_type=extract_resource_type(request.url.path),
            resource_id=extract_resource_id(request.url.path),
            outcome="success" if response.status_code < 400 else "failure",
            ip_address=request.client.host,
        ))
    return response
```

### Related ADR template

```markdown
# ADR-XXX: Audit Trail Implementation

## Status: [Proposed | Accepted]
## Context: [Describe compliance requirement or incident investigation need]
## Decision: Append-only audit log with hash-chain tamper detection
## Consequences:
- Audit store: [Azure immutable Blob storage / Amazon S3 Object Lock / dedicated append-only DB]
  (not Amazon QLDB — AWS ended support for it on 2025-07-31)
- Retention: [X] years per [REGULATION]
- Audited actions: [CREATE, UPDATE, DELETE, ACCESS, LOGIN, PERMISSION_CHANGE]
- Correlation: traces linked via correlation_id header
- PII in audit logs: [masked / encrypted / referenced by ID only]
- Integrity verification: automated daily hash-chain validation
- Access to audit logs: restricted to [security team / compliance role]
```


---

## Credential & Password Storage

### Context & forces

Every stored password is a liability: a database leak turns weak hashes into reusable credentials
for other systems. Fast hashes (MD5, SHA-1, SHA-256) are built to be fast, so they are cracked at
billions of guesses per second. Password rules that force complexity and periodic changes push users
to predictable patterns. The strongest option is often not to hold passwords at all.

### Decision

1. **Don't store passwords** when an identity provider can authenticate the user (Entra ID, Cognito,
   Keycloak, an enterprise IdP) — the application receives tokens, not credentials.
2. When the application must verify passwords itself, hash them with a **memory-hard, salted,
   deliberately slow** algorithm at the current OWASP minimums, via the platform's vetted library —
   never a hand-built scheme.
3. Apply **NIST SP 800-63B-4** password rules, and rehash on login when the parameters are raised.

| Algorithm | OWASP minimum parameters | Use when |
|---|---|---|
| **Argon2id** | m = 19 MiB, t = 2, p = 1 | Default |
| **scrypt** | N = 2^17, r = 8, p = 1 | Argon2id unavailable |
| **bcrypt** | cost ≥ 10; input limited to 72 bytes | Legacy systems only |
| **PBKDF2-HMAC-SHA256** | ≥ 600,000 iterations (HMAC-SHA512: ≥ 220,000) | FIPS-140 validated crypto required |

NIST SP 800-63B-4 (2025): minimum **15 characters** when the password is the only factor (8 when it
is one factor of MFA); accept at least 64 characters and all printable characters including spaces;
**no composition rules**; **no forced periodic rotation** (change on evidence of compromise); screen
every new password against a blocklist of breached and common passwords; rate-limit attempts.

### Trade-offs

| Pro | Con |
|-----|-----|
| A leaked hash database resists offline cracking | Memory-hard hashing costs CPU/RAM per login — size the login service for it |
| Rehash-on-login upgrades parameters without a reset | Old hashes stay weak until each user next logs in |
| Delegating to the IdP removes the liability entirely | Dependency on the IdP's availability and features |
| NIST length-over-complexity rules are easier for users | Requires a breached-password list and its upkeep |

### When to use

- Any system that verifies a user's password, PIN or passphrase itself
- Service accounts or API keys the application issues and must verify (hash them the same way, or
  store only a keyed hash)

### When NOT to use

- Users authenticate at an external IdP — store no password hash at all
- Secrets the application must *read back* (API keys to call others) — those are secrets, not
  credentials: use the Secrets Management pattern

### Worked example

```python
# Library choice per stack (each language guideline shows the code):
#   Python  argon2-cffi PasswordHasher          → guidelines/python.md "Password storage"
#   Java    Spring Security PasswordEncoder     → guidelines/java.md
#   .NET    ASP.NET Core Identity PasswordHasher → guidelines/dotnet.md
#   Node    argon2 package / crypto.scrypt       → guidelines/typescript-backend.md

from argon2 import PasswordHasher
from argon2.exceptions import VerifyMismatchError

hasher = PasswordHasher(time_cost=2, memory_cost=19 * 1024, parallelism=1)   # OWASP minimums

def verify_and_upgrade(user, password: str) -> bool:
    try:
        hasher.verify(user.password_hash, password)
    except VerifyMismatchError:
        return False
    if hasher.check_needs_rehash(user.password_hash):     # parameters raised since it was stored
        user.password_hash = hasher.hash(password)
    return True
```

### Related ADR template

```markdown
# ADR-XXX: Credential Storage

## Status: [Proposed | Accepted]
## Context: [Who authenticates users today; regulatory requirements; FIPS needed?]
## Decision: [Delegate to IdP <name> | Argon2id at OWASP minimums via <library>]
## Consequences:
- Algorithm + parameters: [Argon2id m=19MiB t=2 p=1 / ...], reviewed [yearly]
- Rehash on login: [enabled]
- Password rules: NIST SP 800-63B-4 (min [15] chars single-factor, blocklist [source], no rotation)
- Attempt limiting: [per account + per IP, lockout/backoff policy]
- Migration of legacy hashes: [wrap-and-rehash / reset on next login]
```

---

## Cryptography & Key Management

### Context & forces

Most cryptographic failures are not broken algorithms but misuse: ECB mode, a reused nonce, a key in
source control, `Math.random()` for a token, a disabled TLS check "for testing" that shipped. Keys
that live next to the data they protect protect nothing. OWASP Top 10 2025 lists these as A04
Cryptographic Failures.

### Decision

- **Don't design crypto.** Use the platform's high-level, vetted primitives with safe defaults.
- **Authenticated encryption only**: AES-256-GCM (random 96-bit nonce, never reused with the same
  key) or ChaCha20-Poly1305. No ECB, no unauthenticated CBC.
- **Envelope encryption**: data keys encrypt data; a **KMS / HSM key** (Azure Key Vault, AWS KMS,
  Cloud KMS) encrypts the data keys. Application code never sees the key-encryption key.
- **Hashing** for integrity or ids: SHA-256 or stronger; HMAC-SHA-256 when it must resist forgery.
  Never MD5 or SHA-1 for anything security-relevant. Passwords: see Credential & Password Storage.
- **Randomness**: a cryptographically secure generator for every token, id, nonce or salt.
- **Comparisons** of secrets/MACs in constant time.
- **TLS 1.2+** everywhere (prefer 1.3); certificate validation is never disabled, in any environment.
- **Key rotation** on a schedule and on suspected exposure; record key ids with ciphertext so old
  data stays decryptable.

| Need | Python | Java | .NET | Node.js |
|---|---|---|---|---|
| Authenticated encryption | `cryptography` `AESGCM` | `Cipher` `AES/GCM/NoPadding` (or Tink) | `AesGcm` | `crypto` `aes-256-gcm` |
| Secure random | `secrets` | `SecureRandom` | `RandomNumberGenerator` | `crypto.randomBytes` / `randomUUID` |
| Constant-time compare | `hmac.compare_digest` | `MessageDigest.isEqual` | `CryptographicOperations.FixedTimeEquals` | `crypto.timingSafeEqual` |

### Trade-offs

| Pro | Con |
|-----|-----|
| Vetted primitives remove whole classes of misuse | Less flexibility — some legacy formats need a migration |
| Envelope encryption keeps master keys in the KMS | KMS calls add latency and cost (cache data keys briefly) |
| Key ids with ciphertext make rotation routine | Ciphertext format must carry metadata |

### When to use

- Field-level encryption of Confidential/Restricted data (Data Classification pattern)
- Signing or MAC-ing tokens, webhooks, links the application issues
- Any generation of tokens, ids or secrets

### When NOT to use

- Storage/disk/database encryption the platform already provides — enable it, don't reimplement it
- Passwords — use the Credential & Password Storage pattern, not encryption

### Worked example

```python
import os
from cryptography.hazmat.primitives.ciphers.aead import AESGCM

def encrypt_field(plaintext: bytes, data_key: bytes, key_id: str) -> dict:
    nonce = os.urandom(12)                                  # 96-bit, new for every encryption
    ciphertext = AESGCM(data_key).encrypt(nonce, plaintext, key_id.encode())   # key id as AAD
    return {"kid": key_id, "nonce": nonce.hex(), "ct": ciphertext.hex()}
# data_key comes from the KMS (generate-data-key / unwrap), is cached briefly, never persisted in clear.
```

### Related ADR template

```markdown
# ADR-XXX: Cryptography & Key Management

## Status: [Proposed | Accepted]
## Context: [Data classes needing field-level protection; compliance (FIPS, PCI, ...)]
## Decision: AES-256-GCM via [library]; envelope encryption with [Key Vault / KMS] key [name]
## Consequences:
- Key-encryption key: [KMS key id], access limited to [workload identity]
- Data-key caching: [TTL]
- Rotation: [interval], on suspected exposure immediately; key id stored with ciphertext
- TLS: 1.2 minimum, 1.3 preferred; certificate validation never disabled
- Approved primitives: [list]; anything else needs an ADR
```
