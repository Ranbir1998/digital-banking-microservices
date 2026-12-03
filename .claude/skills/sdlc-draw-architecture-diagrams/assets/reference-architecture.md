<!-- Asset of the sdlc-draw-architecture-diagrams skill — template 4, Reference architecture. Copy the Mermaid block below and replace the example nodes with the project's real components. -->

```mermaid
flowchart TB
    subgraph clients ["Clients"]
        Web["Web App"]
        Mobile["Mobile App"]
        ExtAPI["Partner API"]
    end

    subgraph gateway ["API Layer"]
        APIM["API Management<br/><i>Azure APIM</i>"]
        Auth["Auth Service<br/><i>Entra ID / OIDC</i>"]
    end

    subgraph services ["Application Services"]
        SvcA["Service A"]
        SvcB["Service B"]
        SvcC["Service C"]
    end

    subgraph data ["Data Layer"]
        DB1[("Primary DB<br/>PostgreSQL")]
        DB2[("Analytics DB<br/>Synapse")]
        Cache[("Cache<br/>Redis")]
        Blob[("Blob Storage")]
    end

    subgraph infra ["Horizontal Services"]
        Log["Logging<br/><i>App Insights</i>"]
        Monitor["Monitoring<br/><i>Azure Monitor</i>"]
        Queue[["Message Bus<br/><i>Service Bus</i>"]]
    end

    clients --> APIM
    APIM --> Auth
    APIM --> services
    services --> data
    services --> Queue
    Queue --> services
    services -.->|telemetry| Log
    services -.->|metrics| Monitor
```
