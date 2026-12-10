"""Implementation Capacity Forecaster: Streamlit demo.

Run locally:  streamlit run app.py
No API calls and no API key. The model is trained offline (train.py) and loaded from models/model.json.
"""
import json
from pathlib import Path

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from model_runtime import (DEFAULT_HOURS, DEFAULT_HOURS_PER_CONSULTANT,
                           SavedSharedSeasonModel, load_history, to_capacity)

DISCLAIMER = ("Independent portfolio project built with synthetic data. "
              "Not affiliated with or endorsed by any employer or client.")
HORIZON = 6
ACCENT = "#2EC4B6"   # teal
MIST = "#8492B8"
AMBER = "#F5A524"

from site_header import site_header  # noqa: E402

st.set_page_config(page_title="Implementation Capacity Forecaster", page_icon=str(Path(__file__).parent / "static" / "favicon.png"), layout="wide")


@st.cache_data
def get_data():
    return load_history(Path(__file__).parent / "data" / "go_lives.csv")


@st.cache_resource
def get_model():
    # Trained offline by train.py; loading saved coefficients keeps start-up fast.
    return SavedSharedSeasonModel(Path(__file__).parent / "models" / "model.json")


@st.cache_data
def get_evaluation():
    p = Path(__file__).parent / "docs" / "evaluation.json"
    return json.loads(p.read_text()) if p.exists() else None


df = get_data()
model = get_model()
types = sorted(df.work_type.unique())

site_header()
st.caption(DISCLAIMER)
st.title("Implementation Capacity Forecaster")
st.write("Forecast go-live demand for the next six months and see whether your "
         "team can cover it, before the spike arrives. All data is invented.")

# ---------- inputs ----------
with st.sidebar:
    st.header("Your team")
    headcount = st.number_input("Implementation consultants on the team", 1, 200, 28,
                                help="Permanent staff only. Contractors are one way "
                                     "to close a gap, so they are not counted here.")
    hpc = st.number_input("Productive project hours per consultant per month",
                          40, 200, DEFAULT_HOURS_PER_CONSULTANT, step=10)
    st.header("Effort per go-live (hours)")
    hours = {wt: st.number_input(wt, 0, 2000, DEFAULT_HOURS[wt], step=10, key=wt)
             for wt in types}
    st.header("Plan to")
    plan_to = st.radio("Staffing basis", ["Expected demand", "Busy month (80% high end)"],
                       index=1, help="Demand is uncertain. Planning to the high end of "
                       "the 80% range means you are short-staffed in about 1 month in 10.")
    included = st.multiselect("Work types to include", types, default=types)

if not included:
    st.warning("Pick at least one work type in the sidebar.")
    st.stop()

forecast = model.predict(HORIZON)
forecast = forecast[forecast.work_type.isin(included)]
cap = to_capacity(forecast, hours, hpc, headcount)
need_col = "consultants_needed_high" if plan_to.startswith("Busy") else "consultants_needed"
cap["plan_need"] = cap[need_col]
cap["plan_gap"] = cap["plan_need"] - headcount

# ---------- headline ----------
short = cap[cap.plan_gap > 0.5]
c1, c2, c3 = st.columns(3)
c1.metric("Go-lives expected, next 6 months", f"{forecast.expected.sum():.0f}")
c2.metric("Peak consultants needed", f"{cap.plan_need.max():.1f}",
          f"{cap.plan_need.max() - headcount:+.1f} vs. your team", delta_color="inverse")
c3.metric("Months short-staffed", f"{len(short)} of {HORIZON}")

if len(short):
    worst = cap.loc[cap.plan_gap.idxmax()]
    st.info(f"**Act before {worst.month:%B %Y}.** You would be short about "
            f"{worst.plan_gap:.1f} consultants that month. Options: bring forward "
            f"hiring or contractors, or move flexible go-lives into "
            f"{cap.loc[cap.plan_gap.idxmin()].month:%B}, the lightest month.")
else:
    st.success("Your team covers the forecast in every month at this planning basis.")

# ---------- chart: history + forecast ----------
hist = (df[df.work_type.isin(included)]
        .assign(h=lambda d: d.go_lives * d.work_type.map(hours))
        .groupby("month").h.sum() / hpc)
fig = go.Figure()
fig.add_trace(go.Scatter(x=hist.index, y=hist.values, name="Past need (consultants)",
                         line=dict(color=MIST)))
fig.add_trace(go.Scatter(x=list(cap.month) + list(cap.month[::-1]),
                         y=list(cap.consultants_needed_high) + list(cap.consultants_needed[::-1]),
                         fill="toself", fillcolor="rgba(46,196,182,0.18)",
                         mode="lines", line=dict(width=0), name="Up to the 80% high end", hoverinfo="skip"))
fig.add_trace(go.Scatter(x=cap.month, y=cap.consultants_needed, name="Forecast need (expected)",
                         line=dict(color=ACCENT, width=3)))
fig.add_hline(y=headcount, line_dash="dash", line_color=AMBER,
              annotation_text=f"Your team: {headcount}", annotation_position="top left")
fig.update_layout(template="plotly_dark", paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
                  font=dict(family="Figtree, sans-serif", color="#B8C4E0"),
                  height=420, margin=dict(l=10, r=10, t=30, b=10),
                  yaxis_title="Consultants needed", legend=dict(orientation="h", y=-0.15))
st.plotly_chart(fig, width="stretch")

# ---------- table ----------
st.subheader("Month by month")
tbl = cap.assign(Month=cap.month.dt.strftime("%b %Y"))[
    ["Month", "consultants_needed", "consultants_needed_high", "plan_gap"]]
tbl.columns = ["Month", "Consultants needed (expected)", "Consultants needed (80% high end)",
               f"Gap vs. team ({'high end' if plan_to.startswith('Busy') else 'expected'})"]
st.dataframe(tbl.style.format({c: "{:+.1f}" if c.startswith("Gap") else "{:.1f}"
                               for c in tbl.columns[1:]}), hide_index=True,
             width="stretch")

# ---------- explanation ----------
st.subheader("Why the forecast looks like this")
ex = model.explain()
busiest = sorted(ex["month_vs_average"].items(), key=lambda kv: -kv[1])
def pct(x):
    return "flat" if abs(x) < 0.005 else f"{x:+.0%}"


growth = ", ".join(f"{wt} {pct(g)}" for wt, g in ex["yearly_growth"].items() if wt in included)
st.markdown(
    f"- **Growth:** demand is growing each year by work type: {growth}.\n"
    f"- **Calendar:** the busiest months are {busiest[0][0]} ({busiest[0][1]:+.0%} vs. an "
    f"average month) and {busiest[1][0]} ({busiest[1][1]:+.0%}); the quietest is "
    f"{busiest[-1][0]} ({busiest[-1][1]:+.0%}). All work types share this calendar.\n"
    f"- **Uncertainty:** the shaded range shows where demand lands about 8 months in 10.")

ev = get_evaluation()
if ev:
    with st.expander("How accurate is this? (evaluation on synthetic data)"):
        r = ev["v2_rolling_backtest"]["results"]
        acc = pd.DataFrame({"Model": list(r),
                            "Error in consultant hours": [v["hours_wape_mean"] for v in r.values()]})
        st.dataframe(acc.style.format({"Error in consultant hours": "{:.1%}"}),
                     hide_index=True, width="stretch")
        st.caption("Average error over four 6-month backtests. The noise floor is a forecaster "
                   "that knows the true expected values: even it misses by this much, because "
                   "real demand is random. That is why the app plans to a range, not a single number. "
                   f"The 80% range contained the actual value "
                   f"{ev['v2_rolling_backtest']['shared_model_80pct_interval_coverage']:.0%} of the time.")

st.divider()
st.caption(DISCLAIMER + " Built by Topaz Montague · [Portfolio](https://portfolio.lean6.org)")
