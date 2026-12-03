# Brownfield Assessment — Missing Requirements

> **Status: draft** · Written by Lex (2026-12-02) · Blocks Phase 0A of the brownfield assessment
> (`sdlc-assess-brownfield`). The assessment cannot be finished until the ❌ items below are closed.

## Why the assessment is blocked

Phase 0A starts with an ADO inventory (Epics, Features, Stories, Bugs). The ADO MCP server is not
configured, so there is no inventory and no finished assessment. The ADO project must never be guessed.

## Missing requirements

| # | Requirement | Where | Status | Owner | Done when |
|---|---|---|---|---|---|
| 1 | ADO organization URL | `framework/agent.md` §12.1 `ADO organization` | ❌ `<replace>` | Dev Lead | Real URL, e.g. `https://dev.azure.com/<org>` |
| 2 | ADO project name | `framework/agent.md` §12.1 `ADO project` | ❌ `<replace>` | Dev Lead | Exact project name set |
| 3 | ADO work-item filter (area path and/or tags) | `framework/agent.md` §12.1 | ❌ `<replace or leave blank>` | Dev Lead | Set, or deliberately left blank (whole project queried) |
| 4 | ADO MCP server registered (`@azure-devops/mcp`, `--authentication azcli`) | `.mcp.json` (missing); `project-setup.json` `mcp_servers` is `{}` | ❌ | Dev Lead (Lex guides) | `.mcp.json` exists and "list my stories" works in the configured project |
| 5 | `ado_mcp_project` environment variable | MCP config / environment | ❌ not set | Dev Lead | Variable matches the §12.1 ADO project |
| 6 | Azure CLI installed and logged in to the right tenant | `az --version`, `az account show` | ❓ not checked | Dev Lead | Both commands succeed |
| 7 | Domain description | `framework/agent.md` §12.1 `Domain` | ❌ `<replace>` | Dev Lead | e.g. "Digital banking microservices (Java / Spring Boot)" |
| 8 | Primary contacts (Tech Lead, Architect, PM) | `framework/agent.md` §12.1 | ❌ `<handle>` | Dev Lead | Handles filled. The Tech Lead is needed to approve lite specs |
| 9 | Remote `repo_url` | `project-setup.json` | ❌ empty | Dev Lead | URL set, so teammates can import the setup |

## Not blocking, but open

- A table in §12 still holds a `<replace>` row. A pass through §12 will show which section.
- The external skills table in §12.16 holds only the template row. Fine unless external skills are wanted.
- The Phase 0B audits will pre-fill §12.2–12.5, §12.9, §12.15 and `product-context.md`. They are not yours to fill by hand.

## Not yet produced (created by the assessment itself)

`docs/brownfield-migration.md` · `docs/codebase-map.md` · `docs/test-relocation-plan.md` ·
`docs/metrics/baseline-report.md` · gap reports · lite specs (`specs/` is empty)

## Fallback if ADO is unavailable

The code-side audits (codebase map, gap reports, test and pipeline reads) can run now. The ADO inventory
is then recorded as an open ❌, and the assessment cannot be marked official until it is closed.

## Order to close

1. Fill items 1–3, 7 and 8 in §12.1.
2. Run items 4–6, re-running setup (update) if needed, and verify with a live "list my stories".
3. Tell Lex "ADO is ready". Lex resumes at Phase 0A.

## Revision History

| Rev | Date | Author | Summary of changes |
|-----|------|--------|--------------------|
| 1.0 | 2026-12-02 | Lex + Dev Lead | Initial version — requirements missing before Phase 0A can run |
