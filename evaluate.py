"""Model evaluation on synthetic data.

v1 (single holdout): train on the first 42 months, test on the last 6.
v2 (rolling backtest): repeat that test from 4 different starting points and
    score error in consultant hours, the unit a capacity planner decides in.
    Also compares against a "noise floor": a forecaster that knows the true
    expected values used by the data generator. No model can beat it, so it
    shows how much error is pure randomness.

Run:  python evaluate.py
Out:  docs/evaluation.json and printed tables. These are evaluation results
on synthetic data, not real-world results.
"""
import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).parent / "data"))
from generate_data import SEASON, START, WORK_TYPES  # noqa: E402

from forecast import (DEFAULT_HOURS, MODELS, SharedSeasonModel, TrendMonthModel,  # noqa: E402
                      load, mape, series, wape)

HORIZON = 6
ORIGINS = [30, 34, 38, 42]  # months of history at each backtest start
SHARED = "Shared-season model (v2)"
FLOOR = "Noise floor (true expected values)"


def true_expected(wt, months):
    p, start = WORK_TYPES[wt], np.datetime64(START, "M")
    out = []
    for m in months:
        t = int((np.datetime64(m, "M") - start).astype(int))
        season = 1 + (SEASON[m.month] - 1) * p["season_strength"]
        out.append((p["level"] + p["growth"] * t) * season)
    return np.array(out)


def run_fold(df, types, n_train):
    months = sorted(df.month.unique())
    test_months = months[n_train:n_train + HORIZON]
    shared = SharedSeasonModel().fit(df[df.month.isin(months[:n_train])])
    shared_pred = shared.predict(HORIZON)
    names = list(MODELS) + [SHARED, FLOOR]
    out = {}
    for name in names:
        a_cnt = np.zeros(HORIZON); p_cnt = np.zeros(HORIZON)
        a_hrs = np.zeros(HORIZON); p_hrs = np.zeros(HORIZON)
        for wt in types:
            s = series(df, wt)
            train, test = s.iloc[:n_train], s.iloc[n_train:n_train + HORIZON]
            if name == SHARED:
                pred = shared_pred[shared_pred.work_type == wt]["expected"].to_numpy()
            elif name == FLOOR:
                pred = true_expected(wt, test_months)
            else:
                pred = MODELS[name](train, HORIZON)
            a_cnt += test.to_numpy(); p_cnt += pred
            a_hrs += test.to_numpy() * DEFAULT_HOURS[wt]
            p_hrs += pred * DEFAULT_HOURS[wt]
        out[name] = {"total_mape": mape(a_cnt, p_cnt), "hours_wape": wape(a_hrs, p_hrs)}
    # 80% interval coverage for the shared model
    covered = n = 0
    for wt in types:
        test = series(df, wt).iloc[n_train:n_train + HORIZON].to_numpy()
        f = shared_pred[shared_pred.work_type == wt]
        covered += int(np.sum((test >= f.low.to_numpy()) & (test <= f.high.to_numpy())))
        n += len(test)
    return out, covered, n


def main():
    df = load()
    types = sorted(df.work_type.unique())

    v1, _, _ = run_fold(df, types, 42)
    folds = [run_fold(df, types, o) for o in ORIGINS]
    names = list(folds[0][0])
    v2 = {}
    for name in names:
        hw = [f[name]["hours_wape"] for f, _, _ in folds]
        v2[name] = {"total_mape_mean": float(np.mean([f[name]["total_mape"] for f, _, _ in folds])),
                    "hours_wape_mean": float(np.mean(hw)),
                    "hours_wape_by_fold": hw}
    coverage = sum(c for _, c, _ in folds) / sum(n for _, _, n in folds)

    out = {"note": "Evaluation results on synthetic data.",
           "horizon_months": HORIZON,
           "v1_single_holdout": v1,
           "v2_rolling_backtest": {"origins_months_of_history": ORIGINS,
                                   "results": v2,
                                   "shared_model_80pct_interval_coverage": coverage}}
    Path("docs").mkdir(exist_ok=True)
    Path("docs/evaluation.json").write_text(json.dumps(out, indent=2))

    print("v1 single holdout (last 6 months)")
    print(f"{'Model':38}{'Total MAPE':>12}{'Hours WAPE':>12}")
    for name in names:
        print(f"{name:38}{v1[name]['total_mape']:>12.1%}{v1[name]['hours_wape']:>12.1%}")
    print("\nv2 rolling backtest (4 windows x 6 months)")
    print(f"{'Model':38}{'Total MAPE':>12}{'Hours WAPE':>12}")
    for name in names:
        r = v2[name]
        print(f"{name:38}{r['total_mape_mean']:>12.1%}{r['hours_wape_mean']:>12.1%}")
    print(f"\n80% range coverage, shared-season model: {coverage:.0%}")


if __name__ == "__main__":
    main()
