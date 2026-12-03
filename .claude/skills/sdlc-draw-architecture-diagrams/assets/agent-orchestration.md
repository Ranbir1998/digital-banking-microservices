<!-- Asset of the sdlc-draw-architecture-diagrams skill — template 6, Agent orchestration. Copy the Mermaid block below and replace the example nodes with the project's real components. -->

```mermaid
flowchart TB
    subgraph orchestration ["Agent Orchestration Layer"]
        Router["Router / Supervisor Agent"]
        PlanAgent["Planning Agent"]
        ExecAgent["Execution Agent"]
        ValidAgent["Validation Agent"]
    end

    subgraph tools ["Tools & Skills"]
        Search["Search Tool"]
        CodeExec["Code Execution"]
        APICall["API Integration"]
        Memory["Agent Memory<br/><i>Vector Store</i>"]
    end

    subgraph infra ["Infrastructure"]
        LLM["LLM Provider<br/><i>Azure OpenAI</i>"]
        VectorDB[("Vector DB<br/>AI Search")]
        State[("State Store<br/>Cosmos DB")]
    end

    User(["User"]) --> Router
    Router --> PlanAgent
    Router --> ExecAgent
    Router --> ValidAgent
    PlanAgent --> tools
    ExecAgent --> tools
    ValidAgent --> tools
    tools --> LLM
    tools --> VectorDB
    tools --> State
    Memory --> VectorDB
```
