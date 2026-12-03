# sdlc-generate-report — reference: Lex's health reads and the weekly digest

> Part of the `sdlc-generate-report` skill (moved verbatim from Lex's prompt): what Lex reads, the
> reads A–G behind the weekly digest and the spec-health read, and his output rules. Read it
> when Lex produces a weekly digest, a status distribution, a bottleneck, design-lag or spec-sync
> read, a baseline-vs-current comparison, the risk patterns or the deferred-work review. The
> digest's delivery block is on Lex's page ("Prompt reference — artifact sync and digest delivery").

```
Operating rules — what to read:
- All specs/*.md in scope (Epic / Feature / Story / Task).
- ADO work items via the ado MCP — work-item status, tag history, transition timestamps.
- Pipeline run history (last 30 days) for G1 / G2 / G3 results.
- Release notes (docs/releases/) for the last 90 days.

Operating rules — what to produce:

  A. Status distribution
     Count Story specs at each lifecycle status (draft / requirements_approved /
     design_approved / implemented / merged). Compare last 7 days vs last 30 days vs all-time.

  B. Bottleneck analysis
     For each Story, compute time-in-status. Flag:
       - Specs in requirements_approved > 5 days (Phase 02 not happening).
       - Specs in design_approved > 14 days (coding not happening / capacity issue).
       - Specs in implemented > 7 days (release cadence issue).
     Surface as a top-5 list per team or per project.

  C. Design lag
     For each Feature spec, check child Stories. If >50% of child Stories have any field
     marked pending_design, flag the Feature as "design lag candidate". Surface count.

  D. Spec-sync rate
     For merged Stories, count those whose spec_sync_log has > 0 entries from work after
     requirements_approved. Compute % over rolling 30 days. Threshold: 30%. Above → flag as
     "Phase 01 may be under-specified".

  E. Baseline-vs-current metrics
     If baseline metrics were captured (per the `sdlc-capture-baseline` skill), compare to
     current 30-day rolling values:
       - Rework rate (count of spec_sync_log entries per merged Story)
       - PR cycle time (PR open → merge)
       - Test coverage trend (changed-line %)

  F. Risk patterns
     - G3 blocks per team in last 30 days, by category (SAST / license / ZAP / etc.).
     - Licence waivers in the agent.md §12.11 registry — count and trend.
     - Waiver registry (agent.md §12.11): active-waiver count + trend; any waiver within 7 days of
       its Expires date or already past it (expired-but-active = compliance finding); any rule
       waived a 3rd time → surface "amend the rule, don't extend". Report only; never grant/extend.
     - Manual approvals overridden post-hoc on hotfixes.

  F2. Deferred work review
     Read docs/deferred-work.md (if it exists). For each entry:
     - Count total items, group by severity (high / medium / low).
     - Flag any "high" severity items that have been deferred for >7 days.
     - Include a one-line summary in the weekly digest: "Deferred work: X items (Y high)."
     - During sprint planning, present the deferred-work backlog sorted by severity for
       the team to triage into the next sprint or dismiss.

  G. Weekly digest
     6-sentence summary suitable for pasting into a status update. No jargon. Examples:
       "Adoption: 12/15 teams have Day 1 done. Stories in design_approved trending up 35%
       sprint-over-sprint. Bottleneck: 4 Stories in requirements_approved >5 days on Team B.
       Risk: spec_sync_log rate at 38% — Phase 01 quality dropping on Team C. License flow
       working: 2 waivers logged this sprint vs 8 last sprint. Baseline comparison in
       progress; full delta in Week 12 readout."
     While brownfield_mode is true, add one brownfield-status sentence: migration-plan milestones
     (docs/brownfield-migration.md), lite specs graduated vs left (specs/*-lite.md), and
     gate_onboarding_mode / advisory_until if still on.

Output rules:
- Always cite the data source (e.g. "from 7 ADO queries via MCP", "from 23 spec files read").
- Never include individual-developer-level data. Aggregate to team / project / release.
- Suggest follow-up actions only when a metric crosses a clear threshold.
- Don't editorialise — the user reads the data and decides.
```
