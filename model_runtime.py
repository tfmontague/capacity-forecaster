"""Lightweight runtime for the app: numpy and pandas only.

The model is trained offline (train.py, using scikit-learn) and saved to
models/model.json. Loading saved coefficients instead of training at start-up
keeps the live app small and fast to wake.
"""
import json
from pathlib import Path

import numpy as np
import pandas as pd

MONTH_NAMES = ["Jan", "Feb", "Mar", "Apr", "May", "Jun",
               "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
DEFAULT_HOURS = {"New client": 150, "Expansion": 70, "Amendment": 15,
                 "Add-on service": 35}
DEFAULT_HOURS_PER_CONSULTANT = 120


class SavedSharedSeasonModel:
    """Same maths as forecast.SharedSeasonModel, from saved coefficients."""

    def __init__(self, path):
        m = json.loads(Path(path).read_text())
        self.types = m["types"]
        self.origin = pd.Timestamp(m["origin"])
        self.last = pd.Timestamp(m["last"])
        self.coef = np.array(m["coef"])

    def _X(self, months, work_types):
        t = ((months.dt.year - self.origin.year) * 12
             + months.dt.month - self.origin.month).to_numpy() / 12.0
        cols = [(work_types == wt).to_numpy(float) for wt in self.types]
        cols += [(work_types == wt).to_numpy(float) * t for wt in self.types]
        cols += [(months.dt.month == m).to_numpy(float) for m in range(2, 13)]
        return np.column_stack(cols)

    def predict(self, horizon):
        idx = pd.date_range(self.last + pd.offsets.MonthBegin(1), periods=horizon, freq="MS")
        grid = pd.DataFrame([(m, wt) for m in idx for wt in self.types],
                            columns=["month", "work_type"])
        grid["expected"] = np.exp(self._X(grid.month, grid.work_type) @ self.coef)
        return grid

    def explain(self):
        n = len(self.types)
        growth = {wt: float(np.exp(self.coef[n + i]) - 1) for i, wt in enumerate(self.types)}
        effects = np.exp(np.concatenate([[0.0], self.coef[2 * n:]]))
        effects = effects / effects.mean() - 1
        return {"yearly_growth": growth,
                "month_vs_average": dict(zip(MONTH_NAMES, map(float, effects)))}


def load_history(path):
    df = pd.read_csv(path)
    df["month"] = pd.to_datetime(df["month"])
    return df


def _poisson_pmf(lam):
    """Poisson probabilities 0..k, with k far enough into the tail to be exact to print."""
    k = int(lam + 12 * np.sqrt(lam) + 20)
    pmf = np.empty(k + 1)
    pmf[0] = np.exp(-lam)
    for i in range(1, k + 1):
        pmf[i] = pmf[i - 1] * lam / i
    return pmf


def total_hours_quantile(lams, hours, p):
    """Exact quantile of total hours = sum(hours_i * N_i), N_i ~ Poisson(lam_i).

    Computed by convolving each work type's distribution on a grid of hours,
    so the app and the browser demo give identical answers (no simulation noise).
    """
    hrs = [int(round(h)) for h in hours]
    nz = [h for h in hrs if h > 0]
    if not nz:
        return 0.0
    g = int(np.gcd.reduce(nz))
    dist = np.array([1.0])
    for lam, h in zip(lams, hrs):
        if h <= 0:
            continue
        pmf, step = _poisson_pmf(lam), h // g
        v = np.zeros((len(pmf) - 1) * step + 1)
        v[::step] = pmf
        dist = np.convolve(dist, v)
    return float(np.searchsorted(np.cumsum(dist), p) * g)


def to_capacity(forecast, hours, hours_per_consultant, headcount, level=0.8):
    """Turn a go-live forecast into consultant need per month.

    The high end of the total is computed from the combined distribution, not
    summed per type: work types rarely all peak in the same month, so adding
    each type's high end would overstate it.
    """
    rows = []
    for month, f in forecast.groupby("month"):
        h = f["work_type"].map(hours).to_numpy(float)
        lam = f["expected"].to_numpy(float)
        rows.append({"month": month, "hours": float(lam @ h),
                     "hours_low": total_hours_quantile(lam, h, (1 - level) / 2),
                     "hours_high": total_hours_quantile(lam, h, 1 - (1 - level) / 2)})
    g = pd.DataFrame(rows)
    for col, src in [("consultants_needed", "hours"),
                     ("consultants_needed_low", "hours_low"),
                     ("consultants_needed_high", "hours_high")]:
        g[col] = g[src] / hours_per_consultant
    g["gap"] = g["consultants_needed"] - headcount
    return g
