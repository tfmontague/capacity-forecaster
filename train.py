"""Train the shared-season model on all history and save it for the app.

Run:  python train.py          (needs requirements-dev.txt)
Out:  models/model.json
"""
import json
from pathlib import Path

from forecast import SharedSeasonModel, load

df = load()
m = SharedSeasonModel().fit(df)
out = Path("models/model.json")
out.parent.mkdir(exist_ok=True)
out.write_text(json.dumps({
    "note": "Shared-season Poisson regression trained on synthetic data.",
    "types": m.types,
    "origin": m.origin.strftime("%Y-%m-%d"),
    "last": m.last.strftime("%Y-%m-%d"),
    "coef": [float(c) for c in m.model.coef_],
}, indent=2))
print(f"Saved {out}")
