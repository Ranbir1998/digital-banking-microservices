<!-- Asset of the sdlc-draw-architecture-diagrams skill — template 2, API flow (sequence). Copy the Mermaid block below and replace the example nodes with the project's real components. -->

```mermaid
sequenceDiagram
    autonumber
    actor User
    participant FE as Frontend
    participant API as API Gateway
    participant Svc as Order Service
    participant Pay as Payments API
    participant DB as Database

    User->>FE: Submit order
    FE->>API: POST /v1/orders (JWT)
    API->>API: Validate JWT + scopes
    API->>Svc: Forward request
    Svc->>DB: BEGIN transaction
    Svc->>DB: INSERT order (status=draft)
    Svc->>Pay: POST /v2/intents (idempotency_key)
    Pay-->>Svc: 201 PaymentIntent
    Svc->>DB: UPDATE order (status=paid)
    Svc->>DB: COMMIT
    Svc-->>API: 201 OrderCreated
    API-->>FE: 201 + order payload
    FE-->>User: Confirmation screen
```
