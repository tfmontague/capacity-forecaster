# Implementation Capacity Forecaster

**Forecasts go-live demand six months out and turns it into a staffing gap, so implementation leaders hire before the January spike instead of during it.**

| | |
| --- | --- |
| **Role** | Product manager; solo build with AI assistance |
| **Timeline** | 2 days, December 2026 |
| **AI technique** | Explainable machine-learning forecasting (Poisson regression with a shared seasonal pattern) |
| **Tools** | Python, scikit-learn, statsmodels, Streamlit, Claude |
| **Links** | [Try it](https://portfolio.lean6.org/projects/capacity-forecaster-demo.html) · [Live app](https://capacity-forecaster.streamlit.app/) · [PRD](prd.md) · [Code](https://github.com/tfmontague/capacity-forecaster) · [Full case study](https://github.com/tfmontague/capacity-forecaster/blob/main/docs/case-study.md) |

> Independent portfolio project built with synthetic data. Not affiliated with or endorsed by any employer or client.

## Summary

- **Problem:** implementation teams staff from last year's spreadsheet. Go-lives bunch up in January and July, and leaders see the shortfall after dates are committed.
- **Solution:** a forecast of consultant need for the next six months, shown as a range against the current team, with the reasons in plain language.
- **Result:** on a rolling backtest the model cut error in consultant hours to 17.9%, against 19.3% for "same month last year". The bigger finding was that 11.5% of the error is pure randomness, which changed the product from a single number to range-based planning. *(Evaluation on synthetic data.)*

---

## Roadmap highlights

The project began in **Discover & Define**, where it became clear that implementation leaders decide headcount in consultant hours, not go-live counts, and won't act on a number they can't explain. That set the goal: see a shortfall 8 weeks ahead and beat "same month last year".

In the **Decide** phase, I compared four options, and one calendar shared across all work types won: it had the lowest error in hours and a forecast that explains itself in two sentences.

During **Develop**, I built a synthetic 4-year dataset, a Poisson model with an exact 80% range, and an app that leads with the recommendation and keeps every assumption editable.

For **Launch**, the plan is a two-quarter pilot with two teams against two control teams, widened only if staffing accuracy improves by 15 points without more overtime.

When it came to **Measure**, error in consultant hours fell to 17.9% against 19.3% for the baseline, and the 80% range held 84% of the time (evaluation on synthetic data).

Finally, in **Iterate**, a first "win" vanished on a rolling backtest, and 11.5% of the error turned out to be pure randomness. That finding turned the product from a single number into range-based planning.

## Discover & Define

### Problem and opportunity

Implementation leaders decide headcount quarterly, looking backward. The work does not arrive evenly: clients launch at the start of each half-year, so demand peaks in January and July and drops in December. A shortfall found in January costs slipped go-lives and consultant overtime. Capacity that sits idle in December was never planned for anything.

A non-AI fix, copying last year's month, misses growth and gives false precision. It looks like a plan and behaves like a guess.

### Discovery

**Method:** simulated. I drew on my own experience leading implementation teams to define personas and needs, and built a synthetic dataset that mirrors the patterns I've seen: steady growth, a shared calendar, and noisy month-to-month counts. No real data was used.

| Persona | What they decide | What they need |
| --- | --- | --- |
| Olivia, Director of Implementation | Hiring, contractors, moving dates | Warning 2 to 3 months ahead, and a case she can defend to her VP |
| Marcus, Resource and PMO manager | Assignments and utilization | Assumptions he can edit, not a black box |
| Priya, Senior consultant | Raising capacity risk | Fewer back-to-back go-lives in peak months |

**Insights**
1. The decision is made in **consultant hours**, not go-live counts. One new client can equal ten amendments.
2. A director won't act on a number she can't explain upward. "Why" matters as much as "how many".
3. Planning to the average guarantees being short about half the time.

**What changed my first idea:** I started out building a better point forecast. Insight 3, and later the evaluation, moved the product to planning against a range.

### Goals

**Problem statement:** implementation leaders can't see capacity shortfalls early enough to act on them.

- See a shortfall at least 8 weeks before the month it hits.
- Beat "same month last year" on error in consultant hours.
- Make the range trustworthy: actuals land inside the 80% range about 8 months in 10.

Out of scope: scheduling individual people, forecasting the sales pipeline.

## Decide

### Options and decision

| Option | Value | Effort | Risk | Decision |
| --- | --- | --- | --- | --- |
| Same month last year (no AI) | Low | Low | High: false precision | Baseline only |
| Holt-Winters per work type | Medium | Low | Medium: hard to explain | Rejected |
| Trend + month regression per type | Medium | Low | Medium | Built as v1 |
| **One shared calendar across types** | **High** | **Low** | **Low** | **Chosen (v2)** |
| Buy a resource management tool | Medium | High | Long procurement | Out of scope |

**Deciding reason:** best error in hours, and the whole forecast explains in two sentences: how fast each work type is growing, and how busy each month is.

### Requirements

The [full PRD](prd.md) has 7 functional requirements. The top three:

- **Shortfall warning.** *Given* a team of 28, *when* any month's need exceeds it by more than 0.5 consultants, *then* the app names the first such month and the size of the gap.
- **Editable effort.** *Given* a user changes hours per go-live for a work type, *then* every figure updates within 2 seconds.
- **Plain-language drivers.** The page states yearly growth per work type and the busiest and quietest months as percentages.

**AI quality bar:** error in hours below the baseline on a 4-window backtest, and 80% range coverage between 75% and 85%.

## Develop

### Design

```mermaid
flowchart LR
  A[Open app] --> B[Headline: go-lives, peak need, months short]
  B --> C{Short-staffed?}
  C -- yes --> D[Recommendation: act before month X]
  C -- no --> E[Confirmation]
  D --> F[Chart and month-by-month table]
  E --> F
  F --> G[Adjust team and effort assumptions]
  G --> B
  F --> H[Why the forecast looks like this]
  H --> I[How accurate is this?]
```

![Forecast overview](images/forecast-overview.png)
*The recommendation comes first; the chart shows the forecast against the team line, with the 80% range shaded.*

![Explanation and accuracy](images/explanation-and-accuracy.png)
*Every forecast comes with its drivers and its track record, so Olivia can defend it and Marcus can challenge it.*

**AI experience choices**
- **Range by default.** The app plans to the high end of the 80% range. The help text says what that means: short about 1 month in 10.
- **Explanation before trust.** Growth and calendar effects are stated in plain language, not as model coefficients.
- **Accuracy on the page.** The backtest table sits behind one click, noise floor included.
- **Human decides.** The app recommends options (hire, contract, move dates); it never decides.

### Build

```mermaid
flowchart LR
  G[generate_data.py<br/>synthetic go-lives, seed 42] --> D[(go_lives.csv)]
  D --> M[Shared-season model<br/>Poisson regression]
  D --> E[evaluate.py<br/>rolling backtest]
  E --> J[(evaluation.json)]
  M --> S[Exact 80% range<br/>across work types]
  S --> A[Streamlit app]
  J --> A
  A --> U[Director decides]
```

**Data:** 48 months of go-lives across four work types, each with its own growth rate, one shared calendar, and Poisson noise. The generator is in the repo, so anyone can see exactly what the model is learning from.

**Model:** each work type keeps its own level and growth, but all types share one calendar pattern. Clients follow the same calendar whatever they buy, so sharing the pattern learns it from four times the data.

| Model | Error in consultant hours, 4-window backtest |
| --- | --- |
| Same month last year (baseline) | 19.3% |
| Holt-Winters | 18.4% |
| Trend + month per type (v1) | 19.4% |
| **Shared calendar (v2)** | **17.9%** |
| Noise floor: true expected values | 11.5% |

*Evaluation results on synthetic data.*

## Launch

**Pilot:** 2 implementation teams for 2 quarters, compared with 2 teams on their current method. Expand if the share of months staffed within 10% of need improves by 15 points and overtime does not rise.

**Pitch to a director:** "See January's shortfall in October, with the numbers to take to your VP."
**Main objection:** "Our work is too unpredictable to forecast." *Answer:* that's why it shows a range, and the accuracy panel shows how often the range held.

**Enablement:** a 20-minute walkthrough for resource managers on editing the assumptions, and a one-page guide on reading the range.

## Measure

| Type | Metric | Target |
| --- | --- | --- |
| North star | Months staffed within 10% of actual need | 80% |
| Adoption | Monthly staffing reviews that use the forecast | 75% within 2 quarters |
| AI quality | Error in consultant hours; 80% range coverage | Below baseline; 75–85% (now 17.9% and 84%, synthetic) |
| Guardrail | Peak-month overtime; on-time go-live rate | No worse than today |

### Responsible AI

- **Over-trust in one number** could leave consultants understaffed. *Mitigation:* range by default, plan to the high end, accuracy shown on the page.
- **Using quiet months to justify cuts.** *Mitigation:* frame quiet months as capacity for training and backlog; a person makes every staffing decision.
- **Drift** when the client mix changes. *Mitigation:* rerun the backtest every quarter, and the PRD names the triggers that reopen the model decision.

Model card: see the Responsible AI Evaluation Kit.

## Iterate

| Version | What changed | Why (evidence) | Result |
| --- | --- | --- | --- |
| v1 | Trend + month model per work type | First single 6-month holdout | Hours error 14.8% vs. baseline 20.1%: looked like a clear win |
| v1 retest | Rolling backtest over 4 windows, scored in hours | One holdout is one draw of luck | 19.4% vs. 19.3%: the win disappeared |
| Noise check | Added a forecaster that knows the true values | How much error can't be removed? | 11.5%. Much of the error is randomness |
| v2 | One calendar shared across work types | Each type was learning its calendar from too little data | 17.9%, best of all models; 84% range coverage. The product moved to planning on a range |

*All results are evaluations on synthetic data.*

**Next cycle revisits the decision:** if a new work type follows its own calendar, the shared-calendar assumption has to be retested.

### Retrospective

- **What worked:** testing more than once. The single holdout would have let me ship a model with no real edge.
- **What I'd change:** score in hours from day one. Counting go-lives hid the fact that new clients drive most of the risk.
- **Next iterations:** add planned go-lives already on the books as an input; show the gap by role, in addition to headcount; send an alert when a month's forecast crosses the team line.

## How I used AI to build this

- **Discover & Define:** Claude helped me test project ideas against the job description and pressure-test the problem framing.
- **Develop:** Claude wrote the generator, models, evaluation and app from my requirements. I reviewed every assumption in the generator.
- **Measure and Iterate:** the most useful moments were the prompts that challenged the first result:
  - *"Rerun the evaluation as a rolling backtest from four starting points, and score error in consultant hours, not go-live counts."*
  - *"Add a forecaster that knows the true expected values. How much of the error is just randomness?"*
- **Caught in review:** the first version summed each work type's high end to get the total range, which overstated it. Work types rarely peak in the same month, so the total range is now calculated from all work types together.
- **Time:** about 2 hours end to end, against an estimated 6 without AI.
