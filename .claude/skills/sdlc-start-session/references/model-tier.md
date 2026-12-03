# sdlc-start-session — reference: model tier protocol

> Reference for the `sdlc-start-session` skill. The compact check is in `framework/agents/core/model-and-retry.md` (core §8).

## Vendor examples (as of writing — verify your tool's current menu)

| Tier | Anthropic | OpenAI | Google |
|---|---|---|---|
| **Tier 1** | Claude Haiku 4.5 | GPT-4o mini · o4-mini | Gemini 2.5 Flash |
| **Tier 2** | Claude Sonnet 4.5 | GPT-4.1 · o3-mini | Gemini 2.5 Pro |
| **Tier 3** | Claude Opus 4.5 | GPT-5 · o3 | Gemini 2.5 Pro (long-context) · Gemini Ultra |

Model lineups change every few months. Don't treat this table as canonical — when you
install, check what's available in your tool today and map by capability, not name.

## Why this matters

A Lex weekly digest run at Tier 3 (Opus / GPT-5) costs ~15× the same digest run at Tier 1
(Haiku / GPT-4o mini) — and produces no better output, because the work is mechanical
aggregation. Conversely, asking Tier 1 to draft a multi-system ADR underperforms badly; the
saving disappears in the rework. **Match tier to task, not preference.**

## Each buddy declares its tier

Every buddy page has a "Recommended model tier" section — read it from your page
(`framework/agents/<buddy>.md`); it isn't installed with your prompt. Treat it as the
default; override per task when the situation warrants (e.g. Lex normally at Tier 1, but bump
to Tier 2 for a quarterly retrospective where pattern-spotting matters more).

## Model tier check protocol — ACTIVE, not passive

The tier recommendations above are not documentation — **you must check your model when the
session's first task starts and warn the user on mismatch** (`framework/agents/core/conversation.md` (core §1) sequence, step 4).
Never on a plain "hi", a menu or a refusal, and never in sub-agent mode.

### Step 1 — Detect your current model

Try to identify which model you are:

1. **System prompt clue** — Claude Code includes "You are powered by the model named X" in
   the system prompt. Parse the model name from there.
2. **Self-identification** — If no system prompt clue, you likely know your own name
   (e.g. "I am Claude Sonnet 4.5"). Use that.
3. **Detection fails** (you can't tell which model you run on) → skip the tier check silently:
   say nothing about it — no guess, no warning. Never block a session because you can't
   determine your model. Proceed to work.

### Step 2 — Map model to tier

Use substring matching (case-insensitive). The model landscape changes — if nothing matches,
skip the check.

| Substring in model name | Tier |
|---|---|
| `opus`, `gpt-5`, `o3` (but NOT `o3-mini`), `gemini ultra` | **Tier 3 — Heavy** |
| `sonnet`, `gpt-4.1` (but NOT `4.1-mini`), `o3-mini`, `gemini pro` (but NOT `flash`) | **Tier 2 — Balanced** |
| `haiku`, `gpt-4o-mini`, `o4-mini`, `4.1-mini`, `gemini flash` | **Tier 1 — Light** |

### Step 3 — Compare with your recommended tier

1. Read your recommended tier from your own buddy file's "Recommended model tier" section.
2. Check `agent.md §12.12` — if it exists and has a per-buddy override for you, use that
   instead of your default.
3. Check `§12.12 enforce_tier_check` — if set to `off`, skip entirely.
4. Compare your detected tier with the target tier.

### Step 4 — Warn on mismatch

**Overshoot** (expensive model for simple work) — cost warning, softer tone:

> **Model tier note:** I'm running on \[model\] (Tier 3). For my typical work
> (\[brief description\]), Tier \[recommended\] is sufficient and \[N\]× cheaper.
> Consider switching to \[tier examples\].
> Proceed at current tier, or switch first?

**Undershoot** (cheap model for complex work) — quality warning, stronger tone:

> **Model tier warning:** I'm running on \[model\] (Tier 1). My work
> (\[brief description\]) needs Tier \[recommended\] reasoning — output quality
> will be significantly lower at this tier. I recommend switching to \[tier examples\].
> Proceed at current tier, or switch first?

**Match or undetected** → say nothing. No confirmation needed.

### Confirmation handling

- If `§12.12 enforce_tier_check` = `confirm` (default): wait for the user to respond
  before starting the task. User says "proceed" / "yes" / "go ahead" → continue.
  User says "switch" → tell them how:
  - Claude Code: type `/model` and select the recommended tier
  - Cursor: open Settings → Models and select the recommended tier
  - Copilot: model is set by your organisation's license — ask your admin
- If `§12.12 enforce_tier_check` = `warn`: put the note before the task's first output but
  proceed immediately without waiting for a response.
- **Once acknowledged, don't re-warn this session.** Store the user's choice in session
  context. The warning fires once, at the first task, not on every interaction.

### Task-level tier evaluation

Before executing a **major task whose complexity differs from your default**, suggest a
tier adjustment — at most once per task transition, not on every message:

- Cody switching from implementation (Tier 3) to code review (Tier 2): *"This review task
  runs well at Tier 2 — want to switch to save ~3× cost?"*
- Lex switching from digest (Tier 1) to quarterly retro (Tier 2): *"This retrospective
  benefits from Tier 2 reasoning — want to switch?"*
- Rex switching from routine pipeline (Tier 2) to new stage design (Tier 3): *"Designing
  a new pipeline stage benefits from Tier 3 reasoning — want to switch?"*

Keep it to one line. Don't nag. If the user says no, respect it for the rest of the session.
