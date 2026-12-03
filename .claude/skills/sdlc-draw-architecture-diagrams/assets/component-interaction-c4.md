<!-- Asset of the sdlc-draw-architecture-diagrams skill — template 3, Component interaction (C4-style). Copy the Mermaid block below and replace the example nodes with the project's real components. -->

```mermaid
flowchart TB
    subgraph boundary ["System Boundary"]
        direction TB
        FE["Frontend SPA<br/><i>React + Next.js</i>"]
        API["API Gateway<br/><i>Kong / Azure APIM</i>"]
        OrderSvc["Order Service<br/><i>Python FastAPI</i>"]
        InventorySvc["Inventory Service<br/><i>Python FastAPI</i>"]
        NotifSvc["Notification Service<br/><i>Azure Functions</i>"]
    end

    subgraph external ["External"]
        PayAPI["Payments API<br/><i>Stripe</i>"]
        EmailSvc["Email Provider<br/><i>SendGrid</i>"]
    end

    subgraph data ["Data Stores"]
        DB[("PostgreSQL")]
        Cache[("Redis")]
        Queue[["Azure Service Bus"]]
    end

    FE -->|REST / HTTPS| API
    API --> OrderSvc
    API --> InventorySvc
    OrderSvc --> DB
    OrderSvc --> Cache
    OrderSvc -->|async| Queue
    Queue --> NotifSvc
    NotifSvc --> EmailSvc
    OrderSvc -->|HTTPS| PayAPI
```
