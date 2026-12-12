"""Streamlit dashboard for the IoT smart-agriculture time-series DBMS study."""
from __future__ import annotations

from pathlib import Path

import pandas as pd
import streamlit as st

ROOT = Path(__file__).resolve().parent
RESULTS = ROOT / "results"
DATA = ROOT / "data"

OFFICIAL_TITLE = (
    "Time-Series Storage and Query Performance for IoT Smart Agriculture Data"
)

ENGINE_COLORS = {
    "postgres": "#336791",
    "timescaledb": "#FDB515",
    "influxdb": "#22ADF6",
}

st.set_page_config(page_title=OFFICIAL_TITLE, layout="wide")
st.title(OFFICIAL_TITLE)
st.caption("Comparative study — PostgreSQL · TimescaleDB · InfluxDB")

summary_path = RESULTS / "summary.csv"
raw_path = RESULTS / "raw" / "trials.csv"
findings_path = RESULTS / "findings.md"

if not summary_path.exists():
    st.warning("No results yet. Run: `python benchmark.py --full`")
    st.stop()

summary = pd.read_csv(summary_path)
raw = pd.read_csv(raw_path) if raw_path.exists() else pd.DataFrame()
sensors_path = DATA / "sensors.csv"
sensors = pd.read_csv(sensors_path) if sensors_path.exists() else pd.DataFrame()

n_engines = int(summary["engine"].nunique()) if not summary.empty else 3
n_sensors = int(len(sensors)) if not sensors.empty else 20
max_rows = int(pd.to_numeric(summary["n_rows"], errors="coerce").max()) if not summary.empty else 0
n_meas = int(len(raw)) if not raw.empty else 0

k1, k2, k3, k4 = st.columns(4)
k1.metric("Database engines", n_engines)
k2.metric("Simulated sensors", n_sensors)
k3.metric("Max dataset size", f"{max_rows:,}")
k4.metric("Experimental measurements", f"{n_meas:,}")

tab_overview, tab_exp, tab_data, tab_find = st.tabs(
    ["Overview", "Experiments", "Dataset", "Findings"]
)

CHARTS = [
    ("chart_ingestion.png", "Ingestion throughput"),
    ("chart_query_latency.png", "Query latency (ms)"),
    ("chart_storage.png", "Storage size (MiB)"),
    ("chart_compression.png", "Compression ratio"),
    ("chart_partitioning.png", "Partitioning latency (ms)"),
]


def show_charts_grid(names: list[tuple[str, str]]) -> None:
    existing = [(n, lab) for n, lab in names if (RESULTS / n).exists()]
    for i in range(0, len(existing), 2):
        cols = st.columns(2)
        for j, col in enumerate(cols):
            if i + j >= len(existing):
                break
            name, label = existing[i + j]
            with col:
                st.markdown(f"**{label}**")
                st.image(str(RESULTS / name), use_container_width=True)


with tab_overview:
    st.subheader("Key charts")
    show_charts_grid(CHARTS[:4])
    st.info(
        "Storage scopes differ: PostgreSQL uses `pg_total_relation_size` (table+indexes); "
        "TimescaleDB uses `hypertable_size` (chunks+indexes); InfluxDB uses `du` on the "
        "engine data directory (includes metadata). Values are not directly comparable."
    )
    legend = " · ".join(
        f"<span style='color:{c}'>■</span> {e}" for e, c in ENGINE_COLORS.items()
    )
    st.markdown(f"**Engine colors:** {legend}", unsafe_allow_html=True)

with tab_exp:
    st.subheader("Charts")
    show_charts_grid(CHARTS)
    st.subheader("Summary metrics")
    # Display latency helpers
    view = summary.copy()
    st.dataframe(view, use_container_width=True, hide_index=True)
    st.caption(
        "Query latency in raw trials is stored in seconds; charts convert to milliseconds. "
        "Storage charts use MiB (bytes / 1024²)."
    )
    if not raw.empty:
        with st.expander("Raw trial measurements"):
            st.dataframe(raw, use_container_width=True, hide_index=True)

with tab_data:
    st.subheader("Sensors")
    if not sensors.empty:
        st.dataframe(sensors, use_container_width=True, hide_index=True)
    sample_path = DATA / "readings_1000.csv"
    if sample_path.exists():
        st.subheader("Sample readings (first 50 of 1,000)")
        st.dataframe(pd.read_csv(sample_path).head(50), use_container_width=True, hide_index=True)
    sizes = []
    for p in sorted(DATA.glob("readings_*.csv")):
        try:
            n = int(p.stem.split("_")[1])
            sizes.append({"file": p.name, "rows": n})
        except (IndexError, ValueError):
            continue
    if sizes:
        st.subheader("Dataset files")
        st.dataframe(pd.DataFrame(sizes), use_container_width=True, hide_index=True)

with tab_find:
    st.subheader("Research findings")
    if findings_path.exists():
        # Render findings once (no section re-assembly that duplicated Concise findings)
        st.markdown(findings_path.read_text(encoding="utf-8"))
    else:
        st.warning("findings.md missing")
    with st.expander("Detailed summary table"):
        st.dataframe(summary, use_container_width=True, hide_index=True)
