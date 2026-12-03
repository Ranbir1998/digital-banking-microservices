<!-- Asset of the sdlc-track-kpis skill — Productivity Gain report template. Copy everything below this line to `docs/metrics/productivity-gain-<period>.md` and fill it. -->

# Productivity Gain — <Project Name>  ·  <period> vs baseline

Baseline: SP/FTE = <b> (sprints <X>–<Y>, POD <n>)   |   Now: SP/FTE = <c> (POD <m>)

## Headline

**Productivity <±X>% vs baseline** (SP/FTE <b> → <c>).  Verdict: **genuine gain** (FP confirms) /
**watch — possible SP inflation** (SP ↑ but FP flat) / **early dip** (learning curve, expect recovery).

## Productivity & flow (vs baseline)

| Metric | Baseline | Now | Δ | Read |
|---|---|---|---|---|
| **SP/FTE** (normalised velocity) | <b> | <c> | ↑ X% | the headline productivity signal |
| Cycle time (median) | 9.2 d | 4.8 d | ↓ 48% | faster idea→merge |
| Lead time (median) | 18 d | 9 d | ↓ 50% | |
| PR merge time | 26 h | 5 h | ↓ 81% | review no longer the bottleneck |
| Rework rate | 15% | 3% | ↓ 80% | the biggest ROI lever |
| Defect-escape rate | 28% | 8% | ↓ 71% | fewer prod fixes = reclaimed capacity |
| Defect-detection phase | mostly QA/prod | mostly spec/design | shift-left | catching defects cheap |

## Throughput & stability (DORA — guards against "false speed")

| Deploy freq · Lead time · Change-fail · MTTR | Baseline | Now | Trend |

## Genuine gain vs inflation (optional — needs FP counting)

SP ↑ **and** FP ↑ → genuine gain.  SP ↑ / FP flat → story-point inflation (investigate).
SP flat / FP ↑ → under-estimating (re-calibrate).  Both ↓ → productivity drop (root-cause).

## Journey view

<SP/FTE per sprint, baseline line + actual line — the shared trend for leadership>

## Notes

- **Learning curve:** expect a dip in sprints 1–3 during adoption; recovery by sprint 4–6. Don't read an
  early dip as failure.
- **Attribution:** to isolate framework value from AI-tool value, compare two teams on the same AI tool —
  one with the framework, one without (feeds L3 Value Attribution in the `sdlc-generate-report` skill).
- Never fabricate. If SP/FTE can't be normalised (POD size unknown for a sprint), say so.
