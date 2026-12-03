<!-- Asset of the sdlc-draw-architecture-diagrams skill — template 7, Architecture Document. Copy everything below this line to docs/architecture/architecture-document.md and fill it per the skill's generation rules. -->

# Architecture Document — {project_name}

> **Status:** Draft | Review | Approved
> **Owner:** {architect_name}
> **Last updated:** {YYYY-MM-DD}
> **Source specs:** {list of spec IDs that informed this document}

---

## 1. Executive Summary

Brief (3–5 paragraphs) overview of the system's purpose, the main architectural
style chosen (monolith, microservices, serverless, hybrid), and the key quality
attributes the architecture optimises for (scalability, security, latency, cost).

State the intended audience: engineering team, stakeholders, compliance reviewers.

---

## 2. Reference Architecture

High-level view of the system's components, tiers, and communication patterns.

<!-- Embed or reference the Reference Architecture diagram (item 4) -->

```mermaid
%% Reference Architecture diagram — generated from item 4
%% Replace this placeholder with the actual diagram
flowchart TB
    subgraph clients ["Clients"]
        Web["Web App"]
    end
    subgraph services ["Services"]
        API["API Layer"]
        Core["Core Services"]
    end
    subgraph data ["Data"]
        DB[("Database")]
    end
    clients --> API --> Core --> DB
```

### Component Descriptions

For each major component, document:

| Component | Responsibility | Technology | Owner |
|---|---|---|---|
| {component_name} | {what it does} | {tech choice} | {team/person} |

### Key Design Decisions

Reference ADRs that shaped this architecture:

- **ADR-NNNN:** {title} — {one-line impact summary}
- **ADR-NNNN:** {title} — {one-line impact summary}

---

## 3. Deployment & Network Architecture

Physical/cloud deployment topology, network boundaries, and environment strategy.

<!-- Embed or reference the Deployment Topology diagram (item 5) -->

```mermaid
%% Deployment Topology diagram — generated from item 5
%% Replace this placeholder with the actual diagram
flowchart TB
    subgraph cloud ["Cloud Environment"]
        LB["Load Balancer"]
        App["App Service"]
        DB[("Database")]
    end
    LB --> App --> DB
```

### Environments

| Environment | Purpose | URL / Endpoint | Notes |
|---|---|---|---|
| Development | Feature development | {url} | Auto-deploy from feature branches |
| Staging | Pre-production validation | {url} | Mirrors production config |
| Production | Live system | {url} | Blue-green deployment |

### Network & Security Boundaries

- **VNet/VPC layout:** {describe network segmentation}
- **Ingress:** {load balancer, WAF, CDN}
- **Egress:** {outbound rules, NAT gateway}
- **DNS:** {domain strategy}

---

## 4. Security Posture

### Authentication & Authorisation

| Aspect | Approach | Technology |
|---|---|---|
| User authentication | {OIDC / SAML / custom} | {Entra ID / Auth0 / etc.} |
| Service-to-service auth | {mTLS / JWT / API key} | {details} |
| Authorisation model | {RBAC / ABAC / policy-based} | {details} |

### Data Protection

- **At rest:** {encryption standard, key management}
- **In transit:** {TLS version, certificate management}
- **PII handling:** {masking, tokenisation, GDPR compliance}

### Secrets Management

- **Tool:** {Azure Key Vault / AWS Secrets Manager / HashiCorp Vault}
- **Rotation policy:** {frequency, automation}

### Compliance & Governance

- {List applicable standards: SOC2, ISO 27001, GDPR, HIPAA, etc.}
- {Link to threat model if available}

---

## 5. Integration Points

External systems, third-party APIs, and inter-service contracts.

<!-- Embed or reference the API Flow diagram (item 2) if applicable -->

| Integration | Direction | Protocol | Auth | SLA | Owner |
|---|---|---|---|---|---|
| {partner_api} | Outbound | REST / HTTPS | OAuth2 | 99.9% | {team} |
| {payment_provider} | Outbound | REST / HTTPS | API key | 99.95% | {team} |
| {event_bus} | Bidirectional | AMQP | mTLS | — | {team} |

### Error Handling & Resilience

- **Retry policy:** {exponential backoff, max retries}
- **Circuit breaker:** {threshold, recovery time}
- **Dead letter queue:** {where undeliverable messages go}
- **Timeout policy:** {default timeout, per-integration overrides}

---

## 6. ADR References

Complete index of Architecture Decision Records for this project.

| ADR | Title | Status | Date | Impact |
|---|---|---|---|---|
| ADR-0001 | {title} | Accepted | {date} | {brief impact} |
| ADR-0002 | {title} | Accepted | {date} | {brief impact} |

> Full ADR documents: `docs/adr/NNNN-*.md`

---

## 7. Tech Stack Rationale

Why each technology was chosen, and what it replaced or was considered against.

| Layer | Technology | Rationale | Alternatives Considered |
|---|---|---|---|
| Frontend | {React / Angular / etc.} | {why chosen} | {what else was evaluated} |
| Backend | {Python FastAPI / .NET / etc.} | {why chosen} | {alternatives} |
| Database | {PostgreSQL / CosmosDB / etc.} | {why chosen} | {alternatives} |
| Messaging | {Service Bus / Kafka / etc.} | {why chosen} | {alternatives} |
| Hosting | {AKS / App Service / etc.} | {why chosen} | {alternatives} |
| CI/CD | {Azure DevOps / GitHub Actions} | {why chosen} | {alternatives} |

> Source: `agent.md §12.2` (project tech stack) and ADRs.

---

## Revision History

| Rev | Date | Author | Summary of changes |
|-----|------|--------|--------------------|
| 1.0 | {YYYY-MM-DD} | Aldo + @{user} | Initial version — {brief description of what was captured} |

> **Revision rules:** new row on every update, never edit existing rows. See
> the `sdlc-prepare-deliverable` skill (Revision history) for the full protocol.

---

> **Source:** Product context: `product-context.md` | Project config: `framework/agent.md §12`
> **Specs:** {comma-separated spec IDs} | **ADRs:** {comma-separated ADR IDs}
> **Last updated:** {YYYY-MM-DD}
