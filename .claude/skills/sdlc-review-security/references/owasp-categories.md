# sdlc-review-security — reference: OWASP category catalogue (A–D)

> Part of the `sdlc-review-security` skill. The four category lists walked in Step 2, each with
> what to look for, generic per-stack find cues and CWE tags. Walk every list that applies to the change.

## A · OWASP Top 10 (2025)

| # | Category | What to look for | Generic per-stack find cues | CWE |
|---|---|---|---|---|
| **A01** | Broken Access Control (incl. SSRF) | Missing object-level & function-level authz; IDOR; path traversal; force-browsing privileged routes; CORS too open; server-side request forgery (SSRF — its own category until 2021) | Endpoints taking a resource id with no owner check; admin routes sharing the user guard; `../` in file paths; `@PreAuthorize`/decorator/middleware absent on a mutating route; `requests.get`/`fetch`/`HttpClient` on an input-derived URL with no allowlist, `169.254.169.254` reachable | CWE-284, CWE-639, CWE-862, CWE-22, CWE-918 |
| **A02** | Security Misconfiguration | Debug on in prod; default creds; verbose errors; missing security headers; permissive CORS | `DEBUG=true`, stack traces to client; `Access-Control-Allow-Origin: *` with credentials; missing CSP/HSTS/X-Content-Type-Options; open cloud storage ACLs | CWE-16, CWE-756, CWE-1032 |
| **A03** | Software Supply Chain Failures | Vulnerable, unmaintained or unpinned dependencies; build inputs that can change under you; no SCA | New/changed dependency not checked by the OSS scanner (G3-Static osv-scanner); a version with known CVEs; CI pulling unpinned actions, images or tools; lockfile missing or not committed | CWE-1395, CWE-1104, CWE-829 |
| **A04** | Cryptographic Failures | Secrets/PII sent or stored in the clear; weak or home-rolled crypto; hard-coded keys; disabled TLS verify | `MD5`/`SHA1`/`DES`/`ECB`; `verify=False`, `rejectUnauthorized:false`, `ServerCertificateValidationCallback`; keys/passwords as literals; PII columns with no encryption/classification | CWE-327, CWE-329, CWE-798, CWE-311 |
| **A05** | Injection | SQL/NoSQL/OS/LDAP injection; XSS; template injection | String-built SQL vs parameterized/ORM; `os.system`/`exec`/`child_process` with interpolation; `innerHTML`/`dangerouslySetInnerHTML`/`v-html`/`[innerHTML]`; `eval`; server-side template concat | CWE-89, CWE-78, CWE-79, CWE-943, CWE-1336 |
| **A06** | Insecure Design | Missing rate limits on sensitive flows; no abuse/threat modelling; trust boundaries not defined | High-stakes flow (payment, password reset, account delete) with no throttle/idempotency; spec `threat_notes` empty for a risky change | CWE-1173, CWE-602, CWE-799 |
| **A07** | Authentication Failures | Weak session/token handling; missing MFA on sensitive ops; credential stuffing exposure; predictable tokens | Long-lived/never-rotated tokens; JWT `alg:none` / unverified signature; session id in URL; no lockout/backoff on login | CWE-287, CWE-384, CWE-613, CWE-307 |
| **A08** | Software or Data Integrity Failures | Insecure deserialization; unsigned updates/CI artifacts; untrusted plugin/gadget loading | `pickle`/`yaml.load`(unsafe)/`ObjectInputStream`/`BinaryFormatter`/`unserialize`; deserializing request bodies into typed objects without allowlists; CI pulling unpinned actions/images | CWE-502, CWE-345, CWE-494 |
| **A09** | Security Logging & Alerting Failures | Security events not logged; PII/secrets **in** logs; no audit trail on authz decisions; nothing alerts on them | Auth failures/authz denials not logged; tokens/passwords/PII written to logs; no correlation id on security-relevant paths | CWE-778, CWE-532 |
| **A10** | Mishandling of Exceptional Conditions | Failing open; errors swallowed or leaking internals; unchecked error/return paths | An authz/validation check whose `except`/`catch` path allows the request; empty `catch` / `except: pass` (FP-01); stack traces or SQL errors returned to the client; an error path that leaves a transaction, lock or file open | CWE-636, CWE-703, CWE-755, CWE-209 |

## B · OWASP API Security Top 10 (when the change touches an API surface)

Reuse and generalize the `CODE-CHECK.md` "OWASP API Security (Top 10)" checklist (API01–API10). It is
the same spine as the OpenAPI lint but applied to **implementation**, not just the contract. Map each to
CWE for the summary:

| # | Category | CWE |
|---|---|---|
| API01 Broken Object Level Authorization (BOLA/IDOR) | CWE-639 |
| API02 Broken Authentication | CWE-287 |
| API03 Broken Object Property Level Authorization (excess data / mass assignment) | CWE-213, CWE-915 |
| API04 Unrestricted Resource Consumption (no pagination/rate limit) | CWE-770 |
| API05 Broken Function Level Authorization | CWE-862 |
| API06 Unrestricted Access to Sensitive Business Flows | CWE-799 |
| API07 SSRF | CWE-918 |
| API08 Security Misconfiguration | CWE-16 |
| API09 Improper Inventory Management (undocumented/deprecated endpoints) | CWE-1059 |
| API10 Unsafe Consumption of Upstream APIs | CWE-1104 |

## C · OWASP Top 10 for LLM Applications 2025 (when the change touches an LLM, RAG, or model-serving path)

Closes the gap the scanners can't see. Cross-linked from the `sdlc-stack-agentic-ai` skill (MCP security /
RAI attribute), which is the *design-time* counterpart to this *review-time* check. IDs are the
official ones (`LLM01`…`LLM10`, 2025 edition).

| # | Category | What to look for | Find cues | CWE |
|---|---|---|---|---|
| **LLM01** | Prompt Injection (direct & indirect) | Untrusted content reaching the model as instructions; retrieved-document or web instructions obeyed | User/RAG/web/tool-result text concatenated into the system prompt with no delimiting or provenance; tool calls executed straight from model output | CWE-1427, CWE-77 |
| **LLM02** | Sensitive Information Disclosure | Secrets/PII in prompts, traces or answers; cross-tenant leakage | Keys/PII placed in the prompt or in LangFuse traces; retrieval not filtered by the caller's tenant/ACL | CWE-200, CWE-532 |
| **LLM03** | Supply Chain | Unvetted models, adapters, datasets, plugins | Model pulled by mutable tag/URL with no hash or provenance; `trust_remote_code=True`; pickle-format weights from an untrusted hub | CWE-1357, CWE-494, CWE-502 |
| **LLM04** | Data and Model Poisoning | Training/fine-tune/RAG data an attacker can write | Ingestion pipeline accepting user uploads into the index or fine-tune set with no review or source tagging | CWE-20, CWE-345 |
| **LLM05** | Improper Output Handling | Model output used in `eval`, SQL, shell, HTML, or a downstream API without validation | LLM text into `innerHTML`/query/`exec`/HTTP call; no schema validation of structured output | CWE-79, CWE-78, CWE-89, CWE-502 |
| **LLM06** | Excessive Agency | More tools, permissions or autonomy than the task needs; no human gate on irreversible actions | Write/delete/payment tools on a read task; tool credentials broader than the user's; no confirmation step | CWE-250, CWE-269, CWE-862 |
| **LLM07** | System Prompt Leakage | Secrets, rules or authorization logic placed in the system prompt | Credentials, internal URLs or "only admins may…" rules in prompt text — the prompt is not a security boundary | CWE-200, CWE-522 |
| **LLM08** | Vector and Embedding Weaknesses | RAG store without access control; embedding inversion; cross-tenant retrieval | One shared index for all tenants; no ACL metadata filter at query time; raw sensitive text embedded without classification | CWE-284, CWE-200 |
| **LLM09** | Misinformation | Answers presented as authoritative without grounding or review | Generated advice/decisions shown with no citation, confidence or human check on a high-stakes flow | CWE-1039 |
| **LLM10** | Unbounded Consumption | No limits on tokens, requests, recursion or cost | No per-user rate/token budget; unbounded agent loops; prompt size from user input not capped | CWE-770, CWE-400 |

## D · OWASP Top 10 for Agentic Applications (when the change touches an agent, tool-calling, MCP, or multi-agent path)

The agent-specific risks the LLM list does not cover — the agent *acts*. Applies to the patterns in
the `sdlc-stack-agentic-ai` skill (LangGraph orchestration, MCP servers, inter-agent calls). IDs `ASI01`…`ASI10`
(OWASP GenAI Security Project, December 2025 edition).

| # | Category | What to look for | Find cues | CWE |
|---|---|---|---|---|
| **ASI01** | Agent Goal Hijack | Injected content redirects the agent's objective or plan | Plan/goal rebuilt from tool results or retrieved text; no check that the plan still matches the user's request | CWE-1427 |
| **ASI02** | Tool Misuse & Exploitation | A legitimate tool used for an unintended effect | Tools accepting free-form arguments (raw SQL, shell, URLs) with no schema/allowlist; no per-tool rate limit | CWE-20, CWE-918 |
| **ASI03** | Identity & Privilege Abuse | Agent acting with a shared/over-privileged identity instead of the user's delegated rights | One service credential for every user; tokens passed through to tools without audience restriction; no on-behalf-of flow | CWE-269, CWE-250 |
| **ASI04** | Agentic Supply Chain Vulnerabilities | Untrusted MCP servers, tools, prompts or agent packages | MCP server added by URL with no pinning/review; tool descriptions fetched at runtime and trusted | CWE-1357, CWE-829 |
| **ASI05** | Unexpected Code Execution | Agent-generated code or commands executed without sandboxing | `exec`/`subprocess`/code-interpreter on model output outside a sandbox with no network/file limits | CWE-94, CWE-78 |
| **ASI06** | Memory & Context Poisoning | Persistent memory or shared context written from untrusted input | Long-term memory updated from user/tool text with no provenance; memory shared across users | CWE-345, CWE-20 |
| **ASI07** | Insecure Inter-Agent Communication | Agents trusting each other's messages without authentication or validation | Agent-to-agent calls with no identity, signing or schema; a sub-agent's output treated as instructions | CWE-306, CWE-345 |
| **ASI08** | Cascading Failures | One faulty step propagating across agents/tools | No circuit breaker, step limit or validation between stages; retries amplifying a bad action | CWE-703, CWE-400 |
| **ASI09** | Human-Agent Trust Exploitation | Users led to approve actions they do not understand | Confirmation prompts that hide the real effect; agent output styled as verified fact | CWE-451 |
| **ASI10** | Rogue Agents | Agents acting outside their mandate, undetected | No per-agent audit trail, kill switch or behaviour monitoring; agents able to spawn agents/tools freely | CWE-284, CWE-778 |
