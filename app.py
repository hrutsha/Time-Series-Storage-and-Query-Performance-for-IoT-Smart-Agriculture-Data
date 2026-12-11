"""Minimal Streamlit dashboard for AgroTimeDB benchmark results."""
from __future__ import annotations

from pathlib import Path

import pandas as pd
import streamlit as st

ROOT = Path(__file__).resolve().parent
RESULTS = ROOT / "results"
DATA = ROOT / "data"

st.set_page_config(page_title="AgroTimeDB Results", layout="wide")
st.title("AgroTimeDB")
st.caption("Time-series storage/query comparison: PostgreSQL vs TimescaleDB vs InfluxDB")

summary_path = RESULTS / "summary.csv"
raw_path = RESULTS / "raw" / "trials.csv"
findings_path = RESULTS / "findings.md"

if not summary_path.exists():
    st.warning("No results yet. Run: `python benchmark.py --full`")
    st.stop()

summary = pd.read_csv(summary_path)
st.subheader("Summary metrics")
st.dataframe(summary, use_container_width=True)

st.subheader("Charts")
for name, label in [
    ("chart_ingestion.png", "Ingestion throughput"),
    ("chart_query_latency.png", "Query latency"),
    ("chart_storage.png", "Storage size"),
    ("chart_compression.png", "Compression"),
    ("chart_partitioning.png", "Partitioning"),
]:
    path = RESULTS / name
    if path.exists():
        st.markdown(f"**{label}**")
        st.image(str(path))

if findings_path.exists():
    st.subheader("Findings / threats to validity")
    st.markdown(findings_path.read_text(encoding="utf-8"))

sample_path = DATA / "readings_1000.csv"
if sample_path.exists():
    st.subheader("Sample sensor readings (1k)")
    st.dataframe(pd.read_csv(sample_path).head(50), use_container_width=True)

if raw_path.exists():
    with st.expander("Raw trial rows"):
        st.dataframe(pd.read_csv(raw_path), use_container_width=True)
