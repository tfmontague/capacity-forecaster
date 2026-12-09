# PRD: Implementation Capacity Forecaster

> Independent portfolio project built with synthetic data. Not affiliated with or endorsed by any employer or client.

## 1. Document information

| Field | Value |
| --- | --- |
| Product | Implementation Capacity Forecaster |
| Author | Topaz Montague |
| Status | Approved |
| Version | 1.0 |
| Last updated | December 8, 2026 |
| Related | [Case study](case-study.md) · [Evaluation results](evaluation.json) · [Code](../) |

## 2. Summary

Implementation leaders staff go-live teams from last year's spreadsheet and gut feel, so demand spikes in January and July arrive as surprises. This product forecasts the next six months of go-lives by work type, converts them into consultant hours and headcount, and shows the gap against the current team as a range, not a single number. The goal is to make staffing decisions two to three months earlier.

## 3. Problem statement

- **Who:** directors and managers who run implementation teams for a B2B software company, and the resource managers who plan their capacity.
- **Evidence (simulated discovery, drawn from the author's experience leading implementation teams):** staffing reviews look backward at last quarter, not forward. Peaks cluster at the start of each half-year when clients launch new initiatives. Leads learn about a shortfall once go-live dates are already committed.
- **Cost of doing nothing:** missed or slipped go-lives, consultant overtime and burnout in peak months, and idle capacity in quiet months that nobody planned to use.

## 4. Goals and non-goals

**Goals** (each tied to a metric in section 12)
- G1. Leaders see a staffing shortfall at least 8 weeks before the month it hits.
- G2. Forecast error in consultant hours beats the "same month last year" baseline.
- G3. The forecast's range is trustworthy: the actual lands inside the 80% range about 8 months in 10.

**Non-goals**
- Scheduling individual consultants or assigning projects.
- Forecasting sales pipeline or contract signatures. Inputs start at committed go-lives.
- Replacing a resource management system.

## 5. Users and personas

| Persona | Role | Goal | Pain point | Decision they make |
| --- | --- | --- | --- | --- |
| Olivia | Director of Implementation | Hit go-live dates without burning out the team | Finds out about peaks when it is too late to hire | Approve hiring, contractors or date moves |
| Marcus | Resource and PMO manager | Keep utilization healthy across the year | Builds the forecast by hand in a spreadsheet every quarter | Rebalance assignments and timelines |
| Priya | Senior implementation consultant | Sustainable workload | Back-to-back go-lives in January and July | Raise capacity risks early |

## 6. User stories

- US-1. As Olivia, I want to see next six months' staffing need against my current team, so that I can act on a shortfall before it happens. Priority: Must
- US-2. As Marcus, I want to change the effort assumptions per work type, so that the forecast matches how my team really works. Priority: Must
- US-3. As Olivia, I want to know why the forecast looks the way it does, so that I can defend a hiring request to my VP. Priority: Must
- US-4. As Marcus, I want to plan to a busy month rather than an average month, so that we are not short-staffed half the time. Priority: Should
- US-5. As Olivia, I want to see how accurate the forecast has been, so that I know how much to trust it. Priority: Should
- US-6. As Marcus, I want to exclude a work type, so that I can plan for a sub-team. Priority: Could

## 7. Decision record

| Option | Value to users | Effort | Risk | Decision |
| --- | --- | --- | --- | --- |
| A. Same month last year (spreadsheet rule, no AI) | Low: misses growth, no range | Low | High: looks precise, is not | Rejected; kept as the baseline every model must beat |
| B. Holt-Winters exponential smoothing per work type | Medium | Low | Medium: hard to explain why | Rejected: similar accuracy, weaker explanation |
| C. Trend + month regression per work type (v1) | Medium: explainable | Low | Medium: learns each calendar from little data | Built as v1; replaced after backtest (section 18) |
| D. Shared-season regression across work types (v2) | High: explainable, most accurate in hours | Low | Low | **Chosen**: best hours error in backtest, and its two drivers (growth, calendar) explain in one sentence each |
| E. Buy a resource management tool | Medium | High | Medium: long procurement | Out of scope for this release |

- **Criteria, in order:** error in consultant hours on a rolling backtest; can a director explain the result to their VP; build effort.
- **What would reopen this decision:** a new work type with its own calendar; more than 5 years of history, which would support a richer model; error in hours above 20% for two consecutive quarters.

## 8. Functional requirements

| ID | Requirement | Story | Priority | Acceptance criteria |
| --- | --- | --- | --- | --- |
| FR-1 | Show a 6-month forecast of consultants needed per month next to the current team size | US-1 | Must | Given a team size of 28, when the app loads, then a chart shows past need, forecast need per month for 6 months, and a line at 28 |
| FR-2 | Flag months where need exceeds the team | US-1 | Must | Given any month where need exceeds the team by more than 0.5 consultants, then the app names the first such month and the size of the gap |
| FR-3 | Editable effort assumptions | US-2 | Must | Given the user changes hours per go-live for any work type, when they leave the field, then every number on the page updates within 2 seconds |
| FR-4 | Plain-language drivers | US-3 | Must | Given the forecast, then the page states yearly growth per work type and the busiest and quietest months, each as a percentage |
| FR-5 | Planning basis toggle | US-4 | Should | Given "Busy month (80% high end)" is selected, then gaps are calculated from the high end of the 80% range, and the help text says this means being short about 1 month in 10 |
| FR-6 | Accuracy panel | US-5 | Should | Given the user opens "How accurate is this?", then they see each model's error in consultant hours and the 80% range coverage, labeled as evaluation on synthetic data |
| FR-7 | Work type filter | US-6 | Could | Given a work type is removed, then all figures exclude it; given none are selected, then the app asks for at least one |

## 9. AI requirements

| Area | Requirement |
| --- | --- |
| Approach | Poisson regression with a level and growth rate per work type and one calendar pattern shared by all types (option D) |
| Inputs and outputs | In: 48 months of go-lives by work type. Out: expected go-lives per type per month for 6 months, with an 80% range |
| Data | Synthetic, from `data/generate_data.py`: trend, yearly seasonality and Poisson noise for 4 work types. No real data |
| Quality bar | On a 4-window rolling backtest, error in consultant hours (WAPE) lower than the baseline's; 80% range contains the actual 75 to 85% of the time |
| Explainability | Every forecast is explained by two drivers in plain language: growth per work type and the shared calendar effect per month |
| Human in the loop | The tool recommends; the director decides on hiring, contractors or date moves. Effort assumptions are always editable |
| Fallback | If fewer than 24 months of history exist, show the same-month-last-year baseline with a note that the model needs more history |
| Speed and cost | Page updates in under 2 seconds. No API calls, so no per-use cost |
| Evaluation | `evaluate.py` runs the single holdout and the rolling backtest and writes `docs/evaluation.json`; rerun on every model change |

## 10. Non-functional requirements

- **Privacy and security:** synthetic data only; no personal data; no API keys.
- **Accessibility:** readable contrast; numbers shown in a table as well as the chart; plain language.
- **Performance:** first load under 5 seconds once the app is awake.
- **Compliance awareness:** a real deployment would read go-live data from a project system; access should follow role-based permissions, and headcount data may be HR-sensitive.

## 11. User experience

- **Flow:** open → see headline (expected go-lives, peak need, months short) → read the recommendation → check the chart and month-by-month table → adjust team and effort assumptions in the sidebar → read "why" and "how accurate".
- **States:** first use (defaults pre-filled); success (team covers forecast: green message); shortfall (blue recommendation naming the month and gap); empty (no work type selected: warning); low history (fallback in section 9).

## 12. Success metrics

| Type | Metric | Baseline | Target |
| --- | --- | --- | --- |
| North star | Share of months where staffed capacity is within 10% of actual need | Not measured today (estimate: about half) | 80% |
| Adoption | Share of monthly staffing reviews that use the forecast | 0% | 75% within 2 quarters |
| AI quality | Error in consultant hours, 4-window backtest | Baseline 19.3% (evaluation, synthetic) | Below baseline; v2 achieves 17.9% |
| AI quality | 80% range coverage | n/a | 75 to 85%; v2 achieves 84% (evaluation, synthetic) |
| Guardrail | Consultant overtime hours in peak months | Current level | No increase |
| Guardrail | On-time go-live rate | Current level | No decrease |

## 13. Experiment and rollout plan

- **Hypothesis:** if leaders plan staffing from a forward forecast with a range, then the share of months staffed within 10% of need rises from about half to 80%, with no increase in overtime.
- **Design:** pilot with 2 implementation teams for 2 quarters, comparing against 2 teams that keep their current method. Decision rule: expand if the pilot teams improve the north star by 15 points or more and guardrails hold.
- **Rollout:** pilot (2 teams) → all implementation teams → other delivery teams with the same pattern, such as training or support.

## 14. Risks and responsible AI

| Risk | Who could be harmed | Likelihood | Impact | Mitigation | Owner |
| --- | --- | --- | --- | --- | --- |
| Over-trust in a single number | Consultants, if understaffed | Medium | High | Show ranges by default; plan to the high end; accuracy panel | Product manager |
| Forecast used to justify cuts in quiet months | Consultants | Medium | Medium | Frame quiet months as capacity for training and backlog, not reductions; human decides | Director |
| Data drift: a new client mix changes the calendar | Everyone using the plan | Medium | Medium | Rerun the backtest each quarter; trigger in section 7 | Product manager |
| Effort assumptions out of date | Planners | High | Medium | Assumptions are visible and editable; review each quarter | Resource manager |

## 15. Dependencies and assumptions

- A clean monthly history of go-lives by work type, at least 24 months.
- Effort per go-live is reasonably stable within a work type.
- The calendar pattern is shared across work types (supported by the v2 backtest result).

## 16. Open questions

All open questions from v0.9 are resolved:

- [x] Planning basis default: **the high end of the 80% range**. Planning to expected demand would leave the team short about half the time.
- [x] Contractors: **not counted toward the team line**. The line shows permanent capacity; contractors are one of the ways to close a gap.
- [x] Horizon: **6 months**, enough lead time to hire or contract before a peak.

## 17. Milestones

| Milestone | Exit criteria | Target date |
| --- | --- | --- |
| PRD approved | Author review complete | Dec 8, 2026 |
| Demo live | App running on Streamlit Community Cloud | Dec 9, 2026 |
| Case study published | On portfolio.lean6.org | Dec 9, 2026 |

## 18. Iteration plan and log

- **Cadence:** rerun `evaluate.py` after any model or data change, and quarterly in a real deployment.
- **What gets revisited:** the model (section 9) when backtest error rises; the decision (section 7) on its triggers.

| Version | Date | Change | Evidence | Result |
| --- | --- | --- | --- | --- |
| v1 | Dec 8, 2026 | Trend + month regression per work type | Single 6-month holdout: hours error 14.8% vs. baseline 20.1% | Looked clearly better than the baseline |
| v1 retest | Dec 8, 2026 | Rolling backtest over 4 windows, scored in consultant hours | v1 19.4% vs. baseline 19.3%: no real advantage. A forecaster that knows the true values still misses 11.5% | The single holdout was flattering; much of the error is randomness |
| v2 | Dec 8, 2026 | One calendar pattern shared across work types | Hours error 17.9% (best of all models); 80% range coverage 84% | Adopted. Product changed too: plan to a range by default |

All figures are evaluation results on synthetic data.

## 19. Appendix

- Evaluation results: [`evaluation.json`](evaluation.json), produced by [`evaluate.py`](../evaluate.py)
- Data generator: [`data/generate_data.py`](../data/generate_data.py) (seed 42)
- Model settings: Poisson regression, L2 penalty 0.001; 80% ranges calculated exactly from the combined Poisson distribution of all work types (no simulation noise)
