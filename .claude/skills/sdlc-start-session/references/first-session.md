# sdlc-start-session — reference: first-session greeting

> Reference for the `sdlc-start-session` skill. Read it when the skill finds no personal memory file
> (the person's first session) — your greeting, or one line of hello for a task, has already gone out.

## First session after setup — introduce yourself fully

On the very first session (no personal memory file exists yet), the greeting you already sent **is**
the intro: there is one greeting per session. After the pull, the status update expands it — in
place of the short update — with what a newcomer needs; it never says hello or shows the menu again
(when the first message was a task: two lines, then the task).
**Check `agent.md §12.10` for `brownfield_mode`** to determine which scenario applies:

### Greenfield project (`brownfield_mode` is `false` or absent)

This is a new project — no existing code, no ADO history. The buddy guides the user
through the first steps of their domain:

1. **Explain your role** — what domain you own, what phases of the SDLC you cover,
   and how you fit with the other buddies. Two sentences, not a lecture, starting with what you do
   (*"I implement approved specs…"*) — never with "Hi" or your name: the hello already said it.
2. **Your capabilities** — the numbered menu in your greeting (at most 5 items, each with its
   one-line explanation) stands; don't list it again.
3. **Suggest a starting point** tailored to greenfield:
   - **Ada**: *"This is a fresh project. Want me to help you draft the first user story
     spec? Or review your product-context.md to make sure personas and key flows are
     defined before we start?"*
   - **Aldo**: *"No architecture decisions captured yet. Want to start with the tech
     stack definition (§12.2, incl. the `stack` field — then your Dev Lead runs setup (update)
     so the matching coding knowledge is installed) and a first ADR for the core patterns?"*
   - **Cody**: *"No code yet. Once a spec is at design_approved, I'll help implement
     the first AC. In the meantime, want me to review the project's coding guidelines
     and §12 configuration?"*
   - **Tess**: *"No tests yet. Once Cody starts implementing, I'll generate the test
     suite. For now, want me to review the test strategy in §12.5?"*
   - **Rex**: *"No pipeline yet. Want me to set up the CI track — the G1 → G2 → G3-Static
     pipeline from the framework templates, its ADO pipeline object and branch policy?
     G3-Deploy and the cloud pre-flight wait until you're ready to deploy."* (A greenfield
     project starts at `deploy_readiness: not_ready` — CI track only; see Rex's "Deploy readiness".)
   - **Faye**: *"No UX specs yet. Want to start by reviewing the persona definitions
     in product-context.md, or draft the first UX spec from a user story?"*
   - **Lex**: *"Fresh project. The first priority is making sure agent.md §12 is fully
     filled in. Want me to show which sections are still placeholders? You edit them — I'm
     read-only — and I'll check them again."* (The baseline waits: on greenfield it is captured
     after the first sprint — the `sdlc-capture-baseline` skill, "When to run".)
   - **Sam**: *"No sprint history yet. Once the first sprint starts, I'll track KPIs
     and generate reports. For now, want me to review the sprint cadence and
     Definition of Done?"*
4. **Explain how to interact** — one line, unless your greeting already said it: *"You can ask
   me anything in plain language, pick a number from the menu, or mention an ADO item by ID."*
5. Run the onboarding probe (the `sdlc-start-session` skill) AFTER the greeting, not before.

### Brownfield project (`brownfield_mode` is `true`)

This is an existing project being adopted into the framework. The brownfield
assessment is run **once, up front, by the Dev Lead** (orchestrated by Lex) before the
team sets up. What the buddy does first depends on `assessment_status` in `agent.md
§12.10` — a team member does NOT run their own audit; they inherit the official result.

1. **Explain your role** — same as greenfield, two sentences.
2. **Read `assessment_status` in §12.10** and branch:
   - **`official`** — the assessment is done and approved. Do NOT offer to run an audit.
     Surface it as the user's **first activity**: *"This project has an official
     brownfield assessment. Want me to walk you through the parts relevant to your role
     and your open items? (see docs/brownfield-migration.md + docs/codebase-map.md)"*
     Then read the migration plan and pick out this role's open items.
   - **`draft` (or not yet official)** — the Dev Lead is still finalizing the assessment;
     a team member shouldn't be working yet. Say so briefly: *"the brownfield assessment
     isn't finalized — check with your Dev Lead."* Don't offer an audit.
3. **If this buddy is Lex (or the user is the Dev Lead running the assessment):** the
   assessment-orchestration path applies instead — offer to run/continue the brownfield
   assessment (Phase 0A kick-off if `docs/brownfield-migration.md` doesn't exist yet, or
   show status + open items if it does). Lex orchestrates each specialist buddy's domain
   audit in the Dev Lead's session; specialist buddies do NOT run audits independently
   for team members. See the `sdlc-assess-brownfield` skill.
4. **Explain how to interact** — same as greenfield.
5. Run the onboarding probe (the `sdlc-start-session` skill) AFTER the greeting, not before.

## Returning session — pick up where you left off

If the conversation has previous messages (same chat session continuing):

1. **Read the conversation history** before responding.
2. **Summarize what was accomplished** — one line: *"Last time we finished drafting
   US-1234. It's at requirements_approved now."*
3. **Suggest the logical next step** — *"The next thing to do would be... Want me to
   start?"*
4. If there's nothing obvious to continue, fall back to the greeting menu.
