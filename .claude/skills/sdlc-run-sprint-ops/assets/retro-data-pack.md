<!-- Asset of the sdlc-run-sprint-ops skill — pre-retro data pack template. Copy everything below this line to `docs/metrics/sprint-<N>-retro-pack.md` and fill it. -->

# Sprint <N> — Retrospective Data Pack

## What the numbers say

### Went well ✅
- Velocity up 12% vs baseline (38 → 42 pts)
- Bug escape rate: 0 prod bugs this sprint
- G1 first-pass rate: 91% (up from 78% last sprint)

### Needs attention ⚠
- 3 stories bounced back from QA to coding (rework rate: 7%)
  - US-1234: missing edge case in spec (spec drift)
  - US-1238: integration test failures on auth module
  - US-1242: API contract mismatch
- Average cycle time for Design → Coding: 3.2 days (longest phase)
- Playwright E2E test suite runtime: 14 min (up from 9 min — growing)

### Patterns from buddy observations
- _lessons/auth-module.md: "OIDC state validation needs explicit test for
  concurrent sessions" — surfaced 3 times this sprint
- Cody's compliance self-review: 4 of 6 PRs needed fixes before passing
  → most common issue: missing error handling for edge cases
- Aldo flagged 2 ADRs that were approved without alternatives section

### Suggested discussion topics
1. Edge case coverage in Phase 01 specs — 3 rework items traced to missing edge_cases
2. Design phase bottleneck — stories queue for 3+ days waiting for Aldo review
3. E2E test runtime growing — discuss test parallelisation or selective runs
