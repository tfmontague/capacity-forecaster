# Implementation Capacity Forecaster

Forecasts monthly go-live demand by work type and turns it into consultant hours and headcount, so implementation leaders can staff ahead of spikes.

> Independent portfolio project built with synthetic data. Not affiliated with or endorsed by any employer or client.

| | |
| --- | --- |
| **AI technique** | Explainable machine-learning forecasting |
| **Demo** | [capacity-forecaster.streamlit.app](https://capacity-forecaster.streamlit.app/) |
| **Case study** | [docs/case-study.md](docs/case-study.md) |
| **PRD** | [docs/prd.md](docs/prd.md) |
| **Portfolio** | [portfolio.lean6.org](https://portfolio.lean6.org) |

Part of an AI product management portfolio by **Topaz Montague**. Every project follows the same lifecycle: Discover & Define → Decide → Develop → Launch → Measure → Iterate.

**Status:** demo live; case study in review.

## Run it locally

```bash
pip install -r requirements-dev.txt
python data/generate_data.py   # recreate the synthetic data (seed 42)
python evaluate.py             # backtest all models, writes docs/evaluation.json
python train.py                # train on all history, writes models/model.json
streamlit run app.py           # open the demo
```

No API key needed. The live app loads the saved model, so it only needs the small runtime packages in `requirements.txt` and wakes faster.

## Results so far (evaluation on synthetic data)

| Model | Error in consultant hours, 4-window backtest |
| --- | --- |
| Same month last year (baseline) | 19.3% |
| Holt-Winters | 18.4% |
| Trend + month per work type (v1) | 19.4% |
| **Shared-season model (v2, in the app)** | **17.9%** |
| Noise floor: true expected values | 11.5% |

The 80% planning range contained the actual value 84% of the time.
