"""Streamlit dashboard over the gold layer of the lakehouse.

Run from the repo root:
    streamlit run app/dashboard.py
"""
from pathlib import Path

import duckdb
import streamlit as st

REPO_ROOT = Path(__file__).resolve().parents[1]
DUCKDB_PATH = REPO_ROOT / "data" / "lakehouse.duckdb"

st.set_page_config(page_title="Nile Lakehouse", layout="wide")
st.title("Nile Lakehouse - NYC Taxi Gold Layer")


@st.cache_data(ttl=300)
def query(sql: str):
    con = duckdb.connect(str(DUCKDB_PATH), read_only=True)
    try:
        return con.execute(sql).df()
    finally:
        con.close()


if not DUCKDB_PATH.exists():
    st.error("data/lakehouse.duckdb not found. Run `make all` first.")
    st.stop()

daily = query("select * from gold.daily_revenue order by pickup_date")
zones = query("select * from gold.zone_performance order by total_trips desc limit 20")

c1, c2, c3, c4 = st.columns(4)
c1.metric("Total trips", f"{int(daily['total_trips'].sum()):,}")
c2.metric("Total revenue", f"${daily['total_revenue'].sum():,.0f}")
c3.metric("Avg fare", f"${daily['avg_fare'].mean():.2f}")
c4.metric("Avg tip %", f"{daily['avg_tip_pct'].mean():.1f}%")

st.subheader("Daily revenue")
st.line_chart(daily.set_index("pickup_date")[["total_revenue", "total_trips"]])

st.subheader("Top pickup zones")
st.bar_chart(zones.set_index("pickup_zone")[["total_trips"]])
st.dataframe(zones, use_container_width=True)
