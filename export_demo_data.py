"""Export everything the portfolio site's instant demo needs into one JSON file.

Run:  python export_demo_data.py
Out:  docs/demo-data.json  (history by month and work type, saved model
      coefficients, default assumptions, and the backtest summary)
"""
import json
from pathlib import Path

from model_runtime import DEFAULT_HOURS, DEFAULT_HOURS_PER_CONSULTANT, load_history

hist = load_history("data/go_lives.csv")
model = json.loads(Path("models/model.json").read_text())
ev = json.loads(Path("docs/evaluation.json").read_text())["v2_rolling_backtest"]

history = {}
for _, r in hist.iterrows():
    history.setdefault(r.month.strftime("%Y-%m"), {})[r.work_type] = int(r.go_lives)

out = {
    "note": "Synthetic data. Model trained offline by train.py.",
    "model": model,
    "history": history,
    "defaults": {"hours": DEFAULT_HOURS, "hours_per_consultant": DEFAULT_HOURS_PER_CONSULTANT,
                 "headcount": 28, "horizon": 6},
    "evaluation": {"hours_wape": {k: v["hours_wape_mean"] for k, v in ev["results"].items()},
                   "coverage_80": ev["shared_model_80pct_interval_coverage"]},
}
Path("docs/demo-data.json").write_text(json.dumps(out, indent=1))
print("Wrote docs/demo-data.json")
