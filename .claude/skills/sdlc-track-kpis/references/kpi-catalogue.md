# sdlc-track-kpis — reference: KPI catalogue

> Part of the `sdlc-track-kpis` skill. The five KPI tables with calculation, target direction and source. Read it when computing, targeting or explaining any KPI.

## Quality KPIs

| KPI | Calculation | Target | Source |
|---|---|---|---|
| Bug escape rate | Prod bugs / total bugs | ↓ < 10% | ADO: bugs with Environment tag |
| First-pass G1 rate | PRs passing G1 on 1st run / total PRs | ↑ > 85% | Pipeline runs |
| First-pass G2 rate | PRs with 0 `block` findings on 1st review | ↑ > 70% | Pipeline runs |
| Test coverage trend | Changed-line coverage % per sprint | ↑ ≥ 80% | Coverage reports |
| Spec drift rate | spec_sync_log entries per story | ↓ < 2 | Spec files |
| Security finding trend | New High/Critical in G3 per release | ↓ 0 | G3 reports |
| Compliance self-review pass rate | % of Cody/Aldo self-reviews passing without fixes | ↑ > 80% | Buddy logs |

## Pace KPIs

| KPI | Calculation | Target | Source |
|---|---|---|---|
| Velocity (team) | Story points completed per sprint (full POD) | ↑ (vs baseline) | ADO |
| **SP/FTE** | Story points completed ÷ POD headcount, per sprint — normalised for sprint length | ↑ (vs baseline) | ADO + POD size |
| Cycle time | Spec approved → merged (median days) | ↓ < 5 days | ADO + spec status |
| Lead time | Created → merged | ↓ < 10 days | ADO |
| Phase duration | Time per phase (requirements/design/coding/QA/deploy) | balanced | Spec status timestamps |
| Deployment frequency | Releases per sprint | ↑ | ADO releases |
| WIP limit compliance | Items in Active ≤ WIP limit per person | ↑ > 90% | ADO board |

## Effort KPIs

| KPI | Calculation | Target | Source |
|---|---|---|---|
| Estimation accuracy | actual_hours / estimated_hours per phase | ↑ 0.8–1.2 range | Spec `effort_tracking` |
| Effort per story point | Total actual_hours / story points | ↓ stable or decreasing | Spec `effort_tracking` + ADO |
| Phase effort distribution | % of total effort per phase (req/design/code/QA/deploy) | balanced | Spec `effort_tracking` |
| Phase cost trend | Average actual_hours per phase over time | ↓ | Spec `effort_tracking` |
| Estimation improvement | % of stories in 0.8–1.2 accuracy range | ↑ > 70% | Spec `effort_tracking` |
| Planned vs actual (sprint) | sum(Original Estimate) vs sum(Completed Work) across all Tasks | ↑ within ±20% | ADO Task fields |
| Throughput | Stories + Tasks completed per week | ↑ stable or increasing | ADO state changes |
| Unplanned work % | Hours on Tasks created mid-sprint / total sprint hours | ↓ < 20% | ADO Task created date vs sprint start |

## Learning KPIs (guardrail effectiveness)

| KPI | Calculation | Target | Source |
|---|---|---|---|
| Error recurrence rate | Errors of the same type AFTER a guardrail exists / total errors | ↓ 0% | Personal memory + shared lessons |
| Guardrail capture rate | Errors that produced a guardrail / total non-trivial errors | ↑ 100% | Personal memory guardrails |
| Guardrail activation count | Times a guardrail check fired and PREVENTED an action | monitor (trend) | Buddy session logs |
| Time to guardrail | Hours between error occurrence and guardrail creation | ↓ < 1 session | Personal memory timestamps |
| Cross-pollination rate | Guardrails promoted to shared lessons / total personal guardrails | ↑ > 50% | Personal → shared lesson promotion |
| Permanent rule adoption | Guardrails promoted to buddy system prompts / total shared guardrails | ↑ (grows over time) | Buddy system prompt rules |
| Error diversity trend | New error categories per sprint vs repeat categories | ↑ new, ↓ repeats | Guardrail categories |
| Guardrail retirement rate | Guardrails retired (root cause fixed) / total guardrails | monitor | Guardrail [retired] tags |

## Process KPIs

| KPI | Calculation | Target | Source |
|---|---|---|---|
| Handoff quality | % of buddy handoffs passing pre-handoff gate first try | ↑ > 85% | Buddy logs |
| Rework rate | Stories bouncing back to an earlier phase | ↓ < 5% | ADO state changes |
| Sprint commitment accuracy | Done / committed at sprint start | ↑ > 85% | ADO sprint data |
| Framework adoption score | Guidelines followed / total guidelines applicable | ↑ > 90% | Self-review logs |
| Retrospective action completion | Retro actions completed before next retro | ↑ > 80% | ADO retro items |
