# GenAI Agent Development Guidelines

> **Stack-specific guideline for agentic AI projects using LangGraph on Azure.**
> Cody loads this guideline when `agent.md §12.2` declares an AI/agentic domain
> (e.g., LangGraph, LangChain, OpenAI Azure, agentic system).
>
> This complements `python.md` (standard FastAPI patterns) — load BOTH when building
> AI agents. `python.md` covers the application layer; this file covers the agent layer.
>
> **Source:** Accenture GenAI Agent Development Handbook
>
> **Covers:** Reference architecture, agent classification & orchestration (Workflow /
> Dynamic / Swarm), LangGraph patterns, agent memory (STM/LTM), frontend integration
> (Sync/SSE/Async), MCP protocol, A2A protocol, Langfuse observability, error handling,
> deployment options, agent inventory & cataloging, 3-tier prompt reusability (Agents /
> Golden Prompts / Solution-Specific Prompts), code reuse & repository structure.

---

## Purpose and Target Audience

This handbook defines the golden path for building production-grade agentic applications on Azure using LangGraph. It gives opinionated, reusable patterns for state and memory, tool design, orchestration, A2A communication, observability, evaluation, and deployment — optimized for PaaS/serverless, cost control, and Responsible AI. The goal is to minimize decision fatigue, prevent common anti-patterns, and enable fast, safe, and repeatable delivery across teams.

**What this is:**

- A concise set of defaults, checklists, and templates that work out-of-the-box.
- Architecture and code conventions that keep agents reliable, observable, and cheap.
- A catalogue of “do/don’t” practices to avoid dead ends (spaghetti graphs, memory bloat, prompt sprawl).
- Guidance to design for composability and reuse (utility/super/orchestrator agents, tool registry, prompt marketplace).

**What this is not:**

- A full Azure catalogue or an exhaustive LangGraph tutorial.
- A replacement for solution-specific threat modeling, data governance, or client security reviews.

**Target Audience:**

- **Dev Leads / Senior Engineers:** define structure, enforce standards, review PRs for graph/tool design and observability.
- **Application/ML Engineers:** implement agents, tools, and graphs using the templates and checklists.
- **Architects / DevOps:** shape deployment, scaling, SLOs, cost guardrails, and runtime policies.
- **QA:** use evaluation rubrics and acceptance criteria to sign off on quality and safety.

**How to use this handbook:**

1. Start with the Reference Architecture and Tech Stack to pick the approved building blocks.
2. Use Agent Definition/Attributes to declare the contract; scaffold with the starter template.
3. Choose an Orchestration Pattern and A2A communication approach; apply the anti-patterns checklist.
4. Wire Observability (eval, traces, cost/tokens) before feature work.
5. Contribute to Reuse (utility agents, tools, prompts) to grow the internal marketplace.
## Reference Architecture

This Agentic AI Reference Architecture establishes the core technical foundation for building agentic applications that are modular, scalable, and secure. It supports seamless integration of structured, unstructured, and multimodal data through advanced ingestion pipelines, preprocessing workflows, and ontology-driven transformation. The hybrid data layer — comprising SQL, NoSQL, Vector, and Graph databases — enables efficient semantic retrieval, contextual reasoning, and memory persistence. Built-in capabilities for access management, observability, deployment automation, and Responsible AI governance ensure reliable, compliant, and production-ready implementations.

### 1. Data Sources

Data Sources form the foundation of the Agentic AI ecosystem, providing the raw inputs required for intelligence generation and contextual reasoning. They include structured data from enterprise systems (e.g., ERP, MES, PLM, CRM, SQL databases), semi-structured data from APIs or logs, and unstructured or multimodal data such as documents, images, audio, and video. User prompts, events, and telemetry streams are also key dynamic sources.

### 2. Ingestion Layer

Standardizes data intake through batch, streaming, or synchronous/asynchronous connectors. Supports text inputs, file uploads, and database connectors. The architecture allows adaptive ingestion pipelines that handle varying formats and latencies.

### 3. Data Pre-Processing

Responsible for cleansing, cataloging, metadata enhancement, transformation, chunking, embedding, and indexing of raw data. Image processing and ontology-based transformations enrich and structure inputs for AI consumption. Supports both vector and graph transformations for complex reasoning.

### 4. Data Storage

Provides a hybrid storage layer comprising SQL, NoSQL, Vector, Graph databases, file storage, and caching. Access control mechanisms enforce security and governance across data assets. Enables structured, unstructured, and semantic data to coexist for agentic processing.

### 5. Data Services

Includes domain-specific adapters, retrieval pipelines, contextual linking, memory management, graph operations, and semantic search. Provides specialized services to transform and contextualize raw data into actionable insights for agents. Memory management ensures agents maintain relevant context across interactions.

### 6. Agents

Represents the agents involved in the use cases. Covers agent development guidelines including classification, hosting, and lifecycle management. The reference architecture ensures agents are developed with the appropriate ecosystem support and integrated seamlessly.

### 7. Agent Utilities

Enables management of agent attributes, configurations, workflows, memory, and prompts. Supports inter-agent communication (A2A) for collaborative reasoning. Workflow management and memory handling allow persistent context and adaptive behavior across multi-step tasks.

### 8. Agent Ops

Covers observability, prompt operations, and response evaluation. Ensures continuous monitoring, performance tracking, and quality assurance for deployed agents. Facilitates iterative improvement and fine-tuning of agent behavior.

### 9. User Interface

Defines components for dashboards, access management, personalization, session handling, and feedback collection. Provides a framework for secure and controlled user interactions with agents, standardizing typical elements of agentic solutions.

### 10. Application Enablement

Supports user management, agent deployments, APIs, sync/async communication, session management, and error handling. Provides foundational services for scalable and secure deployment of agentic applications.

### 11. Horizontal Services

Cross-cutting services including Security, Secure Vaults, Monitoring & Logging, DevOps, LLM Ops, API Ops, and Responsible AI (RAI). These services enforce governance, reliability, compliance, and operational excellence across all layers.
## Solution Tech Stack

| Layer | Component | Tech Stack |
|---|---|---|
| **Foundation Models** | Large Language Models | Models Supported by AI Foundry |
| | Embedding Models | Models Supported by AI Foundry |
| **Agent Frameworks** | Agent Orchestration | LangGraph (Declarative Workflows and ReACT Orchestrations) |
| | Multi-Agent Collaboration | LangGraph (Supervisor and Swarm Patterns) |
| | Tools | Tool Calling via LangGraph decorators, Azure OpenAI Function Calling |
| **Agent Memory** | STM | Azure Cache for Redis |
| | LTM | PostgreSQL Store |
| **Knowledge Integration** | Vector Store | Azure AI Search (Vector enabled) |
| | Document DB | Azure Cosmos DB |
| | RDBMS | PostgreSQL |
| | File Storage | Azure Blob Storage |
| **Security & Monitoring** | Identity Management | Microsoft Entra ID (formerly Azure Active Directory) |
| | Secret Management | Azure Key Vault |
| | API Governance | Azure API Management, Azure App Gateway |
| | Monitoring & Logging | Azure Monitor, Application Insights; Langfuse for Agent Observability |
| **DevOps & Deployment** | Containerization | Azure Container Apps, Azure Container Registry |
| | CI/CD Pipelines | Azure DevOps, GitHub Actions |
| **Backend Stack** | Application Layer | Python |
| | API Framework | FastAPI |
| **Frontend Stack** | Web UI | React.js (deployed via Azure Web Apps) |

## Agent Definition, Classification, and Orchestration Patterns

We use an Agent Tree to structure roles and complexity inside a flow:

- **Orchestrator** – owns the end-to-end use case goal, policies, and overall success.
- **(Optional) Planner** – only in Dynamic Orchestration; decomposes a goal into tasks at runtime.
- **Super Agents** – user-facing “brains” for complex tasks; sequence Utilities, keep context, justify outputs.
- **Utility Agents** – precise executors tied to one (or a small family of) Tools; low autonomy, high reliability.
- **Tools** – pure capabilities (APIs/functions/models) that perform concrete operations.

This hierarchy keeps reasoning where it belongs, makes interfaces testable, and enables reuse at each layer.
### Agent Types

#### Orchestrator

**Role.** Understands, confirms, and aligns to the user goal in the specific use case, enforces guardrails, selects the orchestration style, and finalizes the result.

**Responsibilities:**

- Normalize the Goal/Activities and session context.
- Workflow: follow the graph; evaluate gates and conditions.
- Dynamic: call the Planner and route plan steps to Super/Utility agents.
- Manage Human In the Loop: ask for missing info, request approvals, pause/resume.
- Maintain recursion/loop guards and summarize/trim history.

**Anti-patterns:** doing domain work itself; dumping full history into prompts.

#### Planner (used only in Dynamic Orchestration)

**Role.** Decomposes the goal into a typed task list and recommends which agent should do each step.

**Notes:**

- Implement as a subgraph or Utility Agent behind a feature flag.
- It never calls Tools directly; it proposes who should work and in what order.

**Anti-patterns:** using a Planner for a static workflow; free-form, untyped plans; assigning tasks to Tools directly.

#### Super Agents (user-facing “brains”)

**Role.** Domain specialists that can sequence multiple Utilities, keep context, and justify their outputs.

**User experience (“co-pilot” feel):**

- Ask for missing pieces; explain assumptions and intermediate results.
- Provide reasoned justifications (what they checked and why).
- Offer override/approval points before side-effects.

**Responsibilities:**

- Interpret a plan step (Dynamic) or an incoming edge (Workflow).
- Choose the right Utility Agents, order them, and merge results.
- Maintain domain context (ontologies, constraints) and apply domain-level guardrails.

**Anti-patterns:** hiding global policy; sprawling across domains; bypassing Utilities to hit Tools directly.

#### Utility Agents (precise executors)

**Role.** Minimal-autonomy agents tightly coupled to one tool or a small family of related tools (SQL exec, vector/graph search, CAD parser, SAP call, etc.). Their job is to do one thing exceptionally well, on demand and at scale.

**Design:**

- Fixed contract and clear preconditions (inputs must be complete; they do not chase missing info).
- Idempotent with retries/backoff and a DLQ (Dead-Letter Queue) for non-retriable or exhausted attempts.
- Emit typed outputs with latency and cost annotations.

**Anti-patterns:** broad “Swiss-army-knife” utilities; prompting the user for information; free-form JSON outputs.

#### Tools (capabilities)

**Role.** Functions/APIs that integrate with systems and data.

**Requirements:**

- Typed I/O (Pydantic/OpenAPI/JSON Schema), timeouts, and error taxonomy.
- RBAC via Entra roles; APIM policies; constrained egress; secrets in Key Vault.
- Stateless or minimally stateful; side-effects must be idempotent.

**Anti-patterns:** returning prose; no timeouts; embedding credentials/config in code.
### Choosing the style (quick picker)

| Situation | Prefer |
|---|---|
| Regulated, repeatable process; clear sequence | Workflow Pattern (no Planner) |
| Many unknowns; steps depend on discovered info | Dynamic Orchestration (+ Planner) |
| Cross-domain, multi-tool problem with missing inputs | Dynamic, Super as co-pilot + HITL |

### Class-specific anti-patterns (recap)

| Agent class | Anti-patterns |
|---|---|
| **Orchestrator** | Domain logic creep; no loop/budget guards; context bloat |
| **Planner** | Used in fixed flows; untyped plans; tool-level assignments |
| **Super-Agent** | Too much autonomy (making external changes itself); bypassing Utilities |
| **Utility Agent** | Asking users questions; doing planning; broad capabilities |
| **Tool** | No schema/timeouts; secrets in code; non-idempotent side-effects |

### Orchestration Styles

#### 1) Workflow Pattern (fixed orchestration)

- **What it is:** A predetermined sequence encoded directly in the LangGraph graph (edges/conditions/subgraphs).
- **Where the “planning” happens:** In the graph topology; no Planner component is required.
- **When to use:** Stable processes with known steps, regulated flows, or latency-sensitive paths.
- **Typical cast:** Orchestrator ➜ Super Agent(s) ➜ Utility Agents ➜ Tools.

#### 2) Dynamic Orchestration (runtime planning)

- **What it is:** The Orchestrator asks a Planner to propose tasks and assignments dynamically.
- **When to use:** Open-ended/variable goals, multi-domain problems, incomplete inputs, or changing constraints.
- **Typical cast:** Orchestrator ➜ Planner (plan) ➜ Super Agent(s) (sequence) ➜ Utilities ➜ Tools.

#### 3) Collaborative / Swarm-Based Orchestration

- **What it is:** Multiple agents work together in parallel, sharing context and insights to co-create or validate outcomes. The Orchestrator facilitates coordination and consensus rather than strict control.
- **When to use:** Decentralized, multi-specialist, or validation-heavy problems where collective reasoning improves results.
- **Typical cast:** Orchestrator ➜ Multiple Super Agents (collaborators) ➜ Utilities ➜ Tools.

!!! tip “Rule of thumb”
    - If the optimal next step is **predictable**, use **Workflow** Orchestration.
    - If the next step depends on **evolving context**, use **Dynamic** Orchestration (with a Planner).
    - If multiple agents need to **collaborate, cross-validate, or co-create** based on shared or partial knowledge, use **Collaborative / Swarm** Orchestration.

## Agent Development Framework – LangGraph

LangGraph is a powerful open-source framework designed to simplify building stateful, multi-agent applications using natural language and large language models (LLMs).

**Components of LangGraph:**

- Nodes
- Edges
- State
- Graph

### Building Blocks of LangGraph

LangGraph is built on a few fundamental ideas that are simple but powerful.

#### 1. State

It stores key information that your agents need to complete their tasks. It can also store the information that can be passed from agent to agent. Every node in the graph reads from and updates the shared state.

#### 2. Nodes

Nodes are a fundamental building block of an agent’s workflow that represents a single, self-contained action or computation step—such as invoking a model, executing a function, or making a decision—through which data flows and the shared state is read and updated.

#### 3. Edges

Edges are connections between nodes. They define what happens next after a node finishes its task.

**Example:**

- `START` → `Research`
- `Research` → `Write`
- `Write` → `END`

It’s like drawing arrows between steps in a flowchart. You control the sequence.

#### 4. StateGraph

StateGraph is a workflow builder to:

- Add nodes
- Connect them with edges
- Define the overall flow
- Compile it into an executable program

#### 5. @tool Decorator

The `@tool` decorator in LangGraph is used to define a function as a callable tool that an agent can invoke during its workflow to perform specific tasks or external actions.

### Types of Agents

#### ReAct Agents (Reason + Act)

These agents follow a simple yet powerful loop:

- Think about the user input
- Decide what tool or action to take (this is where the agent needs to be able to read the docstring to decide which one to use)
- Use a tool if needed
- Reflect on the result
- Repeat if necessary

**When to use ReAct?**

When we need:

- Agents to use tools dynamically (e.g., search, calculator)
- Step-by-step decision making
- Clear logs of reasoning paths

Use ReAct when you want flexibility and tool usage combined with transparency.

#### Chain-of-Thought Agents

These agents don’t take immediate action — instead, they explain their reasoning step-by-step before giving a final answer.

**When to use Chain-of-Thought agent?**

When we need:

- Interpretable reasoning
- No tool use, just better logic
- The task is complex (math, puzzles, planning)

#### Custom Agents

We can develop Custom Agents by building our own agentic logic.

For example:

- Agents that call APIs directly
- Agents with conditional rules
- Agents who talk to other agents

### Agent Architectures

There are many ways that an LLM can control an application:

- An LLM can route between two potential paths
- An LLM can decide which of many tools to call
- An LLM can decide whether the generated answer is sufficient or more work is needed

#### Declarative Workflows

Declarative Workflows in LangGraph allow developers to define agent behavior and logic using a high-level, descriptive structure (rather than imperative code), specifying what the workflow should accomplish through interconnected nodes and edges—while LangGraph handles how the execution flows, enabling clearer, modular, and maintainable agent design.

#### Functional API

The Functional API in LangGraph enables developers to build agent workflows programmatically using Python functions—defining nodes, edges, and state transitions through direct function calls—offering fine-grained control, flexibility, and dynamic graph construction compared to declarative workflow definitions.

### Do’s and Don’ts

When deciding on or implementing an Agent Development Framework using LangGraph:

**Do’s:**

- **Assess architectural compatibility:** Ensure your existing system and codebase align well with LangGraph’s Python-native and modular structure.
- **Define clear agent objectives:** Identify what tasks, goals, and decision flows the agent must perform before designing the graph.
- **Leverage reusable nodes:** Build modular nodes (e.g., retrieval, summarization, reasoning) that can be reused across workflows.
- **Maintain a well-structured state:** Design a consistent and meaningful state schema for smooth data flow between nodes.
- **Use conditional and looping edges thoughtfully:** Implement them to enable adaptive behavior without making the workflow overly complex.
- **Integrate with LLM and tools efficiently:** Optimize LLM calls and tool executions to reduce latency and API costs.
- **Test and visualize workflows:** Use LangGraph’s debugging and visualization features to trace state transitions and detect logical errors.
- **Document graph logic:** Maintain clear documentation of node purposes, data flows, and dependencies for long-term maintainability.
- **Start small, then scale:** Begin with simple graphs, validate performance, and progressively add complexity and autonomy.

**Don’ts:**

- **Don’t mix imperative and declarative styles haphazardly:** Choose a consistent workflow definition style (functional or declarative) to avoid confusion.
- **Don’t overload nodes with multiple responsibilities:** Each node should perform one focused action to keep workflows clear and maintainable.
- **Don’t neglect state management:** Poorly designed or untracked states can lead to inconsistent behavior and debugging challenges.
- **Don’t hard-code dependencies or API keys:** Use configuration management for portability and security.
- **Don’t skip error handling and recovery:** Always implement fallback paths or retry mechanisms for robustness in long-running workflows.
- **Don’t ignore scalability or resource limits:** Monitor memory, execution time, and concurrency when deploying complex graphs.
- **Don’t bypass testing:** Validate each node independently before integrating into the main workflow.
- **Don’t overcomplicate the graph:** Keep the design intuitive; excessive branching or nested subgraphs reduce transparency.
### Agent Attributes / Configuration

When adding an agent to a use case, it is important to clearly define its attributes. These attributes should capture the agent’s capabilities, expected inputs and outputs, and operational parameters. A structured and consistent definition ensures agents can operate reliably, interact seamlessly with other components, and be easily managed and monitored. Refer to the table below for the recommended attributes and descriptions.

| Sl. No | Attribute | Description | Value | Reference |
|---|---|---|---|---|
| 1 | Agent Name* | The name assigned to the agent. This needs to be uniform across all usage paradigms. Example: "Production Line Quality Inspector" or "Maintenance Scheduler Agent." | Free Text | |
| 2 | Agent ID* | A unique identifier for the agent to ensure distinct identity in a multi-agent system. Example: AGENT_PROD_QUALITY_001 or MAINT_AGENT_003. | Free Text | |
| 3 | Archetype* | Defines the agent’s primary role or purpose, such as whether it works with structured data, unstructured data, or is focused on decision-making or supervisory tasks. | List | Structured, Unstructured, Decision Making, Supervision etc. |
| 4 | Agent Description* | A detailed explanation of what the agent does and its primary function/goal. Example: "The Quality Inspector Agent identifies defective products using vision and sensor data to reduce scrap rates and optimize quality." | Free Text | |
| 5 | Agent Classification* | The type of agent based on its functionality or domain role. | List | Utility / Super / Orchestration Agent |
| 6 | Custom / Context Prompts | System messages or predefined instructions that set the behavior, tone, and context for the agent. These prompts help the agent interpret and process user inputs effectively. | Free Text | |
| 7 | Workflow Details | The list of workflows or processes the agent is part of, specifying its role within the system. | List | |
| 8 | Input | The data or parameters the agent requires to function, typically in JSON format. | JSON | |
| 9 | Output | The data or results the agent generates, typically in JSON format. | JSON | |
| 10 | Tools / Agents Used* | The specific tools, APIs, the agent uses to perform its tasks. In case of Super Agents and Orchestration agent, the list will contain the utility agents that will be controlled/used. | List | To be picked from Tools YAML file |
| 11 | Agent Memory* | The type of memory used to store and retrieve relevant data during operations. | List | STM (Cache), LTM, Episodic etc. |
| 12 | LLM* | The specific Large Language Model used for processing. | Choice of LLMs | |
| 13 | Agent Access Permissions | The list of permissions the agent requires to access data or systems securely. | List | |
| 14 | Error Handling | The agent’s mechanisms for managing errors, such as retries, fallback logic, or notifications. | Free Text | |
| 15 | Monitoring and Logging | Parameters that are being/should be logged and monitored for the Agent. | List | Traces, latency, cost, tokens, generations etc. |
| 16 | Stream Capability | Indicates if Agent provides intermediate results during processing or not. | Yes / No | |
| 17 | RAI | Shall indicate what all services of RAI is needed by the agent. | List | None, Input Filtering, Output Filtering, context validation etc. |

\* Mandatory Attributes that need to be defined.

### Mandatory Graph Compilation Rules (Cody / AI enforced)

Every compiled LangGraph graph (`StateGraph.compile()`) in this project MUST comply with
the following rules. These are **NOT optional best practices** — they are required for
production safety. AI coding agents (Cody) MUST apply them on every graph compilation,
even when the active ADR is silent on these topics.

| # | Rule | Implementation | Violation behaviour |
|---|------|----------------|---------------------|
| 1 | **Recursion limit** | Pass `config={"recursion_limit": N}` on every `.invoke()` / `.ainvoke()` call. `N` comes from settings (`AGENT_GRAPH_RECURSION_LIMIT`, default: 25). | Catch `GraphRecursionError` → surface user-friendly 503. Never invoke without a limit. |
| 2 | **Checkpointer** | Compile with `.compile(checkpointer=...)` using `RedisSaver` (or configured backend per `agent.md §12.2`). Disable only via explicit setting (`AGENT_CHECKPOINTER_ENABLED=false`). | When Redis unavailable, degrade gracefully (compile without checkpointer) but log a warning. |
| 3 | **Thread ID** | When checkpointer is active, every invoke config must include `{"configurable": {"thread_id": "<session_id>"}}`. | Without `thread_id`, checkpoint state leaks across sessions — this is a data-isolation bug. |
| 4 | **Agent Tree hierarchy** | Orchestrator → Super Agent → Utility Agent → Tools. Never compile a flat graph with domain logic in the orchestrator. | ADR must define and justify the chosen pattern with Alternatives Considered. |
| 5 | **Graceful degradation** | Every subgraph must handle its own errors. A crash in one domain subgraph must not take down the orchestrator or other subgraphs. | Orchestrator catches subgraph exceptions, logs them, and returns a partial result or user-friendly error. |

**When the ADR is silent on any of these rules, the guideline default applies.**
Cody does NOT need ADR permission to apply these — they are framework-level mandates.

**Reference implementation pattern:**

```python
from langgraph.graph import StateGraph
from langgraph.checkpoint.redis import RedisSaver
from langgraph.errors import GraphRecursionError

# Settings — from environment, not hardcoded
REDIS_URL = settings.REDIS_URL
RECURSION_LIMIT = settings.AGENT_GRAPH_RECURSION_LIMIT  # default: 25
CHECKPOINTER_ENABLED = settings.AGENT_CHECKPOINTER_ENABLED  # default: true

# Compile with checkpointer
if CHECKPOINTER_ENABLED:
    checkpointer = RedisSaver.from_conn_string(REDIS_URL)
    graph = builder.compile(checkpointer=checkpointer)
else:
    graph = builder.compile()  # explicit opt-out, logged

# Invoke with recursion limit + thread_id
try:
    result = graph.ainvoke(
        inputs,
        config={
            "recursion_limit": RECURSION_LIMIT,
            "configurable": {"thread_id": session_id},
        },
    )
except GraphRecursionError:
    logger.error("Graph recursion limit reached", extra={"session_id": session_id})
    raise HTTPException(503, "Processing limit reached. Please simplify your request.")
```

## Agent Memory Management

### Conceptual Overview

Short-Term Memory (STM) is thread-scoped conversation/context persisted via checkpoints. STM should be kept within model context limits using trimming, deletion, or summarization strategies.
Long-Term Memory (LTM) stores user/app knowledge across sessions in custom namespaces. Think in human-memory analogies:

- **Semantic** (facts)
- **Episodic** (experiences/actions)
- **Procedural** (instructions/policies)

LTM can be updated in the hot path (immediate, visible) or in the background (decoupled, scheduled).
### Recommended Design Patterns for STM

**Production-grade STM with checkpointers:** Persist threads and replay reliably using database-backed checkpointers (e.g., Postgres; MongoDB and Redis are supported). Our production standard is Azure Cache for Redis.

```python
from langgraph.graph import StateGraph
from langgraph.checkpoint.redis import RedisSaver  # Redis-backed persistence
import os
REDIS_URL = os.getenv(
    "AZURE_REDIS_URL",
    "rediss://:<>",
)
with RedisSaver.from_conn_string(REDIS_URL) as checkpointer:
    graph = StateGraph(...).compile(checkpointer=checkpointer)
```

Each run should include a `thread_id` in config:

```python
cfg = {"configurable": {"thread_id": "thread-42"}}
result = graph.invoke({"messages": [...]}, config=cfg)
```

Retrieve state or history; replay from a checkpoint:

```python
snap = graph.get_state(cfg)                 
hist = list(graph.get_state_history(cfg)) 
cfg_cp = {
    "configurable": {
        "thread_id": "thread-42",
        "checkpoint_id": "..."
    }
}
graph.invoke(None, config=cfg_cp)
```

**Keep STM within token limits:** 
Goal: prevent overflows of the model’s context window while preserving useful conversational continuity. Use a combination of trimming, deletion, summarization, checkpoint management, and (when needed) custom filters.

#### Trim Messages

Trimming reduces the message list before calling the LLM, based on an approximate token budget.

**In an agent (via `pre_model_hook`):**

```python
from langchain_core.messages.utils import (
    trim_messages,
    count_tokens_approximately,
)
from langgraph.prebuilt import create_react_agent
# Called before the node that invokes the LLM
def pre_model_hook(state):
    trimmed = trim_messages(
        state["messages"],
        strategy="last",                
        token_counter=count_tokens_approximately,
        max_tokens=384,           
        start_on="human",
        end_on=("human", "tool"),
    )
    return {"llm_input_messages": trimmed}
agent = create_react_agent(model, tools, pre_model_hook=pre_model_hook, checkpointer=checkpointer)
```

**In a workflow node:**

```python
from langchain_core.messages.utils import trim_messages, count_tokens_approximately
from langgraph.graph import MessagesState
def call_model(state: MessagesState):
    pruned = trim_messages(
        state["messages"],
        strategy="last",
        token_counter=count_tokens_approximately,
        max_tokens=128,
        start_on="human",
        end_on=("human", "tool"),
    )
    response = model.invoke(pruned)
    return {"messages": [response]}
```

#### Delete Messages

Delete when you need permanent removal from LangGraph state. Requires the messages channel to use the add_messages reducer (e.g., MessagesState), so deletions are applied by ID.

**Remove the oldest N messages:**

```python
from langchain_core.messages import RemoveMessage
def delete_earliest(state):
    msgs = state["messages"]
    if len(msgs) > 2:
        return {"messages": [RemoveMessage(id=m.id) for m in msgs[:2]]}
```

**Remove all messages (reset history):**

```python
from langgraph.graph.message import REMOVE_ALL_MESSAGES
from langchain_core.messages import RemoveMessage
def delete_all(state):
    return {"messages": [RemoveMessage(id=REMOVE_ALL_MESSAGES)]}
```

#### Summarize Messages (Compress History)

 Summarization replaces earlier turns with a compact summary while keeping recent context verbatim.

**Agent:** Use a prebuilt `SummarizationNode` as a pre-model hook:

```python
from langchain_anthropic import ChatAnthropic
from langmem.short_term import SummarizationNode, RunningSummary
from langchain_core.messages.utils import count_tokens_approximately
from langgraph.prebuilt import create_react_agent
from langgraph.prebuilt.chat_agent_executor import AgentState
model = ChatAnthropic(model="claude-3-7-sonnet-latest")
summarization_node = SummarizationNode(
    token_counter=count_tokens_approximately,
    model=model,
    max_tokens=384, # input budget for the next LLM call           
    max_summary_tokens=128,   # size target for the summary
    output_messages_key="llm_input_messages",
)
class State(AgentState):
    # Track prior summaries to avoid re-summarizing every call
    context: dict[str, RunningSummary]
agent = create_react_agent(
    model=model,
    tools=tools,
    pre_model_hook=summarization_node,
    state_schema=State,
    checkpointer=checkpointer,
)
```

**Workflow:** Rolling summary + prune:

```python
from langgraph.graph import MessagesState
from langchain_core.messages import HumanMessage, RemoveMessage
class State(MessagesState):
    summary: str
def summarize_conversation(state: State):
    summary = state.get("summary", "")
    if summary:
        prompt = (
            f"This is a summary of the conversation to date: {summary}\n\n"
            "Extend the summary by taking into account the new messages above:"
        )
    else:
        prompt = "Create a summary of the conversation above:"
    messages = state["messages"] + [HumanMessage(content=prompt)]
    response = model.invoke(messages)
    # Keep only the two most recent turns; replace the rest with the new summary
    delete_msgs = [RemoveMessage(id=m.id) for m in state["messages"][:-2]]
    return {"summary": response.content, "messages": delete_msgs}
```

### Long-Term Memory Strategy

- **Choose memory type(s):** semantic (facts), episodic (actions), procedural (instructions).
- **In the hot path:** immediate availability; increases latency/complexity.
- **In the background:** decouples latency; requires scheduling triggers (time-based, event-based, or manual).
- Use database-backed stores to save/recall LTM in custom namespaces.

### Checklist

- **[MANDATORY]** Compile with a database checkpointer (Redis in this stack). Include `thread_id` in every invoke config. Omitting either is a blocking G2 finding unless `AGENT_CHECKPOINTER_ENABLED=false` is explicitly set in settings (see "Mandatory Graph Compilation Rules" above).
- Manage STM with trim / delete / summarize to stay within context.
- Decide LTM write timing (hot path vs background) explicitly.
- Implement serialization for custom state objects.
- Use replay and history APIs to debug and reproduce issues.

### Best Practices / Anti-Patterns

| Best Practice | Anti-Pattern |
|---|---|
| Apply trimming before every LLM call if your use cases are likely to generate long content. | Sending the entire transcript until the model errors. |
| Use `add_messages` reducer so deletes/summaries update correctly by ID. | Omitting a reducer and overwriting messages on every update. |
| Replace early turns with a rolling summary, keep only most recent few turns verbatim. | Keeping a stale or unbounded summary that never refreshes. |
| Store full history in checkpoints; pass only the bounded window to the LLM. | Encoding long-term history directly into every prompt. |
| Provide `to_json`/`from_json` or keep state JSON-friendly. | Non-serializable state in checkpoints. |
| Use private channels; define explicit output schema. | Leaking internal/private data. |

## Integration Patterns for Agents

### Frontend and Agent Integration

Effective integration between the backend and frontend is crucial for seamless communication, performance, and scalability in agentic AI solutions. Depending on the application’s responsiveness, data volume, and interaction patterns, one of the following integration mechanisms can be adopted:

- Sync API (request/response)
- Real-time streaming (WebSocket / SSE)
- Async messaging (Pub/Sub)

#### Sync API Based Integration

A request–response mechanism that enables synchronous communication between the frontend and backend. The frontend sends a request (e.g., user prompt, configuration, or command) and waits for a structured response.

**When to Use:**

- When synchronous interaction is required.
- For predictable and stateless operations.
- When frontend responsiveness depends on immediate backend responses.

**Guidelines:**

- Use FastAPI as the preferred framework for implementing backend APIs, given its high performance, and seamless integration with Python-based agent frameworks.
- Secure APIs using Microsoft Entra ID authentication and manage access control via Azure API Management (APIM).
- Standardize JSON request and response payloads to the extent possible.
- Implement rate limiting, caching, and retries for reliability.
- Document endpoints and expected payloads clearly to ensure consistent frontend integration.
- For detailed guidelines on API development refer: 03_API_Guidelines.docx
#### Real-time Streaming (WebSocket / SSE)

Provides real-time, bidirectional communication (e.g., token streaming, live tool progress, HITL prompts).

**When to Use:**

- Chat/co-pilot UIs that benefit from partial results and step-by-step updates.
- Interactive approval flows (pause/resume) and collaborative sessions.

**Guidelines:**

- Use Azure Web PubSub for managed WebSocket at scale; negotiate client access via your Entra-protected API.
- Authorize users to specific conversations/threads; always pass a thread_id to bind the socket to the correct LangGraph thread.
- Keep messages small and typed (e.g., { type, step, delta, cost_so_far, traceparent }).
- Handle reconnect with resume (client resubscribes to the same thread_id).
- Never send secrets or PII over the socket; validate message schemas server-side.
#### Async Messaging

An asynchronous communication model where the frontend publishes events to a queue or topic, and backend services or agents subscribe and process them independently. Ideal for distributed or long-running workflows.

**When to Use:**

- For long-running or asynchronous agent tasks.
- When multiple backend agents or services need to process the same events.
- To enable scalable, distributed workflows with loose coupling.

**Guidelines:**

- Use Web PubSub for real-time frontend updates.
- For durable event ingestion, use Event Hubs for backend-driven, asynchronous workflows where multiple agents or services need to consume events.
- Assign session or correlation IDs to map frontend requests to backend responses.
- Implement retry logic and monitoring for reliability.
- Use Langfuse for end-to-end event tracing and performance monitoring.
- Prefer this model when designing for asynchronous, multi-agent orchestration.
### Model Context Protocol (MCP)

The Model Context Protocol (MCP) is an open, universal standard that enables AI agents to securely and dynamically interact with external tools and data sources in real time. By providing a unified, two-way interface between AI systems (clients) and data or service endpoints (servers), MCP simplifies integration much like HTTP - allowing applications to access, exchange, and utilize information beyond their original training data through a single, standardized protocol.

Each MCP server declares its functionalities in three categories:

- **Resources:** Static or queryable datasets (e.g., files, emails, documents).
- **Tools:** Invokable functions or APIs (e.g., "create task", "fetch database row").
- **Prompts:** Context-aware text templates (e.g., “summarize this report”).

The key participants in the MCP architecture are:

- **MCP Host:** The AI application that coordinates and manages one or multiple MCP clients.
- **MCP Client:** A component that maintains a connection to an MCP server and obtains context from an MCP server for the MCP host to use.
- **MCP Server:** Lightweight applications that expose specific capabilities (APIs, databases, files, etc.).
- **Data Sources:** Various backend systems, including local storage, cloud databases, and external APIs.
#### Transport Layer

The transport layer facilitates communication between clients and servers, supporting several mechanisms:

**Stdio Transport:**

- Utilizes standard input/output for communication.
- Best suited for local processes.

**HTTP with SSE Transport:**

- Employs Server-Sent Events for server-to-client messages.
- Uses HTTP POST for client-to-server messages.

To integrate agents with data sources using Model Context Protocol (MCP), follow these steps:

#### 1. Understand MCP Basics

MCP enables agents to interact with external tools and data sources by maintaining context across workflows. It supports:

- **Ephemeral Context:** Temporary, for single interactions.
- **Session Context:** Persistent across multi-step workflows.

#### 2. Set Up MCP Server

Deploy an MCP server using platforms like Azure Functions or other cloud services.
- Configure the server to connect with your desired data sources (e.g., databases, APIs, or file systems).

#### 3. Connect Agent to MCP Server

Use an SDK or library (e.g., Python) to integrate your agent with the MCP server.

#### 4. Query and Process Data

Use the MCP client to send queries or commands to the connected data source.

#### 5. Maintain Context

Use session-level context to ensure continuity across workflows.

#### 6. Test and Optimize

Test the integration thoroughly to ensure smooth data flow.
- Optimize the MCP server configuration for performance and security.
#### Secure MCP Server and API Access

To secure MCP (Model Context Protocol) server and API access, you need a defense-in-depth strategy that includes strong authentication, fine-grained authorization, rigorous input validation, network segmentation, and continuous monitoring.

**MCP Server and API Access Best Practices:**

**Strong Authentication and Authorization:**

- **Use OAuth 2.1 / OpenID Connect (OIDC):** Implement robust, token-based authentication using enterprise identity providers (like Microsoft Entra ID, Okta, Auth0).
- **Avoid Static Credentials:** Do not use static API keys or long-lived tokens in production, as they are difficult to rotate and audit. Instead, use short-lived JWTs (JSON Web Tokens) with secure refresh mechanisms.
- **Enforce Least Privilege:** Apply the principle of least privilege through Role-Based Access Control (RBAC) or Attribute-Based Access Control (ABAC). Ensure that agents and users can only access the minimum data and tools necessary for their tasks.
- **Validate Tokens Rigorously:** The MCP server must validate every incoming token, checking the signature, expiration time, and audience claim (aud) to ensure it was intended for that specific server and is untampered.
- **Implement Mutual TLS (mTLS):** For service-to-service communication, use mTLS to authenticate both the client and the server, providing defense against man-in-the-middle attacks.

**Network and Deployment Security:**

- **Deploy in Isolated Environments:** Run MCP servers in segmented network zones (VPCs, containers, or namespaces) with strict firewall rules to limit lateral movement in case of a breach.
- **Use an API Gateway/Proxy:** Centralize security enforcement with an API or AI gateway. The gateway can handle authentication, rate limiting, request inspection, and routing, preventing malicious traffic from reaching backend servers.
- **Enforce HTTPS/TLS:** Ensure all communications use strong encryption (TLS 1.2+) to protect data in transit from interception.
- **Secure Secret Management:** Never embed credentials in source code or container images. Use a secure secrets manager (like Azure Key Vault or Google Secret Manager) to store API keys and other sensitive data at runtime.

**Data and Runtime Protection:**

- **Rigorous Input Validation:** Validate all incoming requests against a defined schema. Sanitize data before execution to prevent prompt injection, SQL injection, and other command exploits.
  - *Review counterpart:* this is the **design-time** control; the **review-time** checks live in the `sdlc-review-security` skill — section **C** (OWASP Top 10 for LLM Applications 2025, `LLM01`–`LLM10`: prompt injection, sensitive-information disclosure, supply chain, poisoning, improper output handling, excessive agency, system-prompt leakage, vector/embedding weaknesses, misinformation, unbounded consumption) and section **D** (OWASP Top 10 for Agentic Applications, `ASI01`–`ASI10`: goal hijack, tool misuse, identity & privilege abuse, agentic supply chain, unexpected code execution, memory poisoning, inter-agent communication, cascading failures, human-agent trust, rogue agents). Run that skill on any change touching an LLM, tool-calling, MCP, RAG or multi-agent path.
- **Sandbox Execution:** Run high-risk or untrusted tool executions within isolated sandboxes or containers to limit the blast radius of a potential exploit.
- **Continuous Monitoring and Auditing:** Implement comprehensive, structured logging of all tool invocations, authentication attempts, and data access patterns. Feed these logs into a SIEM (Security Information and Event Management) system for real-time anomaly detection and incident response.
- **Regular Security Testing:** Conduct regular security audits, penetration testing, and vulnerability scanning, including AI-specific threat modeling and red-teaming exercises, to proactively identify and mitigate risks.
By applying these layered security controls, you can significantly enhance the security posture of your MCP server and API access, transforming security from an afterthought into a foundational part of your operations.

#### Foundry Agents as MCP Server

Azure AI Foundry Agents can be deployed as fully featured MCP servers, allowing for seamless interoperability with other agents, cloud vendors, and even MCP-compliant clients—such as Claude Desktop or GitHub Copilot.
By providing an MCP-standard endpoint around the Azure AI Foundry Agent runtimes, each agent’s capabilities—such as model selection, Bing-powered grounding, Azure AI Search, and custom tools—are exposed via JSON-RPC. This enables Azure AI Foundry Agents to be easily discovered and integrated into multi-agent workflows.
As a result, your agents become dynamic, on-demand service providers within the broader MCP ecosystem.

**Steps:**

1. **Deploy the Baseline MCP Server.**
2. **Create Azure AI Foundry Agents.**
3. **Integrate Agents into Azure Functions:** To make your Foundry Agents available as MCP tools, update the Azure Function App by extending the mcpToolTrigger handlers to call agents through the Foundry Agent Service using the Foundry Agent SDK. Once integrated, each Foundry Agent functions as an MCP-compatible tool, able to respond to client requests through the MCP server.
4. **Expose as MCP Endpoint:** Leverage the existing baseline Bicep infrastructure scripts to deploy your updated Azure Function code. Make sure each `mcptooltrigger` is properly registered and exposed through the existing MCP server, which is surfaced via Azure Functions and API Management. This enables your Azure AI Foundry Agents to be discoverable and callable by any MCP-compliant client.
5. **Invoke via MCP-Compatible Clients.**

#### RAG Implementation Using MCP

**Steps:**

1. Ingest the data in Milvus.
2. Convert the hybrid search function as a tool (MCP Server).
3. Expose the server using SSE.
4. Add the URL in the AI Refinery YAML file under the MCP pre-built agent (MCP Client).
### Agent-to-Agent Communication

Agent-to-Agent Communication allows multiple agents, whether operating within the same framework or across different environments, to collaborate and share information efficiently. By leveraging standardized APIs and shared schemas, agents can exchange data, trigger one another’s workflows, and coordinate actions without manual intervention. This communication is essential for building scalable, modular AI solutions where task delegation and knowledge sharing are required. Properly architected agent-to-agent interactions ensure extensibility and maintainability as your system evolves.

We categorize Agent-to-Agent communication in the following 3 categories:

1. **Intra-framework communication within a multi-agent system:** Agents developed and orchestrated within a single Agentic Development Framework (e.g., LangGraph).
2. **Inter-container communication using the same framework:** Agents built with the same agentic framework but deployed in separate runtime containers or environments.
3. **Cross-framework communication:** Agents developed using different agentic frameworks, requiring interoperability mechanisms.

#### Intra-Framework Communication

**Conceptual Overview:** LangGraph models agent workflows as graphs of State → Nodes → Edges. Communication is mediated by a graph state (single or multiple schemas). The most common shared channel is a messages list; nodes read the current snapshot and return state updates (do not mutate in place). Edges control routing—either declaratively (conditional edges) or inside nodes (Command). 
Use one shared schema when agents can collaborate on the same channels; introduce private channels and distinct input/output schemas when intermediate details shouldn’t leak to graph I/O or other agents.

#### Recommended Design Patterns

**Shared message channel with reducers:** Use a messages channel with the add_messages reducer so message history appends safely.

```python
from typing import Annotated, TypedDict
from langgraph.graph.message import add_messages
from langchain_core.messages import AnyMessage, AIMessage
class State(TypedDict):
    messages: Annotated[list[AnyMessage], add_messages]
def speak(state: State):
    return {"messages": [AIMessage("Ready.")]}
```

**Private state channels & multiple schemas:** Keep intermediate data private between nodes while exposing only public keys in I/O.

- Nodes may write to any channel declared in the graph’s state union.
- Nodes may declare additional channels if their schema is defined.

```python
from typing_extensions import TypedDict
from langgraph.graph import StateGraph
class OverallState(TypedDict):
    a: str
class PrivateState(TypedDict):
    token: str
def node_1(state: OverallState) -> PrivateState:
    return {"token": "secret"}
def node_2(state: PrivateState) -> OverallState:
    return {"a": "updated"}
g = StateGraph(OverallState).add_sequence([node_1, node_2]).compile()
```

**Dynamic fan-out with Send:** When producing a variable number of parallel tasks (e.g., map-reduce), return `Send` from a conditional edge.

```python
from langgraph.graph import Send
def fan_out(state):
    return [Send("process_item", {"item": x}) for x in state["items"]]
```

**In-node routing with Command:** Use `Command` when a node must both update state and choose the next node (e.g., agent handoffs).

```python
from typing import Literal
from langgraph.graph import Command
def triage(state) -> Command[Literal["specialist_a", "specialist_b"]]:
    if state["case"] == "a":
        return Command(update={"handoff": "A"}, goto="specialist_a")
    return Command(update={"handoff": "B"}, goto="specialist_b")
```

- Prefer conditional edges when only routing is needed.
- Use `Command.PARENT` to jump from a subgraph to a node in the parent graph.

```python
def from_subgraph(state) -> Command[Literal["review_gate"]]:
return Command(update={"stage": "ready"}, goto="review_gate", graph=Command.PARENT)
```

#### Human-in-the-Loop (HITL) with Interrupts

 Pause before critical steps and resume with user input. Requires a checkpointer and a thread id. Redis-backed checkpointer is our preferred approached for checkpointing.

Always provide a `thread_id` when invoking.

```python
from langgraph.graph import StateGraph, Command
from langgraph.checkpoint.redis import RedisSaver
from langgraph.threading import interrupt   # import is required
REDIS_URL = "rediss://:<>"
with RedisSaver.from_conn_string(REDIS_URL) as checkpointer:
    checkpointer.setup()
    graph = StateGraph(...).compile(checkpointer=checkpointer)
def gated_action(state):
    user_ok = interrupt({"preview": state["plan"]})
    return {"approved": bool(user_ok)}
graph.invoke(
    Command(resume=True),
    config={"configurable": {"thread_id": "t1"}}
)
```

`RedisSaver` import and .from_conn_string(...) come from the langgraph-checkpoint-redis package.

#### Implementation Examples

**Multi-agent handoff via shared messages:**

```python
from langgraph.graph.message import add_messages
from langchain_core.messages import AnyMessage, ToolMessage
from typing import Annotated, TypedDict, Literal
from langgraph.graph import StateGraph, Command
class State(TypedDict):
    messages: Annotated[list[AnyMessage], add_messages]
    route: str
def supervisor(state: State) -> Command[Literal["researcher", "executor"]]:
    route = "researcher" if "search" in state["messages"][-1].content else "executor"
    return Command(update={"route": route}, goto=route)
def researcher(state: State):
    return {"messages": [ToolMessage("research_done")]}
def executor(state: State):
    return {"messages": [ToolMessage("exec_done")]}
g = (StateGraph(State)
     .add_node("supervisor", supervisor)
     .add_node("researcher", researcher)
     .add_node("executor", executor)
     .add_edge("supervisor", "researcher")
     .add_edge("supervisor", "executor")
     .set_entry_point("supervisor")
     .compile())
```

#### Best Practices Checklist

- Define a single shared messages channel using `add_messages`.
- Prefer private channels for intermediate data not needed in I/O schemas.
- Use `Command` for state-updating handoffs; conditional edges for pure routing.
- For dynamic parallelism, return `Send` from a conditional edge.
- Use distinct input/output schemas to filter graph I/O.
- For HITL, checkpoint + thread IDs, place side-effects after resume.

#### Common Pitfalls and Tips to Avoid Them

| Pitfall | Tips to Avoid |
|---|---|
| Overwriting message history | Always use `add_messages` reducer for messages. |
| Leaking internal details in outputs | Use private channels and distinct output schemas. |
| Duplicate external calls after resume | Place side-effects after interrupt; or in a separate node. |
| Complex routing spread across edges and nodes | Centralize handoff logic with `Command` when state updates + routing must co-occur. |

#### Cross-Framework Agent Communication (A2A)

The A2A (Agent2Agent) protocol is an open protocol (started by Google) that enables AI agents, possibly built on different frameworks, to discover, communicate, and collaborate with each other—while preserving each agent’s internal logic as “black box” or “opaque.”
**Core Concepts & Terminology:**

| Term | Definition / Role |
|---|---|
| **AgentCard** | A JSON metadata descriptor that advertises an agent’s capabilities, skills, endpoint URLs, authentication requirements, etc. Other agents use it for discovery. |
| **AgentExecutor** | The logic driver inside the server side of the agent: takes incoming A2A requests/tasks and orchestrates handling, including interacting with LLMs, memory, tools. |
| **Client / Server roles** | In A2A, an A2A Client (orchestrator) initiates tasks and messages; A2A Servers are remote agents that accept tasks and respond. |
| **Task / Message / Part / Artifact** | Standardized objects in the protocol: a Task represents a job lifecycle, a Message carries content, a Part is a piece of content (text, JSON, file), and an Artifact is a result or output. |
| **Opaque Agent** | The concept that agents do not expose internal memory, logic, or tool implementation; only what is declared via AgentCard and messaging. |

**Integration Pattern and Workflow:**

**High-level architecture:**

1. **Discovery / Registration:** Agents publish their AgentCard (often via a well-known endpoint, e.g. `/.well-known/agent.json`) so clients can discover their capabilities and how to call them.
2. **Task / Request Initiation:** The client agent constructs a Task request, including the initial Message(s) payload, and routes it to an appropriate remote agent.
3. **Execution & Message Exchange:** The remote agent receives messages, acts on them (via its AgentExecutor logic, possibly invoking tools or models), and streams or returns responses. Communication may be synchronous, asynchronous, or streaming.
4. **Artifacts & Results:** The remote agent may emit Artifacts (structured results) back to the client. The client may aggregate outputs from multiple agents.
5. **Security, Authentication & Authorization:** Communication should be secured (HTTPS / TLS). AgentCard may declare what authentication mechanisms (API key, OAuth, etc.) must be used.

**Example flow (simplified):** Consider a CurrencyExchangeAgent that can fetch exchange rates.

1. Define AgentCard (advertising a `get_exchange_rate` capability).
2. Client constructs a Task: “Get USD → EUR exchange rate.”
3. Client sends Task to the remote agent via HTTP/JSON.
4. AgentExecutor receives the Task, invokes LLM (or tool) internally.
5. Agent returns a response message or Artifact with the rate.
6. Client receives the result and integrates into its workflow.

**Best Practices & Patterns:**

- Version your AgentCard / capabilities — evolving agents should maintain backward compatibility.
- Timeouts & retries — client side should guard against slow/unavailable agents.
- Streaming / partial results — support progress events or chunked responses for user responsiveness.
- Security first — always enforce TLS, validate signatures, limit access to allowed agents.
- Observability — trace calls, log message flow, track task states for debugging.
- Fallback & error paths — define what happens if a remote agent fails or returns error.

## Agent Monitoring, Logging and Observability

Langfuse shall be the standardized platform for Monitoring, Logging, and Observability across all AI Agents. It provides purpose-built capabilities for Gen AI applications to capture, analyze, and visualize agent performance, decision-making patterns, and user interactions in real-time. These practices ensure traceability, accountability, and continuous optimization of agent behavior and system performance.

### Integration and Coverage

- Integrate Langfuse at both the agent and orchestration levels to capture telemetry across all workflows and interactions.
- Ensure that all API calls, model invocations, and intermediate reasoning steps are instrumented with Langfuse hooks.
- Utilize Langfuse SDKs or middleware connectors to automatically log structured events and traces.

### Metrics Tracking

Continuously monitor key metrics such as:

- **Latency:** End-to-end response times for each agent and sub-component.
- **Error Rates:** Frequency and nature of execution or response errors.
- **Token Usage:** Input/output token counts for cost and efficiency tracking.
- **Decision Traces:** Model reasoning paths and action selection decisions.

- Define thresholds for acceptable performance and configure automated alerts for deviations or anomalies if required.

### Logging Standards

- Adopt a standardized logging schema to maintain consistency across agents.
- Classify logs by severity levels — DEBUG, INFO, WARN, ERROR, CRITICAL — and ensure configurable verbosity based on environment (dev, test, prod).
- Avoid logging sensitive or personally identifiable information unless mandated by compliance, and apply masking or anonymization as needed.
- Use meaningful and structured labels for traces and spans to clearly indicate the associated function, logic, or method for easier debugging and analysis.
- Include session IDs and user IDs in every trace and log entry to maintain end-to-end traceability across components.

### Tracing and Distributed Observability

- Use Langfuse’s built-in tracing to track requests and responses across multiple agents, microservices, and workflows.
- Ensure trace IDs are propagated across asynchronous operations and service boundaries for end-to-end visibility.
- Visualize trace hierarchies to detect performance bottlenecks, redundant calls, or circular dependencies.

### Retention, Archival, and Compliance

- Define log and trace retention policies based on operational and use case requirements (e.g., 30, 90, or 180 days).
- Implement automated archiving mechanisms to move aged logs to cold storage (e.g., Blob Storage) for long-term retention.
- Periodically review storage usage and retention configurations to ensure compliance and cost optimization.

### Hosting and Deployment Considerations

- Langfuse shall be self-hosted in a cloud environment to ensure complete control over data, security, and access.
- Langfuse shall be self-hosted on an Azure Virtual Machine (VM), integrated with Microsoft Entra ID for authentication and Azure PostgreSQL and Blob Storage for data persistence and archival.

### Prompt Management with Langfuse

Langfuse shall also be used to manage and version prompts for all AI agents, ensuring consistency, traceability, and reuse across workflows.

- Store all prompt templates in Langfuse, including input formatting, instructions, and system messages.
- Version prompts to track changes over time and maintain rollback capability.
- Associate prompts with specific agents, workflows, or use cases to ensure clear ownership.

### Langfuse Do’s and Don’ts

| Do | Don’t |
|---|---|
| Integrate Langfuse across all agents and workflows | Hardcode prompts or logs in agent code |
| Use structured logging with standard severity levels | Ignore performance anomalies (latency, errors) |
| Monitor key metrics: latency, error rates, token usage, decision traces | Overwrite prompts or logs without versioning |
| Trace requests across multi-agent workflows | Expose sensitive or PII data in logs or prompts |
| Version and centrally manage prompts | Bypass access controls or RBAC |
| Enforce RBAC and secure access to telemetry and logs | Skip tracing in multi-agent workflows |
| Use asynchronous logging to avoid user-facing latency | Ignore retention and archival policies |
| Ensure you have a proper error handling mechanism when Langfuse server is not reachable (e.g., have a backup/default prompt in the application) | Log synchronously in high-latency operations |

### Content Externalization — What Lives Where

Not everything is an LLM prompt, and not everything belongs in `.env`. Agent systems produce multiple content types — each has a correct home. Hardcoding any of them in node implementations creates maintenance debt, blocks environment-specific customization, and prevents non-developer stakeholders from reviewing or updating content.

**Content placement matrix (extends `agent.md §5`):**

| Content type | Where it lives | Loaded via | Why not inline? |
|---|---|---|---|
| **Secrets, API keys, connection strings, certificates** | **Secrets vault** (Azure Key Vault / AWS Secrets Manager / HashiCorp Vault) | Vault SDK or managed identity at runtime | Security, rotation, audit trail, zero trust — see `patterns/security.md` |
| **Non-secret config (base URLs, feature flags, timeouts)** | `.env` / settings (`pydantic-settings`) | Environment variables | Env portability |
| **LLM system/user prompts** | **LangFuse** (primary) + repo YAML fallback in `config/agents/` | LangFuse SDK with YAML fallback loader | Versioning, A/B testing, non-dev editing |
| **Deterministic workflow copy** (status checks, troubleshooting steps, procedure templates, evidence labels, side-Q&A text) | **Repo config YAML** (e.g. `config/agents/*.yaml`) | Shared content loader | Reviewable by domain experts, testable, no code deploy to change wording |
| **Mock / CI LLM fixtures** (canned responses, ranker stubs) | `tests/fixtures/` or `config/agents/test/` | Test setup / fixture loader | Keeps tests deterministic without coupling to prod prompts |
| **Operator UI labels** | Frontend i18n (see ADR-0015) | i18n framework | Localization, consistency |
| **Behaviour / ACs** | Specs (`specs/*.md`) | Spec-driven SDLC | Single source of truth |

**The rule:** user-facing or workflow-template strings must not live in node implementations — load them from config with a documented path override (`AGENT_CONTENT_DIR` or project equivalent in `agent.md §12.4`).

**LangFuse fallback pattern:**
```python
# Correct — LangFuse with repo YAML fallback
prompt = langfuse.get_prompt("agent-name/step-name", fallback=content_loader.get("agent-name/step-name"))

# Wrong — inline in the node
prompt = "You are an expert analyst. Review the following evidence and confirm..."
```

**Workflow template pattern:**
```python
# Correct — loaded from config/agents/my-agent/procedures.yaml
procedure_steps = content_loader.get("my-agent/verification-steps")

# Wrong — hardcoded in the node
procedure_steps = [
    "Step 1: Confirm the HMI error code matches the diagnostic report",
    "Step 2: Verify the calibration date is within 30 days",
]
```

**When the boundary is ambiguous:** if a string is structural (log message, internal state label, error code) it can stay in code. If a human (operator, reviewer, end user) will ever read it, it goes in config. When in doubt, externalize — moving a string from config back to code is trivial; discovering hardcoded content in production is not.

## Error and Exception Handling

**Conceptual Overview:** LangGraph executes nodes in supersteps. Parallel branches within a superstep are transactional: if any branch raises, no state updates from that superstep apply. With a checkpointer, prior successful supersteps are persisted and won’t re-execute on resume. Control runaway execution using a recursion limit (raises GraphRecursionError). Errors can be handled inside nodes (Python try/except), with retry policies for failing branches, and with configurable tool error handling via `ToolNode`.

### Recommended Design Patterns

**Contain errors within nodes:** Catch expected exceptions locally; annotate state for downstream handling or re-raise to activate retries.

```python
def flaky_call(state):
    try:
        # risky operation
        return {"result": "ok"}
    except Exception as e:
        return {"error": f"{type(e).__name__}"}
```

**Retry policy:** Configure a retry policy so only failing branches of a superstep are retried. Use local try/except for custom logic and fallback routing; rely on the policy for transient failures.

**Guard against infinite loops:** Set recursion_limit when invoking or via .with_config(...). Handle `GraphRecursionError`.

```python
from langgraph.errors import GraphRecursionError
try:
    graph.invoke(inputs, config={"recursion_limit": 3})
except GraphRecursionError:
    # log and surface a user-friendly error
    pass
```

**Tool execution errors (`ToolNode`):** 
ToolNode converts tool exceptions into ToolMessage error results by default. You can disable or customize.

```python
from langgraph.prebuilt import ToolNode
# Default: handled as error ToolMessages
tool_node = ToolNode([multiply])
# Disable handling (propagate exceptions)
tool_node = ToolNode([multiply], handle_tool_errors=False)
```

Prebuilt agents (`create_react_agent`) use `ToolNode` internally; pass a configured `ToolNode` to customize behavior.

### Best Practices Checklist

- Localize expected errors with try/except; annotate state or route to recovery.
- Enable a retry policy for transient failures; let only failing branches retry.
- **[MANDATORY]** Set `recursion_limit` via config on EVERY graph invoke — from settings, not hardcoded. Omitting it is a blocking G2 finding (see "Mandatory Graph Compilation Rules" above).
- Choose `ToolNode` handling mode:
    - Default (return error messages)
    - Custom message
    - Propagate (`handle_tool_errors=False`) when your code manages exceptions.
- Define a standard error contract in state (error, status) and a recovery path.
- Use checkpoints to avoid re-doing successful work after failures.

## Agent Deployment

The information here compares various deployment options for agentic frameworks, focusing on Docker, Azure Kubernetes Service (AKS), Azure Container Apps (ACA), Azure Functions, Azure App Service, Serverless (AWS Lambda, Azure Logic Apps), and On-Premises setups. It evaluates each option based on ease of deployment, scalability, integration, and suitability for different agentic workloads.
### Deployment Options & Key Insights

#### Docker Container

- **Frameworks/Platforms:** Docker, Podman, or Docker Compose.
- **Strengths:** Easiest to build, replicate, and share agentic environments. Works well for isolated testing, small deployments. Integrates with orchestration tools like AKS, ECS, or Kubernetes. Enables dependency pinning for complex agent stacks (LangGraph + Redis + Vector DB).
- **Limitations:** Doesn’t auto-scale by itself. Manual restart & monitoring unless integrated with orchestration. Need extra config for persistent memory (e.g., volumes for vector DB or cache).
- **Framework Supported:** AutoGen, LangChain, LangGraph, CrewAI.

#### Azure Kubernetes Service (AKS)

- **Frameworks/Platforms:** Kubernetes + Azure ML / Azure Container Apps / Helm Charts.
- **Strengths:** Enterprise-grade scaling and auto-healing. Supports distributed agents and multi-container microservices. Integrates well with Azure Key Vault, ACR, Application Gateway. Perfect for production deployments with multiple agent microservices (memory, reasoning, orchestration).
- **Limitations:** Setup complexity: needs DevOps pipeline, manifests, Helm, ingress config. Cost overhead for small-scale setups. Debugging agent coordination harder in multi-pod distributed systems.
- **Framework Supported:** LangChain, LangGraph, AutoGen, CrewAI, Semantic Kernel, SuperAGI.

#### Azure Container Apps (ACA)

- **Frameworks/Platforms:** ACA.
- **Strengths:** Serverless container orchestration (no manual scaling). Easy integration with Event Grid, Logic Apps, Cosmos DB. Simpler alternative to AKS for mid-scale workloads. Built-in scaling on HTTP or memory metrics.
- **Limitations:** Limited for complex agent graphs or shared state memory. Less control over network and internal service topology. Not ideal for long-running loops (some timeout constraints).
- **Framework Supported:** LangChain.

#### Azure Functions (HTTP Triggered Agents)

- **Frameworks/Platforms:** Azure Functions + FastAPI/Starlette backend.
- **Strengths:** Ideal for stateless, lightweight, event-driven agent actions (e.g., reasoning per request). Integrates with queues for asynchronous workflows. Great for low-latency inference or lightweight agent components (e.g., planner or summarizer).
- **Limitations:** Stateless makes it harder to persist memory or context between calls. Cold-start latency if not kept warm. Difficult for multi-step autonomous reasoning loops.
**When to use:**

- **Single-step or short-lived reasoning tasks:** Azure Functions are ideal when the agent performs a single reasoning step per request ((e.g., classify, summarize, generate a plan, validate input)) and doesn't require persistent memory, enabling fast, efficient execution.
- **Event-driven agent actions:** Best suited for stateless, event-driven workflows triggered by HTTP requests, queue messages, or timers.
- **Micro-agents inside a larger agentic architecture:** Ideal for lightweight sub-agents—like planners, summarizers, extractors, or policy checkers—that don't require multi-step reasoning.
- **High-scale, bursty workloads:** Ideal for bursty, high-scale workloads, as Azure Functions auto-scale to handle sudden traffic spikes without manual provisioning.
- **Asynchronous background tasks:** Well-suited for asynchronous, scheduled, or batched tasks using Durable Functions and queues.
- **Cost efficiency for infrequent workloads:** If your agent functions are called occasionally, Functions' pay-per-use model is cheaper than running a continuously active service.

**Avoid Azure Functions when your agent requires:**

- Persistent memory across steps
- Autonomous, multi-step reasoning loops
- Complex agent state management
- Real-time streaming or interactive conversation sessions
- Long-running tasks (>5–10 mins)

- **Framework Supported:** LangChain, Autogen.

#### Azure App Service / Flask / FastAPI

- **Frameworks/Platforms:** FastAPI, Starlette, Flask.
- **Strengths:** Good middle ground for deploying REST-based agent endpoints. Simple to monitor & scale moderately. Useful for UI + agent orchestration layers. Integrates easily with Azure Monitor & Application Insights.
- **Limitations:** Manual scaling setup. Limited concurrency unless async is properly handled. Need external cache/memory (Redis, CosmosDB) for context persistence.
- **Framework Supported:** LangChain, CrewAI.

## Agent Inventory and Cataloging

The main purpose of the Agent Inventory is to maintain a centralized, searchable inventory of all agents, prompts, and tools to enable discovery, reuse, and collaboration across teams.
### Inventory Structure

#### 1. Agent Inventory

A registry of all available agents with their capabilities, versions, and usage information.
**Required Fields:**

- **Agent ID:** Unique identifier (e.g., "research-agent")
- **Version:** Semantic version (e.g., "1.2.3")
- **Name:** Human-readable name
- **Description:** What the agent does
- **Classification:** Utility / Super / Orchestrator
- **Capabilities:** List of what the agent can do
- **Required Tools:** List of tool IDs this agent needs
- **State Schema:** Description of state structure
- **Graph Structure:** High-level description of nodes and edges
- **Compatible Prompts:** List of prompt IDs that work with this agent
- **Owner:** Team/person responsible
- **Repository:** Link to code repository
- **Documentation:** Link to detailed docs
- **Last Updated:** Timestamp
- **Status:** Active / Deprecated / Experimental

#### 2. Prompt Inventory

A catalog of all available prompts with their domains and compatibility.

**Required Fields:**

- **Prompt ID:** Unique identifier
- **Version:** Semantic version
- **Agent ID:** Which agent this prompt is for
- **Domain:** Domain/use case (e.g., "legal", "medical")
- **System Prompt:** The actual prompt text
- **Description:** What this prompt specializes in
- **Owner:** Team/person responsible
- **Compatible Agent Versions:** Which agent versions support this prompt
- **Performance Metrics:** Links to evaluation results
- **Last Updated:** Timestamp
- **Status:** Active / Deprecated / Experimental

#### 3. Tool Inventory

A registry of available tools that can be used by agents.

**Required Fields:**

- **Tool ID:** Unique identifier
- **Name:** Human-readable name
- **Description:** What the tool does
- **Input Schema:** JSON schema for inputs
- **Output Schema:** JSON schema for outputs
- **Dependencies:** External services or APIs required
- **Owner:** Team/person responsible
- **Repository:** Link to code
- **Documentation:** Link to docs
- **Status:** Active / Deprecated

### Maintenance Process

#### 1. Registration

When creating a new agent/prompt/tool:

- Add entry to inventory
- Include all required fields
- Link to documentation
- Set initial status to "Experimental"

#### 2. Promotion

After testing and validation:

- Update status to "Active"
- Add performance metrics
- Update documentation

#### 3. Deprecation

When component is no longer recommended:

- Update status to "Deprecated"
- Add deprecation notice and migration path
- Set sunset date
- Keep in inventory for reference

## Prompt Management vs Agent Management

### A Critical Distinction for Reusability

Problem Statement
Too often, teams create new agents that are functionally identical except for their system prompts. This leads to code duplication, inconsistent behavior, and increased maintenance overhead. But here's the thing: the solution isn't just about reusing agents—it's about understanding when to reuse agents, when to reuse prompts, and when you actually need something new. Let's explore this more deeply.

- Code duplication and maintenance overhead
- Inconsistent behavior across similar agents
- Increased deployment complexity
- Difficulty in tracking and versioning agent capabilities
- Higher development and operational costs

### Proposed Solution: A Layered Approach to Reusability

The core principle: Both agents and prompts can be reusable components, but they serve different purposes and have different lifecycles. Understanding this distinction is key to building a maintainable, scalable agent ecosystem. We use a three-tier system: Agents (reusable code), Golden Prompts (reusable domain prompts), and Solution-Specific Prompts (customized configurations).
### Understanding the Layers: Agents, Golden Prompts, and Solution-Specific Prompts

Let's think about this in three layers, each serving a different purpose in the reusability spectrum.
#### Layer 1: Agents (Reusable Code Components)

What they are: Versioned code artifacts that define the graph structure, nodes, edges, and orchestration logic. They implement capabilities and tool integration.
Think of it as: The engine of a car. The engine (agent) provides the power and capabilities, but you can use it in different cars (solutions) with different configurations.
Versioned code artifact (e.g., v1.2.3)
Defines the graph structure, nodes, edges, and orchestration logic
Implements the agent's capabilities and tool integration
Changes infrequently (only when adding new capabilities or fixing bugs)
Owned by the platform/architecture team
Deployed once, used by many solutions
#### Layer 2: Golden Prompts (Reusable Domain Prompts)

What they are: Well-crafted, domain-specific prompts that have been tested, optimized, and proven effective for specific contexts or tool combinations. These are the "best practices" prompts for a domain.
Think of it as: A well-designed interior package for a car. The "luxury package" (Golden prompt) can be used in different car models (agents) within the same category (domain), providing consistent, high-quality experience.
Versioned prompt template (e.g., golden-legal-research-v2.1.0)
Domain-specific but reusable across solutions in that domain
Optimized and tested for specific contexts or tool combinations
Can be used with multiple compatible agents
Changes based on domain evolution, new best practices, or tool updates
Owned by domain experts or the platform team
Multiple solutions can use the same Golden prompt
Examples of Golden Prompts:
golden-manufacturing-quality-v1: Optimized for manufacturing quality control with specific tools (quality databases, defect analyzers, sensor data processors)
golden-capital-project-planning-v1: Optimized for capital project planning with specific tools (project management systems, cost estimators, schedule analyzers)
golden-production-optimization-v1: Optimized for production line optimization with specific tools (MES systems, performance analyzers, maintenance schedulers)
golden-asset-maintenance-v1: Optimized for industrial asset maintenance with specific tools (CMMS systems, condition monitoring, predictive maintenance analyzers)
#### Layer 3: Solution-Specific Prompts (Configuration Prompts)

What they are: Prompts tailored for a specific solution, use case, or deployment. These might be variations of Golden prompts or completely custom prompts for unique requirements.
Think of it as: Custom modifications to the car interior. While you might start with the luxury package (Golden prompt), you add custom features (solution-specific customizations) for your specific needs.
Versioned prompt template (e.g., acme-corp-support-v1.0.0)
Tailored for specific solution requirements
May extend or customize a Golden prompt
Changes based on solution-specific requirements, user feedback, or A/B testing
Owned by the solution/domain team
Specific to one solution or a small set of related solutions
### The Reusability Spectrum

Now that we understand the three layers, let's think about reusability as a spectrum:
Fully Reusable (Agent Code) → Domain Reusable (Golden Prompts) → Solution Specific (Solution Prompts)
Agents sit at the top—they're the most reusable. A well-designed quality analysis agent can work across manufacturing, capital projects, and maintenance domains just by changing the prompt. Golden Prompts sit in the middle—they're reusable within a domain. A Golden manufacturing quality prompt can be used by multiple manufacturing plants, but probably won't work well for capital project planning. Solution-Specific Prompts sit at the bottom—they're tailored for specific needs. They might be based on a Golden prompt but customized for unique requirements (e.g., Plant A's specific quality standards or a refinery expansion project's compliance needs).
### When to Create What?

Let's break it down with a decision tree that considers all three layers.
#### Decision 1: Do you need a new agent?

Ask yourself:
Does an existing agent have the required capabilities (tools, graph structure, orchestration logic)?
If YES → You don't need a new agent. Move to Decision 2.
If NO → Can the required capabilities be added to an existing agent without breaking changes?
  If YES → Extend the existing agent (minor version bump). Move to Decision 2.
  If NO → Does the new agent require fundamentally different orchestration logic?
    If YES → Create a new agent type.
    If NO → Reconsider: maybe you need a new tool, not a new agent.
#### Decision 2: Do you need a new prompt?

Once you've identified (or created) the right agent, ask:
Is there a Golden prompt for your domain that works with this agent?
  If YES → Try the Golden prompt first. Does it meet your needs?
    If YES → Use the Golden prompt. You're done!
    If NO → Can you customize the Golden prompt slightly?
      If YES → Create a solution-specific prompt based on the Golden prompt.
      If NO → Create a new solution-specific prompt from scratch.
  If NO → Is your domain mature enough to warrant a Golden prompt?
    If YES → Create both a Golden prompt (for the domain) and your solution-specific prompt (based on it).
    If NO → Create a solution-specific prompt. Consider promoting it to a Golden prompt later if it proves valuable.
### Recommended Approach: The Three-Tier System

#### Tier 1: Agent Registry

Create a catalog of reusable agents with well-defined contracts. Each agent should have a clear contract interface, define required tools and capabilities, support configurable prompts, and be versioned independently.
# agents/registry.pyclass ResearchAgent(AgentContract):    agent_id = "research-agent"    version = "1.0.0"    description = "Generic research agent with tool calling capabilities"    required_tools = ["search", "summarize"]        def create_instance(self, system_prompt: str, tools: dict, config: dict):        # Agent implementation that accepts any compatible prompt        return create_react_agent(            model=config["model"],            tools=list(tools.values()),            system_message=system_prompt,  # Accepts any prompt            checkpointer=config.get("checkpointer")        )
#### Tier 2: Golden Prompt Library

Maintain a library of Golden prompts—domain-specific, optimized prompts that have been tested and proven effective. These should be domain-specific but reusable, well-documented with use cases and performance metrics, versioned independently from agents, and linked to compatible agent versions.
# prompts/golden/manufacturing_quality_v1.pyGOLDEN_MANUFACTURING_QUALITY_V1 = PromptVersion(    prompt_id="golden-manufacturing-quality-v1",    version="1.0.0",    agent_id="quality-analysis-agent",    domain="manufacturing",    system_prompt='You are an expert manufacturing quality control assistant specializing in production line quality analysis.\n\nYour role is to help quality engineers and production managers: analyze defect patterns, identify root causes, recommend corrective actions, and optimize quality processes. Always prioritize safety, accuracy, and data-driven decision making. Use manufacturing standards (ISO, Six Sigma) and provide actionable recommendations.',    description="Golden prompt for manufacturing quality control - optimized and tested",    performance_metrics={"accuracy": 0.92, "actionability": 0.89, "user_satisfaction": 4.5/5.0},    compatible_tools=["quality_db_search", "defect_analyzer", "sensor_data_processor", "statistical_analyzer"],    created_by="manufacturing-domain-team",    status="Active")
#### Tier 3: Solution-Specific Prompt Registry

Maintain a registry of solution-specific prompts. These can be based on Golden prompts (extended or customized) or completely custom for unique requirements. They should be versioned and linked to both agents and Golden prompts.
# prompts/solutions/plant_a_quality_v1.pyPLANT_A_QUALITY_V1 = PromptVersion(    prompt_id="plant-a-quality-v1",    version="1.0.0",    agent_id="quality-analysis-agent",    based_on="golden-manufacturing-quality-v1",  # Extends Golden prompt    domain="manufacturing",    system_prompt='[Includes all content from golden-manufacturing-quality-v1]\n\nAdditional context for Plant A: Focus on automotive parts production (engines and transmissions), prioritize defects affecting safety-critical components, use Plant A specific quality standards (internal QMS v3.2), flag any issues related to supplier materials from Vendor X, Y, or Z.',    description="Plant A specific customization of Golden manufacturing quality prompt",    solution_id="plant-a-quality-platform",    created_by="plant-a-quality-team")
### The Factory Pattern: Bringing It All Together

The Agent Factory pattern becomes even more powerful with this three-tier approach. It can work with both Golden prompts and solution-specific prompts, trying solution-specific first and falling back to Golden prompts.
class AgentFactory:    def __init__(self, agent_registry, golden_prompt_registry, solution_prompt_registry, tool_registry):        self.agents = agent_registry        self.golden_prompts = golden_prompt_registry        self.solution_prompts = solution_prompt_registry        self.tools = tool_registry        def create_agent(self, agent_id: str, prompt_id: str, tool_ids: list[str], config: dict):        # Get prompt (try solution-specific first, fall back to Golden)        prompt = self.solution_prompts.get(prompt_id) or self.golden_prompts.get(prompt_id)        if not prompt:            raise ValueError(f"Prompt {prompt_id} not found")                # Verify compatibility and create instance        # ... (implementation details)# Usage: Use Golden prompt (domain reusable)quality_agent_1 = factory.create_agent(    agent_id="quality-analysis-agent",    prompt_id="golden-manufacturing-quality-v1",  # Golden prompt    tool_ids=["quality_db_search", "defect_analyzer", "sensor_data_processor"],    config={"model": model, "checkpointer": checkpointer})# Usage: Use solution-specific prompt (customized)quality_agent_2 = factory.create_agent(    agent_id="quality-analysis-agent",  # Same agent    prompt_id="plant-a-quality-v1",  # Solution-specific prompt    tool_ids=["quality_db_search", "defect_analyzer", "sensor_data_processor"],    config={"model": model, "checkpointer": checkpointer})# Usage: Same Golden prompt, different solutionquality_agent_3 = factory.create_agent(    agent_id="quality-analysis-agent",  # Same agent code    prompt_id="golden-manufacturing-quality-v1",  # Same Golden prompt    tool_ids=["quality_db_search", "defect_analyzer"],  # Different tool combination    config={"model": model, "checkpointer": checkpointer})
### Versioning Strategy

With this three-tier approach, versioning becomes more nuanced. Agents, Golden prompts, and solution prompts are all versioned independently using semantic versioning (MAJOR.MINOR.PATCH).
**Compatibility Matrix:**

Agent v1.2.3 is compatible with Golden prompts v1.x.x and v2.0.0+
Golden prompt v2.0.0 may require agent v1.2.0+ (new tool requirement)
Solution prompts are always based on a specific Golden prompt version
Maintain clear compatibility matrices showing which versions work together
### Real-World Example: Manufacturing Quality Control Platform

Let's see how this works in practice with an industrial example:
Scenario: Plant A (automotive manufacturing) needs a quality control assistant for their production line.
Step 1: Agent Selection
They search the agent inventory
Find "quality-analysis-agent" v1.2.3 which has the capabilities they need (defect analysis, root cause identification, statistical analysis)
No need to create a new agent ✓
Step 2: Prompt Selection
They check the Golden prompt library
Find "golden-manufacturing-quality-v1" which is optimized for manufacturing quality control
They try it and it works well for general manufacturing quality, but they need Plant A-specific customizations:
  - Focus on automotive parts (engines and transmissions)
  - Prioritize safety-critical component defects
  - Use Plant A's internal quality management system standards
  - Flag issues related to specific suppliers
Step 3: Solution-Specific Prompt
They create "plant-a-quality-v1" based on "golden-manufacturing-quality-v1"
Add Plant A-specific requirements (automotive focus, safety-critical prioritization, internal QMS standards, supplier tracking)
Document the relationship to the Golden prompt
Test with Plant A's actual production data and quality metrics
Step 4: Tool Integration
They use the tools specified in the Golden prompt: quality_db_search, defect_analyzer, sensor_data_processor
Add Plant A-specific tools: plant_a_qms_integration, supplier_quality_tracker
Result: Reused agent code (no duplication), reused Golden prompt (manufacturing domain best practices), customized solution prompt (Plant A-specific needs). Fast development, proven patterns, maintainable solution.
Later: Plant A's solution prompt proves very effective, reducing defect rates by 15%. They contribute improvements back to the Golden prompt (automotive-specific optimizations, safety-critical prioritization patterns). Other manufacturing plants (Plant B, Plant C) benefit from the improvements. The ecosystem improves for everyone.
This is the power of the three-tier approach: maximum reuse with appropriate customization.
Another Example: Capital Project Planning
Scenario: Refinery Expansion Project needs a project planning assistant.
Step 1: Agent Selection
They search the agent inventory
Find "project-planning-agent" v1.1.0 which has project planning capabilities
No need to create a new agent ✓
Step 2: Prompt Selection
They check the Golden prompt library
Find "golden-capital-project-planning-v1" optimized for capital projects
They try it and it works well, but need refinery-specific customizations:
  - Focus on petrochemical industry standards (API, ASME)
  - Prioritize safety and environmental compliance (OSHA, EPA)
  - Consider existing refinery operations and downtime windows
  - Use company-specific cost estimation models
Step 3: Solution-Specific Prompt
They create "refinery-expansion-v1" based on "golden-capital-project-planning-v1"
Add refinery-specific requirements and compliance standards
Document the relationship and test with actual project data
Result: Same pattern—reused agent, reused Golden prompt, customized solution prompt. The refinery team gets a tailored solution quickly while contributing to the shared knowledge base.
### Implementation Checklist

Before creating a new agent:
□ Search agent inventory for existing agents with similar capabilities
□ Review agent contracts to understand available agents
□ Identify if differences are in behavior (→ prompt) or capabilities (→ agent)
□ Consult with platform team if unsure
Before creating a new prompt:
□ Check if a Golden prompt exists for your domain
□ If Golden prompt exists, try it first before creating a new one
□ If creating a new Golden prompt, ensure it's domain-specific and reusable
□ If creating a solution-specific prompt, consider basing it on a Golden prompt
□ Document the relationship between Golden and solution prompts
□ Store in centralized prompt registry (Langfuse or version control)
When creating a Golden prompt:
□ Ensure it's domain-specific but reusable across solutions
□ Test with multiple compatible agents (if applicable)
□ Document performance metrics and use cases
□ Get domain expert review
□ Link to compatible agent versions
□ Consider tool-specific optimizations
When creating a solution-specific prompt:
□ Start with a Golden prompt if one exists for your domain
□ Document what customizations you made and why
□ Link to the base Golden prompt
□ Test thoroughly with your specific use case
□ Consider contributing improvements back to the Golden prompt
### Anti-Patterns to Avoid

❌ Creating a new agent for each domain when only prompts differ
❌ Creating solution-specific prompts when a Golden prompt would work
❌ Not reusing Golden prompts across solutions in the same domain
❌ Hardcoding domain logic in agent code instead of using prompts
❌ Duplicating agent code to "customize" behavior
❌ Mixing prompt versions with agent code versions
❌ Not documenting which prompts are compatible with which agent versions
❌ Creating Golden prompts that are too specific to one solution
❌ Not promoting successful solution prompts to Golden prompts when appropriate
### Best Practices

✅ Reusing agents across domains with different prompts
✅ Creating and using Golden prompts for domain-specific needs
✅ Building solution-specific prompts on top of Golden prompts
✅ Keeping agent code generic and configurable
✅ Versioning agents, Golden prompts, and solution prompts independently
✅ Maintaining clear compatibility matrices
✅ Documenting prompt-agent relationships and prompt hierarchies
✅ Promoting successful solution prompts to Golden prompts
✅ Sharing Golden prompts across teams in the same domain
✅ Testing Golden prompts with multiple solutions before promoting
## Code Reuse and Repository Structure

Now that we've established the importance of reusability and how to catalog agents, prompts, and tools, let's dive into the practical aspects of making code accessible and reusable. This section addresses a fundamental question: "How do teams actually find and use the code they need?" We'll explore repository organization, documentation requirements, and most importantly, how to create an accessible marketplace for agent components.
### Repository Organization

A well-organized repository is the foundation of code reuse. Think of it as a library where everything has its place, making it easy for developers to find what they need. Our recommended structure balances clarity, discoverability, and maintainability.
Here's the structure we recommend:
agents-platform/├── README.md                    # Main entry point with overview├── CONTRIBUTING.md              # How to contribute (we'll cover this in detail)├── LICENSE                      # License information├── .github/│   └── workflows/              # CI/CD pipelines│       ├── ci.yml│       └── release.yml├── agents/                      # Reusable agent implementations│   ├── __init__.py│   ├── base/                    # Base classes and interfaces│   │   ├── contract.py          # Agent contract interface│   │   └── factory.py           # Agent factory pattern│   ├── research/                # Example: Research agent│   │   ├── __init__.py│   │   ├── agent.py             # Agent implementation│   │   ├── nodes.py             # Node definitions│   │   ├── state.py             # State schema│   │   ├── tests/               # Unit and integration tests│   │   │   ├── test_agent.py│   │   │   └── test_nodes.py│   │   └── README.md            # Agent-specific documentation│   └── document/                # Another example agent│       └── ...├── prompts/                     # Versioned prompt templates│   ├── README.md│   ├── legal/│   │   ├── research-v1.yaml│   │   └── research-v2.yaml│   └── medical/│       └── research-v1.yaml├── tools/                       # Reusable tools│   ├── __init__.py│   ├── search/│   │   ├── __init__.py│   │   ├── tool.py│   │   ├── tests/│   │   └── README.md│   └── ...├── inventory/                   # Agent/prompt/tool inventory│   ├── agents.yaml│   ├── prompts.yaml│   └── tools.yaml├── examples/                    # Usage examples│   ├── basic_usage.py│   ├── custom_prompt.py│   └── multi_agent.py└── docs/                        # Comprehensive documentation    ├── architecture.md    ├── getting_started.md    └── api_reference.md
This structure makes it immediately clear where to find agents, prompts, tools, and documentation. Each component lives in its own directory with its own README, making it self-contained and easy to understand.
### Documentation Requirements

This is a question we hear often: "What kind of documentation should we create? Do we need functional specifications? Technical design documents? Cookbooks? User guides?" The answer depends on your audience and the complexity of the component, but let's break down what we've found works best in practice.
#### Types of Documentation

**1. Functional Documentation (What and Why)
Functional documentation answers the "what" and "why" questions. It describes what the agent does, what problems it solves, and why someone would want to use it. This is typically written for product managers, solution architects, and developers who are evaluating whether an agent fits their needs.
Functional documentation should include:

- **Business value:** What problem does this agent solve? What use cases does it address?
- **Capabilities overview:** What can this agent do? What are its key features?
- **When to use it:** In what scenarios is this agent the right choice?
- **When not to use it:** What are the limitations or scenarios where another approach is better?
- **Success criteria:** How do we measure if this agent is working well?
- **Example use cases:** Real-world scenarios where this agent has been successfully deployed

**2. Technical Documentation (How)**

Technical documentation answers the "how" questions. It provides the implementation details, APIs, configuration options, and integration patterns. This is written for developers who will actually use or modify the agent.
Technical documentation should include:

- **Architecture overview:** How is the agent structured? What are the key components?
- **API reference:** What are the input/output schemas? What parameters are required?
- **Configuration options:** What can be customized? What are the default values?
- **Integration patterns:** How do you integrate this agent into an existing system?
- **State management:** How does the agent manage state? What is the state schema?
- **Error handling:** How does the agent handle errors? What exceptions might be raised?
- **Performance characteristics:** What are the latency, throughput, and resource requirements?
- **Dependencies:** What other components, services, or libraries does this agent require?

**3. Cookbooks and Tutorials (Step-by-Step Guides)**

Cookbooks are practical, step-by-step guides that walk developers through common tasks. Think of them as recipes: "Here's how to do X with this agent." They're hands-on, example-driven, and focus on getting things done quickly.
Cookbooks should include:

- **Quick start guide:** Get up and running in 5-10 minutes
- **Common patterns:** How to implement frequently requested features
- **Integration examples:** How to integrate with specific systems (e.g., "Integrating with SAP", "Using with Azure Functions")
- **Troubleshooting guides:** Solutions to common problems and error messages
- **Best practices:** Lessons learned from production deployments
- **Migration guides:** How to upgrade from one version to another
- **Performance tuning:** How to optimize the agent for specific workloads

**4. Reference Documentation (Quick Lookup)**

Reference documentation is for quick lookup. It's comprehensive, structured, and designed for developers who already understand the agent but need to check specific details.
Reference documentation should include:

- **Complete API reference:** Every method, parameter, and return value
- **Configuration reference:** All configuration options with descriptions
- **Schema definitions:** Complete input/output schemas with examples
- **Error codes:** Complete list of error codes and their meanings
- **Compatibility matrix:** Which versions work together
- **Changelog:** Detailed history of changes, fixes, and new features

#### Documentation Structure for Each Component

Every reusable component (agent, prompt, or tool) should have its own README.md file that serves as the entry point. This README should provide a quick overview and link to more detailed documentation. Here's a template structure:
# [Component Name]## OverviewBrief description (2-3 sentences) of what this component does and why it exists.## Quick Start```python# Minimal example to get started in under 5 minutes```## Capabilities- What it can do- Key features- Use cases## Installation```bashpip install ...```## Basic Usage```python# Simple example```## Advanced Usage```python# More complex examples```## Configuration- Available options- Default values- Environment variables## API ReferenceLink to detailed API documentation## ExamplesLink to example directory## TroubleshootingCommon issues and solutions## ContributingHow to contribute improvements## LicenseLicense information## ChangelogVersion history
### Code Access: How Teams Discover and Use Reusable Components

One of the most important questions we need to answer is: "How do teams discover and access the code they need?" Since our repositories are hosted on Azure DevOps (ADO), we can leverage ADO's built-in capabilities for discovery, documentation, and distribution. Let's explore both practical approaches using ADO features and long-term vision.
#### Azure DevOps-Based Discovery and Access

Azure DevOps provides a comprehensive set of features that enable effective code discovery and reuse without requiring additional infrastructure. We can leverage these capabilities to create a discoverable, accessible ecosystem of reusable components.
##### 1. Azure DevOps Repository Organization

The foundation of code reuse is a well-organized Azure DevOps repository. Our agents platform repository should follow the structure outlined in the Repository Organization section, with clear organization that makes components easy to find and navigate.
Key elements for ADO repositories:

- Clear directory structure with logical grouping (agents/, prompts/, tools/, inventory/)
Comprehensive README.md files at each level (root, agent directories, tool directories)
Agent inventory files (YAML/JSON) stored in the inventory/ directory, making them easy to find
Consistent naming conventions that work well with ADO search
Tags and metadata in inventory files for filtering and searching
Branch protection and policies to ensure code quality
Clear repository description and topics/tags for discoverability
##### 2. Azure DevOps Wiki for Documentation

Azure DevOps Wiki provides a powerful, integrated documentation platform that's perfect for our needs. Unlike external documentation tools, ADO Wiki is directly integrated with your repositories, work items, and pipelines, making it easy to keep documentation up-to-date and discoverable.
Using ADO Wiki for agent documentation:
Create a dedicated Wiki for the agents platform with organized sections
Use Wiki pages for each agent, prompt, and tool with detailed documentation
Leverage Wiki search functionality to help teams find components
Link Wiki pages directly to repository code, work items, and pull requests
Use Wiki templates to ensure consistent documentation structure
Organize Wiki with a clear hierarchy: Overview → Agents → Prompts → Tools → Examples
Include code examples, diagrams, and usage guides directly in Wiki pages
Use Wiki versioning to track documentation changes over time
Wiki Structure Example:
Agents Platform Wiki├── Home│   ├── Overview│   ├── Getting Started│   └── Quick Reference├── Agents│   ├── Quality Analysis Agent│   │   ├── Overview│   │   ├── Installation│   │   ├── Usage Examples│   │   ├── Configuration│   │   ├── Extension Guide│   │   └── API Reference│   ├── Project Planning Agent│   └── ...├── Prompts│   ├── Golden Prompts│   │   ├── Manufacturing Quality v1│   │   └── Capital Project Planning v1│   └── Solution-Specific Prompts├── Tools│   ├── Quality DB Search│   └── ...└── Examples    ├── Basic Usage    ├── Multi-Agent Scenarios    └── Integration Patterns
Wiki Best Practices:
Keep Wiki pages focused and scannable—use headings, bullet points, and code blocks
Include "Edit" links that point to the source files for easy updates
Use Wiki tags to categorize and filter content
Link related Wiki pages to create a navigable knowledge base
Include "Last Updated" dates to help users know if documentation is current
Use Wiki templates for common documentation types (agent docs, prompt docs, tool docs)
Integrate Wiki with ADO work items—link from work items to relevant Wiki pages
##### 3. Azure DevOps Search and Discovery

Azure DevOps provides powerful search capabilities that teams can use to discover components. Understanding how to leverage these features makes components much more discoverable.
Using ADO Code Search:
Search across repositories using ADO's code search functionality
Use filters to narrow searches by repository, path, file type, or content
Search for component names, capabilities, or keywords in code and documentation
Use advanced search syntax to find specific patterns (e.g., "agent_id: quality-analysis")
Save search queries for frequently accessed components
Using ADO Wiki Search:
Search Wiki content to find documentation about specific components
Use Wiki search filters to narrow by Wiki, section, or tags
Search for use cases, examples, or integration patterns
Find components by capability, domain, or classification through Wiki search
Using Inventory Files for Discovery:
Browse inventory YAML/JSON files directly in ADO repository browser
Use ADO code search to query inventory files (e.g., search for "domain: manufacturing")
Create simple scripts or ADO pipeline tasks to parse and display inventory
Link inventory files from Wiki pages for easy access
Use ADO file history to track inventory changes over time
##### 4. Azure Artifacts for Package Distribution

Azure Artifacts provides a fully integrated package management solution within Azure DevOps. This is the recommended approach for distributing reusable agent components as Python packages.
Setting up Azure Artifacts:
Create a feed in Azure Artifacts for agent components (e.g., "agents-platform")
Configure feed permissions to control who can publish and consume packages
Set up authentication for pip to access the feed
Configure CI/CD pipelines to automatically publish packages on release
Publishing packages to Azure Artifacts:
# In your Azure DevOps pipeline (azure-pipelines.yml)- task: TwineAuthenticate@1  inputs:    artifactFeeds: 'agents-platform'- script: |    pip install build twine    python -m build    twine upload -r agents-platform dist/*  displayName: 'Publish to Azure Artifacts'
Installing packages from Azure Artifacts:
# Configure pip to use Azure Artifacts# First, authenticate (one-time setup)az artifacts universal download \    --organization https://dev.azure.com/YourOrg \    --feed agents-platform \    --scope project# Install packagespip install agents-platform --index-url https://pkgs.dev.azure.com/YourOrg/_packaging/agents-platform/pypi/simple/# Or configure pip.ini for persistent access# [global]# extra-index-url = https://pkgs.dev.azure.com/YourOrg/_packaging/agents-platform/pypi/simple/
Azure Artifacts Benefits:
Integrated with Azure DevOps—no separate infrastructure needed
Versioning and dependency management built-in
Security scanning and vulnerability detection
Access control integrated with ADO permissions
Usage analytics to see which components are most used
Retention policies for managing package versions
Works seamlessly with Azure Pipelines for CI/CD
##### 5. Azure DevOps Work Items for Component Tracking

Use Azure DevOps work items to track components, their status, and related information. This provides a structured way to manage component lifecycle and discoverability.
Work Item Structure for Components:
Create work item types or use existing types (Epics, Features, User Stories) to represent components
Link work items to repository code, Wiki pages, and package artifacts
Use work item tags to categorize components (e.g., "agent", "prompt", "tool", "manufacturing", "capital-projects")
Use work item custom fields to store component metadata (agent_id, version, status, domain)
Create queries to filter and find components by various criteria
Use work item boards to visualize component status and lifecycle
Example Work Item Query for Discovery:
Teams can create saved queries like:
"All Active Agents" - Find all agents with status=Active
"Manufacturing Components" - Find all components tagged with manufacturing
"Components Needing Updates" - Find components that haven't been updated in 6 months
"My Team's Components" - Find components owned by specific teams
##### 6. Azure DevOps Permissions and Access Control

Azure DevOps provides granular permission management that enables fine-grained access control for components. This is essential for managing who can access, modify, and publish components.
**Permission Strategy:**

- **Repository-level permissions:** Control who can read/write to the agents platform repository
- **Branch policies:** Protect main branch, require pull requests and reviews
- **Azure Artifacts feed permissions:** Control who can publish and consume packages
- **Wiki permissions:** Control who can view and edit documentation
- **Area path permissions:** Restrict access to specific component areas if needed
- **Build pipeline permissions:** Control who can trigger releases and publish packages

**Recommended Permission Model:**

**Repository Access:**

- **Read:** All team members can read and clone the repository
- **Contribute:** Component owners and platform team can create branches and submit PRs
- **Admin:** Platform team only for repository administration

**Azure Artifacts Feed Access:**

- **Reader:** All team members can install packages
- **Contributor:** Component owners can publish new versions
- **Administrator:** Platform team manages feed settings and permissions

##### 7. Pull Requests and Code Reviews

Azure DevOps pull requests provide a natural mechanism for component discovery and evaluation. When teams contribute new components or improvements, the PR process makes them visible to others.
Using PRs for Discovery:
Browse open PRs to see what components are being developed or improved
PR descriptions serve as informal documentation of new components
PR reviews provide quality assurance and knowledge sharing
Merged PRs create a history of component evolution
Link PRs to work items and Wiki pages for comprehensive documentation
Discovery Workflow: How Teams Find Components
Here's a typical workflow for teams discovering components:
1. Step 1: Search ADO Wiki for components by capability or domain
2. Step 2: Review component documentation in Wiki
3. Step 3: Browse source code in ADO repository
4. Step 4: Check inventory files for compatibility and requirements
5. Step 5: Review examples and usage patterns
6. Step 6: Install from Azure Artifacts
7. Step 7: Check work items for component status and roadmap
#### Long-Term Vision: Agent Marketplace

As the ecosystem grows and matures, a full-featured marketplace becomes increasingly valuable. This would be a centralized platform where teams can discover, evaluate, and access reusable components with features like:

- Advanced search and filtering by capability, domain, classification, status
- Component detail pages with full documentation, examples, and performance metrics
- User ratings, reviews, and usage statistics
- One-click installation or download of components
- Notification system for updates and new releases
- Community features: questions, discussions, and knowledge sharing
- Integration with CI/CD pipelines for automated deployment

However, this is a significant undertaking that requires dedicated resources and infrastructure. For now, the Azure DevOps-based approach provides a solid foundation. As the number of components grows and teams express need for more sophisticated discovery, the marketplace can be developed as a natural evolution, potentially building on top of ADO capabilities or integrating with ADO through APIs.
### How to Reuse and Extend Code

Discovering code is only the first step. Teams also need clear guidance on how to actually use the code, integrate it into their solutions, and extend it when needed. This is where comprehensive documentation and examples become critical.
#### 1. Using Existing Components

When reusing an existing agent, prompt, or tool, teams need clear instructions on how to integrate it. Every component should provide:

- **Installation instructions:** How to install the component (pip install, git clone, etc.)
- **Quick start guide:** Get up and running in 5-10 minutes with a minimal example
- **Basic usage examples:** Common use cases with working code
- **Configuration guide:** All available options, default values, and how to customize
- **Integration patterns:** How to integrate with common frameworks and systems
- **Dependencies:** What other components or services are required
- **Troubleshooting:** Common issues and how to resolve them

Example: Using an existing agent
# Step 1: Install the agent package from Azure Artifacts# Configure pip to use Azure Artifacts feed (one-time setup)pip install agents-platform[quality-analysis-agent] \    --index-url https://pkgs.dev.azure.com/YourOrg/_packaging/agents-platform/pypi/simple/# Step 2: Import and configurefrom agents.quality_analysis import QualityAnalysisAgentfrom prompts.golden import GOLDEN_MANUFACTURING_QUALITY_V1from tools import quality_db_search, defect_analyzer# Step 3: Create agent instanceagent = QualityAnalysisAgent.create(    prompt=GOLDEN_MANUFACTURING_QUALITY_V1,    tools={        "quality_search": quality_db_search,        "defect_analyzer": defect_analyzer    },    config={        "model": model,        "checkpointer": checkpointer,        "temperature": 0.7    })# Step 4: Use the agentresult = agent.invoke({    "messages": [{"role": "user", "content": "Analyze defect patterns in production line 2"}]})
For detailed installation and configuration instructions, teams should refer to the component's Wiki page in Azure DevOps, which provides step-by-step guides, troubleshooting tips, and links to related documentation.
#### 2. Extending Existing Components

Sometimes, an existing component is close to what you need but requires some customization. Rather than forking and duplicating, consider these extension patterns:
**Extension Pattern 1: Configuration-Based Customization**

Many components can be customized through configuration without modifying the code. This is the preferred approach when possible.
Example: Customizing an agent through configuration
# Use existing agent with custom configurationagent = QualityAnalysisAgent.create(    prompt=GOLDEN_MANUFACTURING_QUALITY_V1,    tools=tools,    config={        "model": model,        "checkpointer": checkpointer,        "max_iterations": 10,  # Custom: increase iterations        "error_handling": "strict",  # Custom: strict error handling        "custom_filters": ["safety_critical"],  # Custom: add filters        "output_format": "detailed_report"  # Custom: detailed output    })
**Extension Pattern 2: Composition (Wrapping)**

Wrap an existing component to add functionality without modifying the original code. This preserves the original component while adding your custom logic.
Example: Wrapping an agent to add custom logging
from agents.quality_analysis import QualityAnalysisAgentfrom langfuse import Langfuseclass CustomQualityAgent:    """Extended quality agent with custom logging."""        def __init__(self, base_agent, custom_logger):        self.base_agent = base_agent        self.logger = custom_logger        def invoke(self, inputs, config=None):        # Add custom logging before invocation        self.logger.log("Quality analysis started", inputs)                # Call base agent        result = self.base_agent.invoke(inputs, config)                # Add custom logging after invocation        self.logger.log("Quality analysis completed", result)                return result# Usagebase_agent = QualityAnalysisAgent.create(...)custom_agent = CustomQualityAgent(base_agent, custom_logger)result = custom_agent.invoke(inputs)
**Extension Pattern 3: Inheritance (Subclassing)**

When you need to modify the internal behavior of a component, subclassing allows you to extend functionality while maintaining compatibility.
Example: Extending an agent with custom nodes
from agents.quality_analysis import QualityAnalysisAgentfrom langgraph.graph import StateGraphclass ExtendedQualityAgent(QualityAnalysisAgent):    """Extended quality agent with custom preprocessing node."""        def create_instance(self, system_prompt, tools, config):        # Get base agent graph        base_graph = super().create_instance(system_prompt, tools, config)                # Add custom preprocessing node        def custom_preprocess(state):            # Your custom preprocessing logic            processed_data = self.preprocess_quality_data(state["input_data"])            return {"processed_data": processed_data}                # Extend the graph        extended_graph = StateGraph(base_graph.state_schema)        extended_graph.add_node("preprocess", custom_preprocess)        extended_graph.add_edge("preprocess", base_graph.entry_point)        extended_graph.set_entry_point("preprocess")                return extended_graph.compile()
**Extension Pattern 4: Plugin Architecture**

For maximum flexibility, design components with plugin support. This allows teams to add functionality through plugins without modifying core code.
Example: Agent with plugin support
# Agent designed with plugin supportclass QualityAnalysisAgent:    def __init__(self, plugins=None):        self.plugins = plugins or []        def invoke(self, inputs, config=None):        # Run preprocessing plugins        for plugin in self.plugins:            if hasattr(plugin, 'preprocess'):                inputs = plugin.preprocess(inputs)                # Run main agent logic        result = self._run_agent(inputs, config)                # Run postprocessing plugins        for plugin in self.plugins:            if hasattr(plugin, 'postprocess'):                result = plugin.postprocess(result)                return result# Usage with custom pluginclass CustomFilterPlugin:    def preprocess(self, inputs):        # Filter inputs based on custom logic        return filtered_inputsagent = QualityAnalysisAgent(plugins=[CustomFilterPlugin()])
#### 3. Contributing Extensions Back

When you extend a component in a way that could benefit others, consider contributing it back:
Evaluate if your extension is generally useful or too specific
If generally useful, propose it as an enhancement to the original component
Work with the component maintainers to integrate the extension
This might result in:
  - Adding your extension as an optional feature to the original component
  - Creating a new variant component if the extension is significant
  - Documenting your extension pattern for others to follow
#### 4. Documentation Requirements for Reusability

To enable effective reuse and extension, every component must include comprehensive documentation. Since we're using Azure DevOps, the primary documentation platform is Azure DevOps Wiki. Each component should have a dedicated Wiki page (or set of pages) that covers all aspects of using and extending the component.
##### Azure DevOps Wiki Documentation Structure

For each component (agent, prompt, or tool), create a Wiki page structure in Azure DevOps Wiki. The Wiki should be organized hierarchically and include:
**Component Overview Page**

The main Wiki page for each component should include:

- Component name, ID, and version
- Brief description and purpose
- Quick links to: installation, usage examples, API reference, extension guide
Status and compatibility information
Links to related components (agents, prompts, tools)
Link to source code in ADO repository
Link to Azure Artifacts package
Last updated date and maintainer information
**Installation and Setup Page**

Provide step-by-step installation instructions:
Prerequisites and dependencies
Azure Artifacts feed configuration
Installation command with proper feed URL
Verification steps to confirm installation
Common installation issues and solutions
Environment setup (Python version, required environment variables)
**Usage Guide Page**

Comprehensive usage documentation:
Quick start: Minimal example to get started in 5-10 minutes
Basic usage patterns with code examples
Advanced usage scenarios
Configuration options with descriptions and default values
Common use cases with complete examples
Integration patterns with other components
Best practices and tips
**Architecture Documentation**

Explain how the component is structured internally (in Wiki):
- **Component architecture:** High-level design and key components (use Wiki diagrams)
- **Data flow:** How data moves through the component
- **Extension points:** Where and how the component can be extended
- **Internal APIs:** Key internal methods that can be overridden or extended
- **State management:** How state is managed and can be customized
- Link to source code for detailed implementation

**Extension Guide Page**

Provide clear guidance on extending the component:
- **Extension patterns:** Recommended ways to extend the component
- **Code examples:** Working examples of each extension pattern (with syntax highlighting in Wiki)
- **Best practices:** Do's and don'ts when extending
- **Common extensions:** Examples of common extensions teams have made
- **Testing extensions:** How to test your extensions
- **Migration guide:** How to migrate if the base component changes
- Link to extension examples in the repository

**API Reference Page**

Document all public APIs:
All public classes, methods, and functions
Input/output schemas with examples
Configuration options and their effects
Error handling and exceptions
Link to auto-generated API docs if available
Code examples for each major API
**Integration Examples Page**

Show real-world integration scenarios:
Integration with common frameworks (FastAPI, Flask, etc.)
Integration with specific systems (SAP, MES, PLM, etc.)
Multi-agent integration: How to use multiple agents together
Custom tool integration: How to add custom tools
Deployment examples: How to deploy in different environments
Link to example code in the repository examples/ directory
**Troubleshooting Page**

Help teams resolve common issues:
Common errors and their solutions
Performance issues and optimization tips
Configuration problems and fixes
Compatibility issues and workarounds
Link to ADO work items for known issues
How to get help: contact information, team channels, etc.
##### Wiki Best Practices for Component Documentation

When creating Wiki documentation:

- Use Wiki templates to ensure consistency across component documentation
Link Wiki pages to repository code using ADO's "Link to code" feature
Link Wiki pages to work items for tracking issues and enhancements
Use Wiki tags to categorize and make content searchable
Include code examples with proper syntax highlighting
Use Wiki tables for configuration options, compatibility matrices, etc.
Add "Edit" links that point to the source files for easy updates
Include diagrams and flowcharts using Wiki's diagram support or embedded images
Keep Wiki pages focused—create multiple pages if content is extensive
Update Wiki pages when components are updated (make it part of the release process)
Use Wiki versioning to track documentation changes
Link related Wiki pages to create a navigable knowledge base
##### Repository README Files

In addition to Wiki documentation, maintain README.md files in the repository. These serve as entry points and are visible when browsing the repository. README files should:
Provide a quick overview of the component
Link to the main Wiki page for detailed documentation
Include a minimal usage example
List key features and capabilities
Provide installation command
Link to related components and resources
The README serves as a "landing page" that directs users to the comprehensive Wiki documentation, while the Wiki provides the detailed information needed for effective reuse and extension.
#### 5. Best Practices for Reusing and Extending

When reusing or extending components:

- Always check the component's extension guide before modifying
Prefer configuration over code changes when possible
Prefer composition (wrapping) over inheritance when possible
Test your extensions thoroughly, especially when the base component updates
Document your extensions, even if they're solution-specific
Consider contributing useful extensions back to the community
Keep dependencies minimal to avoid conflicts
Version your extensions and track compatibility with base component versions
### Access Control and Permissions

Not all components should be accessible to all teams. Some agents might be domain-specific, others might be experimental, and some might require special permissions. Even with a repository-based approach, you can implement access control through:

- **Repository permissions:** Use Git repository permissions to control who can access which components
- **Package registry permissions:** Configure package registry (Azure Artifacts) to restrict access
- **Documentation access:** Control access to documentation sites based on team membership
- **Status-based filtering:** Use component status (Active, Experimental, Deprecated) to guide access
- **Domain tags:** Tag components by domain and provide domain-specific access
- **Security scanning:** Integrate security scanning in CI/CD pipelines before components are published
As you move toward a marketplace, these access control mechanisms can be enhanced with more sophisticated RBAC, approval workflows, and usage tracking.
### Package Distribution

Once teams discover components they want to use, they need an easy way to install them. We recommend publishing components as standard Python packages that can be installed via pip.
Package structure:
# pyproject.toml[project]name = "agents-platform"version = "1.0.0"description = "Reusable agent components"requires-python = ">=3.10"dependencies = [    "langgraph>=0.2.0,<0.3.0",    "langchain-core>=0.3.0,<0.4.0",][project.optional-dependencies]dev = [    "pytest>=7.0.0",    "black>=23.0.0",]
Installation:
# Install from internal registrypip install agents-platform --index-url https://pkgs.dev.azure.com/org/_packaging/agents/pypi/simple/# Or install specific agentpip install agents-platform[research-agent]# Or install from Azure DevOps repositorypip install git+https://dev.azure.com/YourOrg/YourProject/_git/agents-platform@v1.2.3
### Dependency Management

Managing dependencies is crucial for maintaining compatibility and avoiding conflicts. With Azure Artifacts, you have built-in support for dependency management:

- **Version pinning:** Pin major versions, allow minor/patch updates in requirements.txt or pyproject.toml
- **Compatibility matrix:** Maintain a clear matrix in Wiki or inventory files showing which versions work together
- **Dependency resolution:** Azure Artifacts automatically resolves dependencies from your feed and public PyPI
- **Security scanning:** Azure Artifacts provides built-in security scanning for vulnerabilities
- **Update notifications:** Configure Azure Artifacts to notify teams when dependencies have security updates
- **Dependency views:** Use Azure Artifacts views to manage which package versions are available to different teams
- **Upstream sources:** Configure upstream sources to pull from public PyPI while maintaining private packages in your feed
Example: requirements.txt with Azure Artifacts
# requirements.txt# Core dependencies from Azure Artifactsagents-platform>=1.0.0,<2.0.0agents-platform[quality-analysis-agent]>=1.2.0# Public dependencies (resolved via upstream)langgraph>=0.2.0,<0.3.0langchain-core>=0.3.0,<0.4.0# Install with Azure Artifacts feed configuredpip install -r requirements.txt
## Contribution Process

Building a thriving ecosystem of reusable agents requires active participation from all teams. This section explores how teams can contribute new components, improve existing ones, and provide feedback. We'll discuss not just the "how" but also the "why" and "when" of contributions.
### Why Contribute?

Before diving into the mechanics of contributing, let's talk about why contributions matter. When teams contribute their agents, prompts, and tools to the shared repository, everyone benefits:

- **Reduced duplication:** Other teams can reuse your work instead of building from scratch
- **Community feedback:** Get input from other teams who use your components
- **Shared maintenance:** Others can help fix bugs and add features
- **Recognition:** Your team gets credit for valuable contributions
- **Learning opportunities:** See how other teams solve similar problems
- **Standardization:** Contribute to establishing best practices across the organization
- **Career development:** Contributing to shared codebases is valuable experience
### How Teams Can Contribute

#### 1. Contributing New Agents

Contributing a new agent is one of the most valuable contributions you can make. It enables other teams to solve similar problems without starting from scratch. Let's walk through the process step by step.
**Step 1: Propose Your Agent**

Before writing code, start with a proposal. This helps ensure your agent aligns with the platform's goals and doesn't duplicate existing functionality. Create an Azure DevOps work item (Epic, Feature, or User Story) or a design document in Wiki that includes:

- **Problem statement:** What problem does this agent solve?
- **Use cases:** What are the specific scenarios where this agent would be used?
- **Capabilities:** What can this agent do? What tools does it need?
- **Differentiation:** How is this different from existing agents?
- **Target users:** Which teams or use cases would benefit?
- **Estimated effort:** How long will development take?
- **Maintenance plan:** Who will maintain this agent long-term?
The platform team will review your proposal and provide feedback. They might suggest modifications, point out existing similar agents, or recommend collaboration with other teams working on similar problems.
**Step 2: Get Approval**

Once your proposal is reviewed and approved, you'll get the green light to proceed. The approval process ensures that:

- The agent fits the platform's architecture and patterns
- There's no duplication with existing agents
- The agent follows security and compliance requirements
- There's a clear maintenance plan
- The agent has sufficient documentation
**Step 3: Implement Following Standards**

Now you can start coding! But remember, this isn't just about making it work—it's about making it reusable and maintainable. Follow these guidelines:

- **Follow the agent contract interface:** This ensures your agent works with the factory pattern
- **Implement comprehensive error handling:** Other teams will rely on your error handling
- **Add observability hooks:** Integrate with Langfuse for monitoring
- **Write unit tests:** Aim for at least 80% code coverage
- **Write integration tests:** Test the agent in realistic scenarios
- **Follow code style guidelines:** Use the team's linting and formatting standards
- **Keep dependencies minimal:** Only include what's necessary
- **Document as you go:** Don't leave documentation as an afterthought
**Step 4: Create Documentation**

Documentation is not optional. A well-documented agent is far more likely to be adopted and maintained. Since we use Azure DevOps Wiki, create comprehensive Wiki pages for your component following the structure outlined in Section 18.
**Documentation requirements:**

- Azure DevOps Wiki page(s) with all required sections (Overview, Installation, Usage, Extension Guide, etc.)
- README.md in the repository with quick overview and link to Wiki
- API reference documenting all public interfaces (in Wiki)
- Configuration guide explaining all options (in Wiki)
- Example code showing common use cases (in Wiki and repository examples/ directory)
- Troubleshooting guide for common issues (in Wiki)
- Changelog tracking all changes (in Wiki and repository)
- Link Wiki pages to repository code and work items
Remember: The Wiki is the primary documentation platform. Repository README files serve as entry points that direct users to the comprehensive Wiki documentation.
**Step 5: Submit Pull Request in Azure DevOps**

Once your code is ready, create a pull request in Azure DevOps. Your PR should include:

- Clear description of what the agent does and why it's needed
- Link to the original work item (Epic, Feature, or User Story)
- Link to Wiki documentation pages you created
- Screenshots or examples of the agent in action (if applicable)
- Test results showing all tests pass (link to pipeline results)
- Checklist confirming all requirements are met
- Link to related work items, if any
Use the PR template provided in the repository (.azuredevops/pull_request_template.md) to ensure you don't miss anything important. Azure DevOps PRs also allow you to:

- Link PRs to work items for tracking
- Request specific reviewers
- Add PR policies (required reviewers, build validation, etc.)
- Track PR status and merge history
- Add comments and discussions directly in the PR
**Step 6: Code Review**

Your PR will be reviewed by the platform team and potentially other contributors. Code reviews are collaborative—they're not about finding fault, but about ensuring quality and consistency. Be open to feedback and ready to make changes.
Reviewers will check:

- **Code quality:** Is the code clean, readable, and maintainable?
- **Test coverage:** Are there sufficient tests? Do they cover edge cases?
- **Documentation:** Is the documentation complete and accurate?
- **Architecture:** Does it follow established patterns?
- **Security:** Are there any security concerns?
- **Performance:** Are there any performance issues?
- **Compatibility:** Does it work with existing components?
- **Standards:** Does it follow coding standards and conventions?
**Step 7: Merge and Register**

Once your PR is approved and merged, the platform team will:

- Tag the release with a version number
- Update the agent inventory
- Publish to the package registry
- Update the marketplace
- Announce the new agent to relevant teams
#### 2. Contributing New Prompts

Contributing prompts is often easier than contributing agents, but it's equally valuable. A well-crafted prompt can make an existing agent useful for a new domain without requiring code changes.
The process is similar but simpler:

1. **Identify a compatible agent:** Find an existing agent that has the capabilities you need
2. **Create your prompt:** Write a system prompt that specializes the agent for your domain
3. **Test thoroughly:** Test the prompt with the agent to ensure it works well
4. **Document the prompt:** Explain what domain it's for, what use cases it addresses, and provide examples
5. **Submit PR:** Create a pull request with your prompt file and documentation
6. **Get feedback:** The prompt will be reviewed for quality and effectiveness
7. **Merge and register:** Once approved, it's added to the prompt inventory
#### 3. Contributing New Tools

Tools are the building blocks that agents use. Contributing a well-designed tool can benefit many agents. The contribution process is similar to agents but focuses on:

- **Tool interface:** Clear input/output schemas
- **Error handling:** Robust error handling and retry logic
- **Documentation:** Clear documentation of what the tool does and how to use it
- **Testing:** Comprehensive tests including edge cases
- **Security:** Proper authentication and authorization
- **Performance:** Efficient implementation
#### 4. Improving Existing Components

Not all contributions are new components. Improving existing components is equally valuable. You might:

- **Fix bugs:** Found a bug? Fix it and submit a PR
- **Add features:** Have an idea for a useful feature? Propose it and implement it
- **Improve performance:** Optimize code for better performance
- **Enhance documentation:** Improve or expand documentation
- **Add examples:** Create more usage examples
- **Improve tests:** Add more test coverage
- **Refactor:** Clean up code while maintaining functionality

Before making improvements, it's good practice to:

- **Check existing issues:** See if someone else is already working on it
- **Discuss first:** Create an issue or discuss in team channels before starting work
- **Get buy-in:** Make sure the maintainers are open to your changes
- **Start small:** For large changes, consider breaking them into smaller PRs
### Providing Feedback: Making Your Voice Heard

Contributions aren't just about code. Providing feedback is a crucial form of contribution that helps improve the platform and components. There are many ways to provide feedback:
#### 1. User Reviews and Ratings

After using a component, leave a review. Your experience helps other teams make informed decisions. A good review includes:

- **What you used it for:** What was your use case?
- **What worked well:** What did you like about it?
- **What could be improved:** What issues did you encounter?
- **Performance:** How did it perform in your environment?
- **Documentation:** Was the documentation helpful?
- **Overall rating:** Would you recommend it to others?
#### 2. Issue Reports (Azure DevOps Work Items)

Found a bug? Encountered an issue? Report it using Azure DevOps work items! Create a Bug work item in the agents platform project. Good bug reports include:

- **Clear description:** What happened? What did you expect?
- **Steps to reproduce:** How can someone else reproduce the issue?
- **Environment:** What environment were you using? (Python version, dependencies, etc.)
- **Error messages:** Full error messages and stack traces
- **Minimal example:** A minimal code example that demonstrates the issue
- **Workarounds:** Any workarounds you've found
- **Link to related components:** Link the work item to the affected agent, prompt, or tool
- **Attach files:** Screenshots, logs, or code examples as attachments
Use work item tags to categorize issues (e.g., "bug", "agent", "prompt", "tool", "critical", "blocking"). Link work items to related Wiki pages, pull requests, and other work items for better traceability.
#### 3. Feature Requests (Azure DevOps Work Items)

Have an idea for a new feature? Share it using Azure DevOps work items! Create a Feature or User Story work item. Feature requests should explain:

- **The problem:** What problem would this feature solve?
- **Proposed solution:** How would you envision this feature working?
- **Use cases:** What are the specific use cases this would enable?
- **Alternatives:** Have you considered alternative approaches?
- **Impact:** How many teams or use cases would benefit?
- **Link to related components:** Link to related agents, prompts, or tools
- **Business value:** Why is this feature important?
Use work item tags and custom fields to categorize and prioritize feature requests. Link feature requests to related work items, Wiki pages, and discussions.
#### 4. Documentation Feedback (Wiki Comments and Work Items)

Found an error in the documentation? Have a suggestion for improvement? Azure DevOps Wiki makes it easy to provide feedback:

- **Wiki comments:** Add comments directly on Wiki pages to suggest improvements or report errors
- **Wiki edits:** If you have edit permissions, make improvements directly and submit for review
- **Work items:** Create a work item (Task or Bug) for documentation issues that need more discussion
- **Pull requests:** For significant documentation changes, create a PR with Wiki updates
#### 5. Communication Channels

Found documentation that's unclear, outdated, or missing? Let us know! Documentation feedback is incredibly valuable because it helps everyone. You can:
- **Report unclear sections:** Point out what was confusing
- **Suggest improvements:** Propose better wording or structure
- **Request examples:** Ask for examples that would help
- **Report outdated information:** Flag documentation that's no longer accurate
- **Contribute directly:** If you're comfortable, submit a PR with improvements
#### 5. Design Discussions

For larger changes or architectural decisions, participate in design discussions. These might happen in:

- **Azure DevOps Discussions / Wiki pages:** For open, asynchronous discussions
- **Team channels:** For real-time discussions
- **Design review meetings:** For formal design reviews
- **RFCs (Request for Comments):** For major changes

Your input helps shape the direction of the platform. Don't hesitate to share your perspective, even if you're not implementing the change yourself.
### Communication Channels and Etiquette

Effective communication is key to a healthy contribution process. Here's how to engage:

#### Azure DevOps Work Items

Use Azure DevOps work items for: bug reports, feature requests, questions, and discussions. When creating a work item:

- **Search first:** Check if a similar work item already exists
- **Use templates:** Use the provided work item templates
- **Be specific:** Provide as much detail as possible
- **Be respectful:** Remember that maintainers are volunteers or have other responsibilities
- **Follow up:** Respond to questions and provide additional information when asked

#### Pull Requests

When creating a PR:

- **Keep it focused:** One PR should address one issue or feature
- **Write clear descriptions:** Explain what and why, not just what
- **Reference work items:** Link to related work items
- **Be responsive:** Respond to review comments promptly
- **Be open to feedback:** Reviews are collaborative, not adversarial
- **Update documentation:** Don't forget to update docs with your changes

#### Team Channels

Use team channels (like Teams or Slack) for: quick questions, design discussions, and announcements. Keep in mind:

- **Use appropriate channels:** Don't spam general channels with specific questions
- **Search before asking:** Check if your question has been answered before
- **Be concise:** Respect others' time
- **Share knowledge:** If you learn something, share it back
### Recognition and Incentives

Contributions should be recognized and celebrated. The platform team maintains:

- **Contributor list:** All contributors are listed in the repository
- **Release notes:** Contributors are credited in release notes
- **Team recognition:** Significant contributions are highlighted in team meetings
- **Career development:** Contributions are valuable for career growth and performance reviews

Remember, every contribution matters, whether it's a major new agent or a small documentation fix. The goal is to build a collaborative community where everyone benefits from shared knowledge and code.

## Integration with the SDLC framework

- **Spec linking:** each agent's Story spec (`specs/US-####.md`) references the orchestration pattern chosen and the agent classification (Orchestrator / Super / Utility).
- **ADR requirement:** new orchestration style, agent classification, or A2A integration pattern → requires an ADR in `docs/adr/`. The ADR **must include an "Alternatives Considered" section** — omitting it is a Phase 02 anti-pattern and blocks G2 approval.
- **Guideline > ADR silence:** If this guideline mandates a rule (recursion_limit, checkpointer, thread_id, agent tree hierarchy — see "Mandatory Graph Compilation Rules") but the active ADR does not mention it, **the guideline default STILL applies**. Cody must not wait for ADR confirmation to implement framework-mandated behaviour. Conversely, an ADR may explicitly deviate from a guideline rule — but only with documented rationale in the ADR's "Alternatives Considered" section.
- **CI gates:** G1 tests validate agent state transitions and tool contracts; G3 scans for hardcoded secrets, API keys, and credential leaks.
- **Langfuse traces:** map to spec AC IDs for traceability — each AC acceptance test includes a Langfuse trace assertion.
- **`test_preview` mapping:** agent-specific test rows include state-machine assertions, trace replay tests, and tool contract validations.
- **OpenAPI:** if the agent exposes an HTTP API (sync or webhook), update `docs/api/openapi.yaml` in the same PR.

### Mandatory architecture decomposition (Phase 02 → Phase 03 gate)

Before any agentic code is written (Phase 03), Aldo must have completed **in Phase 02**:

1. **An ADR defining the orchestration pattern** — Workflow, Dynamic, or Collaborative. This
   ADR is the contract Cody codes against. Without it, coding cannot start.
2. **Agent classification table in the ADR** — every agent in the system classified as
   Orchestrator, Super Agent, Utility Agent, or Tool. Each classification maps to a separate
   module or subgraph in the codebase.
3. **Subgraph boundary diagram** — a Mermaid flowchart showing which subgraphs exist, which
   Super Agents own which domain, and which Utility Agents are shared.

### Structural rules — what Cody must enforce during implementation

| Rule | Why | Violation = |
|---|---|---|
| **One Orchestrator graph per use case** — owns routing, guards, session state. No domain logic. | Single responsibility; crash isolation | Orchestrator doing root-cause analysis, ranking, or domain reasoning |
| **One subgraph per domain** — each Super Agent lives in its own subgraph with its own state | Crash isolation; independent testing; team parallelism | Everything in one `StateGraph`; a failure in domain A takes down domain B |
| **Utility Agents have typed contracts** — Pydantic input/output models, retries, error taxonomy | Testability; reuse across Super Agents | Plain async functions with untyped dicts or no error handling |
| **Utilities are shared, not duplicated** — if two Super Agents need the same capability, extract it | Reuse; consistency; DRY | Same logic copy-pasted into two different subgraph `nodes.py` files |
| **Orchestrator never reaches into subgraph internals** — it calls the subgraph, not individual nodes | Encapsulation; allows subgraph refactoring without breaking the Orchestrator | `orchestrator/graph.py` imports from `diagnostic_agent/nodes.py` |
| **No God State** — each subgraph defines its own TypedDict state; Orchestrator state is minimal routing context | Prevents state bloat; makes subgraphs portable | One massive TypedDict with 30+ fields shared by everything |

### Anti-pattern detection checklist (for code review)

The buddy-side code review (the `sdlc-review-code` skill, architecture reviewer) checks for these
when a PR touches `src/agents/`; G2's advisory `fp-check` flags FP-06 / FP-07:

| Anti-pattern | Detection signal | Required fix |
|---|---|---|
| **Monolithic graph** | Single `StateGraph` with > 8 nodes mixing routing and domain logic | Split into Orchestrator + domain subgraphs |
| **Domain logic in Orchestrator** | Orchestrator nodes contain LLM calls for reasoning, not just routing | Move reasoning to a Super Agent subgraph |
| **Untyped Utility** | Functions in `utilities/` lack Pydantic models or return raw dicts | Add typed I/O contract |
| **No crash isolation** | A single `try/except` wrapping the entire graph execution | Per-subgraph error handling; Orchestrator catches subgraph failures gracefully |
| **Hardcoded content in nodes** | Prompt text, procedure steps, or evidence labels inline in `.py` | Move to `config/agents/` YAML (per content externalization rules in §5) |
| **Missing Langfuse trace** | Agent node has no `langfuse.trace()` or `langfuse.span()` call | Add tracing per the Langfuse integration section above |
