"""Streamlit dashboard over the gold layer of the lakehouse.

Run from the repo root:
    streamlit run app/dashboard.py
"""
import streamlit as st
from nile_lakehouse.config import DUCKDB_PATH
from nile_lakehouse.dashboard import read_marts

st.set_page_config(page_title="Nile Lakehouse", layout="wide")
st.title("Nile Lakehouse - NYC Taxi Gold Layer")
st.caption("Working DuckDB marts, not the immutable published Delta bundle. Cache refresh: 5 minutes. Accepted trips only; quarantined rows are excluded.")

@st.cache_data(ttl=300)
def load(path):
    return read_marts(path)

if not DUCKDB_PATH.exists():
    st.error("Configured DuckDB file not found. Build the marts first.")
    st.stop()

try:
    daily,zones,kpis=load(str(DUCKDB_PATH))
except Exception:
    st.error("Gold marts unavailable. Finish the build, then refresh.")
    st.stop()

c1,c2,c3,c4=st.columns(4)
c1.metric("Accepted trips",f"{kpis['trips']:,}")
c2.metric("Total revenue",f"${kpis['revenue']:,.0f}")
c3.metric("Avg fare per trip",f"${kpis['avg_fare']:.2f}" if kpis['avg_fare'] is not None else "N/A")
c4.metric("Tips / fares",f"{kpis['tip_to_fare_pct']:.1f}%" if kpis['tip_to_fare_pct'] is not None else "N/A")
st.caption("Average fare = total fares / accepted trips. Tips / fares is an aggregate ratio, not mean passenger tipping behavior. Cash tips are not captured like card tips.")

st.subheader("Daily revenue ($)")
st.line_chart(daily.set_index("pickup_date")[["total_revenue"]])
st.subheader("Daily accepted trips")
st.line_chart(daily.set_index("pickup_date")[["total_trips"]])
st.subheader("Top pickup zones")
st.bar_chart(zones.set_index("pickup_zone")[["total_trips"]])
st.dataframe(zones,use_container_width=True)
