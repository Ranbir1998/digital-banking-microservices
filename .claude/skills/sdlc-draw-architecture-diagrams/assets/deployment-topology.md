<!-- Asset of the sdlc-draw-architecture-diagrams skill — template 5, Deployment topology. Copy the Mermaid block below and replace the example nodes with the project's real components. -->

```mermaid
flowchart TB
    subgraph azure ["Azure Subscription"]
        subgraph rg ["Resource Group: rg-myproject-prod"]
            subgraph aks ["AKS Cluster"]
                Pod1["Order Service<br/>2 replicas"]
                Pod2["Inventory Service<br/>2 replicas"]
                Ingress["NGINX Ingress"]
            end
            APIM["Azure APIM"]
            DB[("Azure PostgreSQL<br/>Flexible Server")]
            Redis[("Azure Cache<br/>for Redis")]
            SB[["Azure Service Bus"]]
            KV["Azure Key Vault"]
            AI["App Insights"]
        end

        subgraph rg_shared ["Resource Group: rg-shared"]
            ACR["Container Registry"]
            Entra["Entra ID"]
        end
    end

    APIM --> Ingress
    Ingress --> Pod1
    Ingress --> Pod2
    Pod1 --> DB
    Pod1 --> Redis
    Pod1 --> SB
    Pod2 --> DB
    Pod1 --> KV
    Pod2 --> KV
    Pod1 -.-> AI
    Pod2 -.-> AI
    ACR -.->|image pull| aks
    Entra -.->|auth| APIM
```
