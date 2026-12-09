"""Forecasting logic for the Implementation Capacity Forecaster.

Three models, from simplest to most capable:

1. Seasonal naive: next January looks like last January. The baseline any
   model must beat.
2. Holt-Winters: exponential smoothing with trend and yearly seasonality.
3. Trend + month model: a Poisson regression on a time trend and the calendar
   month. Its coefficients read directly as "growth per month" and "how busy
   each month is", which is what makes it explainable to a non-technical lead.

All functions work on one work type's monthly series at a time.
"""
from __future__ import annotations

import warnings

import numpy as np
import pandas as pd
from scipy.stats import poisson
from sklearn.linear_model import PoissonRegressor
from statsmodels.tsa.holtwinters import ExponentialSmoothing

MONTH_NAMES = ["Jan", "Feb", "Mar", "Apr", "May", "Jun",
               "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]


def load(path: str = "data/go_lives.csv") -> pd.DataFrame:
    df = pd.read_csv(path)
    df["month"] = pd.to_datetime(df["month"])
    return df


def series(df: pd.DataFrame, work_type: str) -> pd.Series:
    s = df[df.work_type == work_type].set_index("month")["go_lives"].astype(float)
    return s.asfreq("MS")


# ---------- models ----------

def seasonal_naive(train: pd.Series, horizon: int) -> np.ndarray:
    return np.array([train.iloc[-12 + (h % 12)] for h in range(horizon)])


def holt_winters(train: pd.Series, horizon: int) -> np.ndarray:
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        fit = ExponentialSmoothing(train, trend="add", seasonal="add",
                                   seasonal_periods=12).fit()
    return np.clip(fit.forecast(horizon).to_numpy(), 0, None)


def _design(index: pd.DatetimeIndex, origin: pd.Timestamp) -> np.ndarray:
    t = ((index.year - origin.year) * 12 + index.month - origin.month).to_numpy()
    months = np.zeros((len(index), 11))
    for i, m in enumerate(index.month):
        if m > 1:  # January is the reference month
            months[i, m - 2] = 1
    return np.column_stack([t / 12.0, months])  # trend in years


class TrendMonthModel:
    """Poisson regression: log(expected) = a + b*years + month effect."""

    def fit(self, train: pd.Series) -> "TrendMonthModel":
        self.origin = train.index[0]
        self.last = train.index[-1]
        self.model = PoissonRegressor(alpha=1e-4, max_iter=1000)
        self.model.fit(_design(train.index, self.origin), train.to_numpy())
        return self

    def predict(self, horizon: int) -> tuple[pd.DatetimeIndex, np.ndarray]:
        idx = pd.date_range(self.last + pd.offsets.MonthBegin(1),
                            periods=horizon, freq="MS")
        return idx, self.model.predict(_design(idx, self.origin))

    def interval(self, mean: np.ndarray, level: float = 0.8):
        lo = poisson.ppf((1 - level) / 2, mean)
        hi = poisson.ppf(1 - (1 - level) / 2, mean)
        return lo, hi

    def explain(self) -> dict:
        """Plain-language drivers: yearly growth and each month's effect."""
        coef = self.model.coef_
        yearly_growth = float(np.exp(coef[0]) - 1)
        month_effect = {"Jan": 1.0}
        for i, name in enumerate(MONTH_NAMES[1:]):
            month_effect[name] = float(np.exp(coef[1 + i]))
        mean_effect = np.mean(list(month_effect.values()))
        month_vs_avg = {k: v / mean_effect - 1 for k, v in month_effect.items()}
        return {"yearly_growth": yearly_growth, "month_vs_average": month_vs_avg}


def trend_month(train: pd.Series, horizon: int) -> np.ndarray:
    return TrendMonthModel().fit(train).predict(horizon)[1]


MODELS = {
    "Seasonal naive (baseline)": seasonal_naive,
    "Holt-Winters": holt_winters,
    "Trend + month model (v1)": trend_month,
}


class SharedSeasonModel:
    """v2: one Poisson regression across all work types.

    Each work type keeps its own level and growth, but all types share one
    calendar pattern. Clients follow the same calendar whatever they buy, and
    sharing it means the seasonal pattern is learned from four times the data.
    """

    def __init__(self, alpha: float = 1e-3):
        self.alpha = alpha

    def _X(self, months: pd.Series, work_types: pd.Series) -> np.ndarray:
        t = ((months.dt.year - self.origin.year) * 12
             + months.dt.month - self.origin.month).to_numpy() / 12.0
        cols = [(work_types == wt).to_numpy(float) for wt in self.types]
        cols += [(work_types == wt).to_numpy(float) * t for wt in self.types]
        cols += [(months.dt.month == m).to_numpy(float) for m in range(2, 13)]
        return np.column_stack(cols)

    def fit(self, df: pd.DataFrame) -> "SharedSeasonModel":
        self.types = sorted(df.work_type.unique())
        self.origin = df.month.min()
        self.last = df.month.max()
        self.model = PoissonRegressor(alpha=self.alpha, max_iter=3000,
                                      fit_intercept=False)
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            self.model.fit(self._X(df.month, df.work_type), df.go_lives)
        return self

    def predict(self, horizon: int, level: float = 0.8) -> pd.DataFrame:
        idx = pd.date_range(self.last + pd.offsets.MonthBegin(1),
                            periods=horizon, freq="MS")
        grid = pd.DataFrame([(m, wt) for m in idx for wt in self.types],
                            columns=["month", "work_type"])
        grid["expected"] = self.model.predict(self._X(grid.month, grid.work_type))
        grid["low"] = poisson.ppf((1 - level) / 2, grid.expected)
        grid["high"] = poisson.ppf(1 - (1 - level) / 2, grid.expected)
        return grid

    def explain(self) -> dict:
        n = len(self.types)
        coef = self.model.coef_
        growth = {wt: float(np.exp(coef[n + i]) - 1) for i, wt in enumerate(self.types)}
        effects = np.exp(np.concatenate([[0.0], coef[2 * n:]]))
        effects = effects / effects.mean() - 1
        return {"yearly_growth": growth,
                "month_vs_average": dict(zip(MONTH_NAMES, map(float, effects)))}


# ---------- metrics ----------

def mape(actual: np.ndarray, pred: np.ndarray) -> float:
    actual, pred = np.asarray(actual, float), np.asarray(pred, float)
    mask = actual > 0
    return float(np.mean(np.abs(actual[mask] - pred[mask]) / actual[mask]))


def wape(actual: np.ndarray, pred: np.ndarray) -> float:
    actual, pred = np.asarray(actual, float), np.asarray(pred, float)
    return float(np.sum(np.abs(actual - pred)) / np.sum(actual))


# ---------- capacity ----------

DEFAULT_HOURS = {"New client": 150, "Expansion": 70, "Amendment": 15,
                 "Add-on service": 35}
DEFAULT_HOURS_PER_CONSULTANT = 120  # productive project hours per month


def to_capacity(forecast: pd.DataFrame, hours: dict, hours_per_consultant: float,
                headcount: float, level: float = 0.8, draws: int = 5000,
                seed: int = 7) -> pd.DataFrame:
    """Turn a go-live forecast into consultant need per month.

    The high end of the total is simulated, not summed: work types rarely all
    peak in the same month, so adding each type's high end would overstate it.
    forecast: columns month, work_type, expected.
    """
    rng = np.random.default_rng(seed)
    rows = []
    for month, f in forecast.groupby("month"):
        h = f["work_type"].map(hours).to_numpy(float)
        lam = f["expected"].to_numpy(float)
        sims = rng.poisson(lam, size=(draws, len(lam))) @ h
        rows.append({"month": month,
                     "hours": float(lam @ h),
                     "hours_low": float(np.quantile(sims, (1 - level) / 2)),
                     "hours_high": float(np.quantile(sims, 1 - (1 - level) / 2))})
    g = pd.DataFrame(rows)
    for col, src in [("consultants_needed", "hours"),
                     ("consultants_needed_low", "hours_low"),
                     ("consultants_needed_high", "hours_high")]:
        g[col] = g[src] / hours_per_consultant
    g["gap"] = g["consultants_needed"] - headcount
    return g
