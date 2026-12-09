"""Generate synthetic monthly go-live counts for a fictional implementation team.

Every number here is invented. The generator exists so anyone can see exactly
how the data was made: a trend, a yearly seasonal pattern, and random noise
for each of four work types.

Run:  python data/generate_data.py
Out:  data/go_lives.csv  (month, work_type, go_lives)
"""
from pathlib import Path

import numpy as np
import pandas as pd

SEED = 42
START = "2022-12-01"
MONTHS = 48  # Dec 2022 through Nov 2026

# Invented profiles: starting monthly level, growth per month, and how
# strongly each type follows the yearly pattern (1.0 = full pattern).
WORK_TYPES = {
    "New client":      {"level": 6.0,  "growth": 0.06, "season_strength": 1.0},
    "Expansion":       {"level": 9.0,  "growth": 0.10, "season_strength": 0.8},
    "Amendment":       {"level": 14.0, "growth": 0.05, "season_strength": 0.4},
    "Add-on service":  {"level": 7.0,  "growth": 0.12, "season_strength": 0.6},
}

# Invented yearly pattern (multiplier by calendar month): go-lives bunch up
# at the start of each half-year and drop over the winter holidays.
SEASON = {1: 1.35, 2: 1.05, 3: 1.10, 4: 0.95, 5: 0.90, 6: 0.95,
          7: 1.25, 8: 1.00, 9: 1.05, 10: 1.00, 11: 0.80, 12: 0.60}


def generate(seed: int = SEED) -> pd.DataFrame:
    rng = np.random.default_rng(seed)
    months = pd.date_range(START, periods=MONTHS, freq="MS")
    rows = []
    for work_type, p in WORK_TYPES.items():
        for t, month in enumerate(months):
            season = 1 + (SEASON[month.month] - 1) * p["season_strength"]
            expected = (p["level"] + p["growth"] * t) * season
            rows.append({
                "month": month.strftime("%Y-%m"),
                "work_type": work_type,
                "go_lives": int(rng.poisson(expected)),
            })
    return pd.DataFrame(rows)


if __name__ == "__main__":
    out = Path(__file__).with_name("go_lives.csv")
    df = generate()
    df.to_csv(out, index=False)
    print(f"Wrote {len(df)} rows to {out}")
