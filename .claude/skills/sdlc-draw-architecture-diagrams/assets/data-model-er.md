<!-- Asset of the sdlc-draw-architecture-diagrams skill — template 1, Data model (ER). Copy the Mermaid block below and replace the example nodes with the project's real components. -->

```mermaid
erDiagram
    Customer ||--o{ Order : places
    Order ||--|{ OrderItem : contains
    Order }|--|| PaymentIntent : "paid via"

    Customer {
        uuid id PK
        string email "unique, not null"
        string name "not null"
        timestamp created_at "UTC"
    }
    Order {
        uuid id PK
        uuid customer_id FK "→ Customer.id"
        decimal total "10,2 >= 0"
        enum status "draft|paid|shipped|cancelled"
        timestamp created_at "UTC"
    }
    OrderItem {
        uuid id PK
        uuid order_id FK "→ Order.id"
        uuid product_id FK
        int quantity ">= 1"
        decimal unit_price "10,2"
    }
    PaymentIntent {
        uuid id PK
        uuid order_id FK "→ Order.id"
        enum status "pending|captured|failed"
        string provider_ref "Stripe/Adyen ref"
    }
```
