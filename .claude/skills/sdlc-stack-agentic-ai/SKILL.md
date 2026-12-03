---
name: sdlc-stack-agentic-ai
description: >-
  Agentic AI (LangGraph agents) guidelines: structure, recipes, secure coding, pitfalls. Use when
  writing, reviewing or testing code touching LangGraph, LangChain, prompts or agent tools (any
  stack).
license: Proprietary — see framework/NOTICE.md
metadata:
  type: knowledge
  buddies: "cody, tess, aldo, rex"
  phase: "any"
  source: sdlc-pack
  version: "1.42.0"
  generated-from: "framework/guidelines/agentic-ai.md"
  source-digest: "e8cc6b4459c1a207"
---

# sdlc-stack-agentic-ai — Agentic AI (LangGraph agents) guidelines

> Generated from `framework/guidelines/agentic-ai.md` — do not edit here. To change it: edit the source, list it in `.framework-customized`, run `python framework/scripts/knowledge_skills.py` and commit both.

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

## How to use this skill

1. Read this index — not the topic files — to find what the change needs (the *Covers* column lists the sections inside each topic).
2. Open **only** the topic files the change touches (a new endpoint: the endpoint recipe, its error handling and the security topics it touches — not the whole guide).
3. Code that handles external input, auth, data, secrets, prompts or tool calls: also load the `sdlc-review-security` skill (OWASP Top 10, LLM Top 10, Agentic Top 10) and the security topics of this guide listed below.
4. Follow the recipe's structure; don't invent a new pattern where one exists here.

## Topics

| Topic | Covers | File | Size |
|---|---|---|---|
| Purpose and Target Audience |  | [references/01-purpose-and-target-audience.md](references/01-purpose-and-target-audience.md) | 2 KB |
| Reference Architecture | 1. Data Sources; 2. Ingestion Layer; 3. Data Pre-Processing; 4. Data Storage; 5. Data Services; 6. Agents; 7. Agent Utilities; 8. Agent Ops; 9. User Interface; 10. Application Enablement; 11. Horizontal Services | [references/02-reference-architecture.md](references/02-reference-architecture.md) | 4 KB |
| Solution Tech Stack |  | [references/03-solution-tech-stack.md](references/03-solution-tech-stack.md) | 2 KB |
| Agent Definition, Classification, and Orchestration Patterns | Agent Types; Orchestrator; Planner (used only in Dynamic Orchestration); Super Agents (user-facing “brains”); Utility Agents (precise executors); Tools (capabilities); Choosing the style (quick picker); Class-specific anti-patterns (recap); Orchestration Styles; 1) Workflow Pattern (fixed orchestration); 2) Dynamic Orchestration (runtime planning); 3) Collaborative / Swarm-Based Orchestration | [references/04-agent-definition.md](references/04-agent-definition.md) | 6 KB |
| Agent Development Framework – LangGraph › Overview |  | [references/05-agent-development-framework.md](references/05-agent-development-framework.md) | 1 KB |
| Agent Development Framework – LangGraph › Building Blocks of LangGraph | 1. State; 2. Nodes; 3. Edges; 4. StateGraph; 5. @tool Decorator | [references/06-building-blocks-of-langgraph.md](references/06-building-blocks-of-langgraph.md) | 2 KB |
| Agent Development Framework – LangGraph › Types of Agents | ReAct Agents (Reason + Act); Chain-of-Thought Agents; Custom Agents | [references/07-types-of-agents.md](references/07-types-of-agents.md) | 1 KB |
| Agent Development Framework – LangGraph › Agent Architectures | Declarative Workflows; Functional API | [references/08-agent-architectures.md](references/08-agent-architectures.md) | 1 KB |
| Agent Development Framework – LangGraph › Do’s and Don’ts |  | [references/09-do-s-and-don-ts.md](references/09-do-s-and-don-ts.md) | 3 KB |
| Agent Development Framework – LangGraph › Agent Attributes / Configuration |  | [references/10-agent-attributes.md](references/10-agent-attributes.md) | 4 KB |
| Agent Development Framework – LangGraph › Mandatory Graph Compilation Rules (Cody / AI enforced) |  | [references/11-mandatory-graph-compilation.md](references/11-mandatory-graph-compilation.md) | 3 KB |
| Agent Memory Management | Conceptual Overview; Recommended Design Patterns for STM; Trim Messages; Delete Messages; Summarize Messages (Compress History); Long-Term Memory Strategy; Checklist; Best Practices / Anti-Patterns | [references/12-agent-memory-management.md](references/12-agent-memory-management.md) | 8 KB |
| Integration Patterns for Agents › Frontend and Agent Integration | Frontend and Agent Integration; Sync API Based Integration; Real-time Streaming (WebSocket / SSE); Async Messaging | [references/13-frontend-and-agent.md](references/13-frontend-and-agent.md) | 3 KB |
| Integration Patterns for Agents › Model Context Protocol (MCP) | Transport Layer; 1. Understand MCP Basics; 2. Set Up MCP Server; 3. Connect Agent to MCP Server; 4. Query and Process Data; 5. Maintain Context; 6. Test and Optimize; Secure MCP Server and API Access; Foundry Agents as MCP Server; RAG Implementation Using MCP | [references/14-model-context-protocol-mcp.md](references/14-model-context-protocol-mcp.md) | 9 KB |
| Integration Patterns for Agents › Agent-to-Agent Communication | Intra-Framework Communication; Recommended Design Patterns; Human-in-the-Loop (HITL) with Interrupts; Implementation Examples; Best Practices Checklist; Common Pitfalls and Tips to Avoid Them; Cross-Framework Agent Communication (A2A) | [references/15-agent-to-agent-communication.md](references/15-agent-to-agent-communication.md) | 10 KB |
| Agent Monitoring, Logging and Observability | Integration and Coverage; Metrics Tracking; Logging Standards; Tracing and Distributed Observability; Retention, Archival, and Compliance; Hosting and Deployment Considerations; Prompt Management with Langfuse; Langfuse Do’s and Don’ts; Content Externalization — What Lives Where | [references/16-agent-monitoring-logging-and.md](references/16-agent-monitoring-logging-and.md) | 8 KB |
| Error and Exception Handling | Recommended Design Patterns; Best Practices Checklist | [references/17-error-and-exception-handling.md](references/17-error-and-exception-handling.md) | 3 KB |
| Agent Deployment | Deployment Options & Key Insights; Docker Container; Azure Kubernetes Service (AKS); Azure Container Apps (ACA); Azure Functions (HTTP Triggered Agents); Azure App Service / Flask / FastAPI | [references/18-agent-deployment.md](references/18-agent-deployment.md) | 5 KB |
| Agent Inventory and Cataloging | Inventory Structure; 1. Agent Inventory; 2. Prompt Inventory; 3. Tool Inventory; Maintenance Process; 1. Registration; 2. Promotion; 3. Deprecation | [references/19-agent-inventory-and.md](references/19-agent-inventory-and.md) | 3 KB |
| Prompt Management vs Agent Management › A Critical Distinction for Reusability | A Critical Distinction for Reusability | [references/20-a-critical-distinction-for.md](references/20-a-critical-distinction-for.md) | 1 KB |
| Prompt Management vs Agent Management › Proposed Solution: A Layered Approach to Reusability |  | [references/21-proposed-solution-a-layered.md](references/21-proposed-solution-a-layered.md) | 1 KB |
| Prompt Management vs Agent Management › Understanding the Layers: Agents, Golden Prompts, and Solution-Specific Prompts | Layer 1: Agents (Reusable Code Components); Layer 2: Golden Prompts (Reusable Domain Prompts); Layer 3: Solution-Specific Prompts (Configuration Prompts) | [references/22-understanding-the-layers.md](references/22-understanding-the-layers.md) | 3 KB |
| Prompt Management vs Agent Management › The Reusability Spectrum |  | [references/23-the-reusability-spectrum.md](references/23-the-reusability-spectrum.md) | 1 KB |
| Prompt Management vs Agent Management › When to Create What? | Decision 1: Do you need a new agent?; Decision 2: Do you need a new prompt? | [references/24-when-to-create-what.md](references/24-when-to-create-what.md) | 2 KB |
| Prompt Management vs Agent Management › Recommended Approach: The Three-Tier System | Tier 1: Agent Registry; Tier 2: Golden Prompt Library; Tier 3: Solution-Specific Prompt Registry | [references/25-recommended-approach-the.md](references/25-recommended-approach-the.md) | 4 KB |
| Prompt Management vs Agent Management › The Factory Pattern: Bringing It All Together |  | [references/26-the-factory-pattern-bringing.md](references/26-the-factory-pattern-bringing.md) | 2 KB |
| Prompt Management vs Agent Management › Versioning Strategy |  | [references/27-versioning-strategy.md](references/27-versioning-strategy.md) | 1 KB |
| Prompt Management vs Agent Management › Real-World Example: Manufacturing Quality Control Platform |  | [references/28-real-world-example.md](references/28-real-world-example.md) | 3 KB |
| Prompt Management vs Agent Management › Implementation Checklist |  | [references/29-implementation-checklist.md](references/29-implementation-checklist.md) | 2 KB |
| Prompt Management vs Agent Management › Anti-Patterns to Avoid |  | [references/30-anti-patterns-to-avoid.md](references/30-anti-patterns-to-avoid.md) | 1 KB |
| Prompt Management vs Agent Management › Best Practices |  | [references/31-best-practices.md](references/31-best-practices.md) | 1 KB |
| Code Reuse and Repository Structure › Overview |  | [references/32-code-reuse-and-repository.md](references/32-code-reuse-and-repository.md) | 1 KB |
| Code Reuse and Repository Structure › Repository Organization |  | [references/33-repository-organization.md](references/33-repository-organization.md) | 3 KB |
| Code Reuse and Repository Structure › Documentation Requirements | Types of Documentation; Documentation Structure for Each Component | [references/34-documentation-requirements.md](references/34-documentation-requirements.md) | 5 KB |
| Code Reuse and Repository Structure › Code Access: How Teams Discover and Use Reusable Components | Azure DevOps-Based Discovery and Access; Long-Term Vision: Agent Marketplace | [references/35-code-access-how-teams.md](references/35-code-access-how-teams.md) | 11 KB |
| Code Reuse and Repository Structure › How to Reuse and Extend Code | 1. Using Existing Components; 2. Extending Existing Components; 3. Contributing Extensions Back; 4. Documentation Requirements for Reusability; 5. Best Practices for Reusing and Extending | [references/36-how-to-reuse-and-extend-code.md](references/36-how-to-reuse-and-extend-code.md) | 13 KB |
| Code Reuse and Repository Structure › Access Control and Permissions |  | [references/37-access-control-and.md](references/37-access-control-and.md) | 1 KB |
| Code Reuse and Repository Structure › Package Distribution |  | [references/38-package-distribution.md](references/38-package-distribution.md) | 1 KB |
| Code Reuse and Repository Structure › Dependency Management |  | [references/39-dependency-management.md](references/39-dependency-management.md) | 2 KB |
| Contribution Process › Overview |  | [references/40-contribution-process.md](references/40-contribution-process.md) | 1 KB |
| Contribution Process › Why Contribute? |  | [references/41-why-contribute.md](references/41-why-contribute.md) | 1 KB |
| Contribution Process › How Teams Can Contribute | 1. Contributing New Agents; 2. Contributing New Prompts; 3. Contributing New Tools; 4. Improving Existing Components | [references/42-how-teams-can-contribute.md](references/42-how-teams-can-contribute.md) | 8 KB |
| Contribution Process › Providing Feedback: Making Your Voice Heard | 1. User Reviews and Ratings; 2. Issue Reports (Azure DevOps Work Items); 3. Feature Requests (Azure DevOps Work Items); 4. Documentation Feedback (Wiki Comments and Work Items); 5. Communication Channels; 5. Design Discussions | [references/43-providing-feedback-making.md](references/43-providing-feedback-making.md) | 4 KB |
| Contribution Process › Communication Channels and Etiquette | Azure DevOps Work Items; Pull Requests; Team Channels | [references/44-communication-channels-and.md](references/44-communication-channels-and.md) | 2 KB |
| Contribution Process › Recognition and Incentives |  | [references/45-recognition-and-incentives.md](references/45-recognition-and-incentives.md) | 1 KB |
| Integration with the SDLC framework | Mandatory architecture decomposition (Phase 02 → Phase 03 gate); Structural rules — what Cody must enforce during implementation; Anti-pattern detection checklist (for code review) | [references/46-integration-with-the-sdlc.md](references/46-integration-with-the-sdlc.md) | 5 KB |
