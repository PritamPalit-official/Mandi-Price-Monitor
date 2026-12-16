"""Interactive Streamlit Cockpit for India Mandi Price-Risk & Procurement Backtest."""

from __future__ import annotations

from pathlib import Path

import pandas as pd
import streamlit as st

ROOT = Path(__file__).resolve().parent
EXPORT_DIR = ROOT / "data" / "export"
IMAGES_DIR = ROOT / "images"

st.set_page_config(
    page_title="Fresh-Produce Mandi Price-Risk Monitor",
    page_icon="🌾",
    layout="wide",
)


@st.cache_data
def load_exports() -> dict[str, pd.DataFrame]:
    names = [
        "backtest_monthly",
        "v_spike_flags",
        "v_seasonal_index",
        "v_data_quality",
        "reject_counts",
        "market_week",
    ]
    out: dict[str, pd.DataFrame] = {}
    for n in names:
        p = EXPORT_DIR / f"{n}.csv"
        if p.exists():
            out[n] = pd.read_csv(p, nrows=10000)
    return out


data = load_exports()
st.title("Fresh-Produce Mandi Price-Risk & Procurement Monitor")
st.caption(
    "Agmarknet DuckDB SQL Mart (7 Window Views) · Cross-Sectional Outlier Filtering · "
    "Supply-Shock Radar · Monthly Procurement Backtest"
)

bt = data.get("backtest_monthly", pd.DataFrame())
spikes = data.get("v_spike_flags", pd.DataFrame())
seasonal = data.get("v_seasonal_index", pd.DataFrame())
dq = data.get("v_data_quality", pd.DataFrame())
rejects = data.get("reject_counts", pd.DataFrame())

commodities = sorted(bt["commodity"].dropna().unique().tolist()) if not bt.empty and "commodity" in bt else []
sel_comm = st.sidebar.multiselect("Filter Commodity", options=commodities, default=commodities)

bt_f = bt[bt["commodity"].isin(sel_comm)] if (not bt.empty and sel_comm) else bt
avg_saving = float(bt_f["saving_pct"].mean()) if not bt_f.empty and "saving_pct" in bt_f else 0.0
win_rate = float((bt_f["saving_pct"] > 0).mean() * 100.0) if not bt_f.empty and "saving_pct" in bt_f else 0.0
total_rejects = int(rejects.iloc[:, -1].sum()) if not rejects.empty else 0

k1, k2, k3, k4 = st.columns(4)
k1.metric("Backtest Commodity-Months", f"{len(bt_f):,}")
k2.metric("Mean Procurement Saving", f"{avg_saving:+.2f}%")
k3.metric("Positive-Saving Hit Rate", f"{win_rate:.1f}%")
k4.metric("Rejected Anomaly Records", f"{total_rejects:,}")

t1, t2, t3, t4 = st.tabs([
    "1. Procurement Backtest",
    "2. Supply-Shock Flags & Seasonality",
    "3. SQL Data Quality & Rejects",
    "4. Visual Charts",
])

with t1:
    st.subheader("Monthly Rule-Based Procurement Backtest vs. Baseline")
    if not bt_f.empty:
        piv = bt_f.pivot_table(index="month", columns="commodity", values="saving_pct", aggfunc="mean")
        st.line_chart(piv)
        st.dataframe(bt_f.round(3), use_container_width=True, hide_index=True)

with t2:
    c1, c2 = st.columns(2)
    with c1:
        st.subheader("Recent Supply-Shock Alerts")
        if not spikes.empty:
            st.dataframe(spikes.head(200), use_container_width=True, hide_index=True)
    with c2:
        st.subheader("52-Week Seasonal Price Index")
        if not seasonal.empty:
            st.dataframe(seasonal.head(200), use_container_width=True, hide_index=True)

with t3:
    c1, c2 = st.columns(2)
    with c1:
        st.subheader("Mandis Data Quality Summary")
        if not dq.empty:
            st.dataframe(dq, use_container_width=True, hide_index=True)
    with c2:
        st.subheader("Pipeline Rejection Reasons")
        if not rejects.empty:
            st.dataframe(rejects, use_container_width=True, hide_index=True)

with t4:
    imgs = sorted(IMAGES_DIR.glob("*.png")) if IMAGES_DIR.exists() else []
    for i in range(0, len(imgs), 2):
        cols = st.columns(2)
        for j, p in enumerate(imgs[i : i + 2]):
            cols[j].image(str(p), caption=p.name, use_container_width=True)
