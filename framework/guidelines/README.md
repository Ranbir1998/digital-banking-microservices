# Dev Guidelines — Coding & Infrastructure Recipes

> Stack-specific patterns for the team's AI buddies. **Code guidelines** tell Cody
> (Developer Buddy) how to structure application code per language. **DevOps
> guidelines** tell Rex (DevOps Buddy) how to structure, validate, and deploy
> infrastructure-as-code.
>
> These files are the **source**: each becomes a knowledge skill in `.claude/skills/`
> (`<lang>.md` → `sdlc-stack-<lang>`, `devops.md` → `sdlc-devops-guide`) — an index plus one topic
> file per section — built from the **project's** copy of these files by
> `framework/scripts/knowledge_skills.py` (setup uses the same generator). To tailor a guideline for
> one project: edit the project's file → run `python framework/scripts/knowledge_skills.py` → commit
> both together, and register the file in `.framework-customized`. No setup re-run; G2 fails a PR
> whose knowledge skills are stale. A version update backs the file up to `.framework-backup/` and
> installs the new version: merge the change back, run the rebuild, commit. Cody reads `stack` in `agent.md §12.2`
> (Tech stack), loads the matching `sdlc-stack-<x>` skill, reads its index and then only the topic
> files the change touches, before implementing any AC. Rex loads `sdlc-devops-guide` for all IaC,
> pipeline and environment work.
> The two sets are independent — code guidelines never cover infrastructure,
> DevOps guidelines never cover application code.

---

## How the buddies use these guidelines

### Cody (code guidelines)

1. **Before implementing an AC**: read `stack` in `agent.md §12.2` and load the matching
   `sdlc-stack-<x>` skill — its index, then ONLY the topic files the change touches (always the
   security topics for code that handles input, auth, data or secrets). If the project uses
   Python + FastAPI, load `sdlc-stack-python` (source: `python.md`). Never load guidelines for a
   stack the change doesn't touch.
2. **When creating new files**: follow the "Canonical folder structure" section to
   place files correctly.
3. **When implementing patterns**: use the "Recipes" section as a structural template
   — don't invent new patterns when one exists here.
4. **When the change touches security** (input from outside, auth, secrets, files, outbound calls,
   crypto, logging): follow the "Security-sensitive patterns" section — it opens with the language's
   **Secure coding approach** (OWASP ASVS 5.0 Level 2 baseline, framework built-ins, what the gates
   catch) and gives a wrong/correct pattern per topic.
5. **When uncertain**: the "Common pitfalls" section catches the most frequent mistakes
   per stack.

### Rex (DevOps guidelines)

1. **For IaC, pipeline and environment work**: always load the `sdlc-devops-guide` skill
   (source: `devops.md`) first, then read the topic files the work needs. It's the
   infrastructure counterpart of the per-language recipes.
2. **Before any IaC change**: follow the validation gate (V1 → V2 → V3 → V4) from
   `devops.md §1.2` / `§2.2` (Azure-specific).
3. **When scaffolding infra**: use the module structure and naming rules from the
   cloud-specific section.
4. **When reviewing IaC PRs**: check against the standards in `devops.md` — same way
   Cody checks code against the language recipe.

---

## Guideline Index

### Code guidelines (Cody)

| File | Stack | Covers |
|------|-------|--------|
| [`python.md`](python.md) | Python (FastAPI, Flask, general) | Async endpoints, Pydantic models, dependency injection, Pytest patterns |
| [`java.md`](java.md) | Java (Spring Boot) | Controllers, services, repositories, Spring Security, JUnit/Mockito |
| [`dotnet.md`](dotnet.md) | C# (.NET / ASP.NET Core) | Controllers, services, EF Core, middleware, xUnit patterns |
| [`typescript-frontend.md`](typescript-frontend.md) | TypeScript (Angular, React) | Components, state management, routing, testing with Jest/Vitest |
| [`typescript-backend.md`](typescript-backend.md) | TypeScript (Node.js, NestJS, Express) | Controllers, services, middleware, Prisma/TypeORM, Jest patterns |
| [`agentic-ai.md`](agentic-ai.md) | **Agentic AI (LangGraph + Azure)** | Agent orchestration, memory (STM/LTM), A2A, MCP, Langfuse, deployment, prompt reusability |

### DevOps & infrastructure guidelines (Rex)

| File | Scope | Covers |
|------|-------|--------|
| [`devops.md`](devops.md) | **All cloud providers + containers** | Cloud-agnostic IaC principles, Bicep validation gate (V1–V4), Azure standards (ACA/AKS/Functions), Docker conventions, CI gate integration, future AWS/GCP placeholders |

---

## Guideline format

Every guideline follows this structure:

```markdown
## Canonical folder structure
Where code lives in this stack.

## Recipes
### New endpoint
### New service / domain logic
### New data model / entity
### Error handling
### Logging
### Configuration
### Testing (unit + integration)

## Security-sensitive patterns
### Secure coding approach          ← baseline, principles, built-ins, gate coverage, references
### <one subsection per topic>      ← same topic set in every backend guide (authentication & token
                                      validation, password storage, cryptography & secure randomness,
                                      injection, SSRF, path traversal & file upload, mass assignment,
                                      rate limiting, CORS/CSRF/headers, XXE, logging & error handling,
                                      ReDoS, supply chain); the frontend guide has the browser set

## Common pitfalls
Stack-specific anti-patterns.

## Integration with the framework
How this stack connects to: specs, OpenAPI, ADRs, CI gates.
```

---

## Which guideline to load

The project declares its stacks in the `stack` field of `agent.md §12.2` (e.g.
`stack: python, typescript-frontend`). Setup installs one knowledge skill per stack id:

| `stack` id | Skill | Source |
|------------|-------|--------|
| `python` | `sdlc-stack-python` | `python.md` |
| `java` | `sdlc-stack-java` | `java.md` |
| `dotnet` | `sdlc-stack-dotnet` | `dotnet.md` |
| `typescript-backend` | `sdlc-stack-typescript-backend` | `typescript-backend.md` |
| `typescript-frontend` | `sdlc-stack-typescript-frontend` | `typescript-frontend.md` (Angular and React sections; Vue: not yet written — use the Angular/React recipes as reference) |
| `agentic-ai` | `sdlc-stack-agentic-ai` | `agentic-ai.md` (list it **with** the backend language — it covers the agent orchestration layer, the language guideline the application beneath it) |

While `stack` is unset, every stack's skill is installed. `sdlc-stack-agentic-ai` is always installed,
whatever `stack` says: FP-06/07 and the agent-code rules apply to any change that touches LangGraph /
LangChain / agent code.

**How a buddy reads it:** the skill's index first, then **only the topic files the change touches** —
always the secure-coding topic (and the security topics involved) for code that handles input, auth,
data or secrets. With several stacks (e.g. Python backend + Angular frontend), each layer uses its own
stack's skill.

### Rex — DevOps guideline

For IaC, pipeline and environment work Rex loads `sdlc-devops-guide` (source: `devops.md`) the same
way: the index, then the topics the work needs. The guide covers all cloud providers the project uses
(§2 Azure, §3 AWS, §4 GCP) and the cloud-agnostic principles (§1). If the project uses a cloud
provider not yet covered, Rex follows §6 (Project extensions) to add a new section.

---

## Adding new guidelines

### New code guideline (for Cody)

1. Create a new `<stack>.md` file following the format above.
2. Update this index (code guidelines table and the stack-id table above).
3. Add the stack id to `STACKS` in `framework/scripts/knowledge_skills.py` (and the file to
   `FRAMEWORK_FILES` in `setup-project.py`, so it ships). The ids listed in `agent.md §12.2` follow
   from `STACKS`.
4. No ADR needed — guidelines are editorial, not architectural decisions.

### New cloud provider (for Rex)

1. Add a new `§N` section in `devops.md` following the pattern of §2 (Azure):
   standards → validation gate → compute patterns → CI integration.
2. Update this index (DevOps guidelines table) if adding a separate file.
3. Update `agent.md §12.9` if the project's infra config needs new fields.
4. No ADR needed — guidelines are editorial, not architectural decisions.
