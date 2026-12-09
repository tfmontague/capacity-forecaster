# How I used AI: working log

Running notes for the "How I used AI to build this" section of the case study. Edit freely.

| Date | Phase | Tool | What AI did | What I decided or changed |
| --- | --- | --- | --- | --- |
| Dec 8 | Discover & Define | Claude (chat) | Brainstormed portfolio projects against the job description | Picked this project to show forecasting; set rule: synthetic data only |
| Dec 8 | Decide | Claude (chat) | Listed model options from a spreadsheet rule to Holt-Winters to regression | Chose explainability as the second criterion after accuracy |
| Dec 8 | Develop | Claude (agent) | Wrote the synthetic data generator, three models and the evaluation script | Reviewed the generator's assumptions (growth, calendar, noise) |
| Dec 8 | Measure | Claude (agent) | Ran a single holdout: v1 beat the baseline by 5 points | Asked for a sturdier test before trusting it |
| Dec 8 | Iterate | Claude (agent) | Ran a rolling backtest; v1's edge disappeared. Measured a noise floor with the true expected values | Accepted that ~11.5% error is randomness; moved the product to range-based planning |
| Dec 8 | Iterate | Claude (agent) | Tested one shared calendar across work types (v2): best hours error, 17.9% | Adopted v2 |
| Dec 8 | Develop | Claude (agent) | Caught that summing each type's high end overstated the total range; switched to simulation | Approved the fix |
| Dec 8 | Launch | Claude (agent) | Rebuilt the demo to run in the browser for instant loading; replaced simulation with an exact calculation so the app and the browser demo agree to the decimal | Asked for faster load times after timing a 2-minute cold start |

## Prompts worth quoting

- "Rerun the evaluation as a rolling backtest from four starting points, and score error in consultant hours, not go-live counts."
- "Add a forecaster that knows the true expected values. How much of the error is just randomness?"

## Where AI was overridden

- [Add your own examples while reviewing: assumptions you changed, wording you rewrote.]
