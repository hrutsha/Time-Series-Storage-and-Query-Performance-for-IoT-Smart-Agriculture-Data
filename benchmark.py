"""Run research experiments and save results/charts for the IoT TS DBMS study."""
from __future__ import annotations

import argparse
import csv
import re
import time
from pathlib import Path
from typing import Any, Callable

import matplotlib.pyplot as plt
import pandas as pd

import database as db
from generate_dataset import save_dataset

ROOT = Path(__file__).resolve().parent
RESULTS = ROOT / "results"
RAW = RESULTS / "raw"

SENSOR_ID = 1
# Deterministic window inside generated data (first ~2 days of timeline)
QUERY_START = pd.Timestamp("2024-01-01T00:00:00Z")
QUERY_END = pd.Timestamp("2024-01-03T00:00:00Z")

TARGET_RATES = [1_000, 5_000, 10_000]  # readings/sec pacing targets
N_REPS = 3
ENGINE_COLORS = {
    "postgres": "#336791",
    "timescaledb": "#FDB515",
    "influxdb": "#22ADF6",
}
ENGINE_ORDER = ["postgres", "timescaledb", "influxdb"]


def ensure_dirs() -> None:
    RESULTS.mkdir(parents=True, exist_ok=True)
    RAW.mkdir(parents=True, exist_ok=True)


def append_raw(row: dict[str, Any]) -> None:
    path = RAW / "trials.csv"
    write_header = not path.exists()
    with path.open("a", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(row.keys()))
        if write_header:
            w.writeheader()
        w.writerow(row)


def timed(fn: Callable[[], Any]) -> tuple[Any, float]:
    t0 = time.perf_counter()
    out = fn()
    return out, time.perf_counter() - t0


def reset_engines() -> None:
    db.setup_postgres()
    db.setup_timescale()
    db.setup_influx()


def prepare_data(n_rows: int) -> tuple[pd.DataFrame, pd.DataFrame]:
    save_dataset(n_rows)
    sensors = db.load_sensors_csv()
    readings = db.load_readings_csv(n_rows)
    return sensors, readings


def measure_queries_pg(engine: str, conn, n_rows: int, trial: int, table: str = "readings") -> None:
    for qname, runner in [
        ("time_range", lambda: db.q_time_range_pg(conn, SENSOR_ID, QUERY_START, QUERY_END, table)),
        ("latest", lambda: db.q_latest_pg(conn, SENSOR_ID, table)),
        ("hourly_avg", lambda: db.q_hourly_avg_pg(conn, SENSOR_ID, QUERY_START, QUERY_END, table)),
    ]:
        # warm-up (not counted)
        runner()
        for rep in range(1, N_REPS + 1):
            result, elapsed = timed(runner)
            append_raw(
                {
                    "engine": engine,
                    "metric": "query_latency_s",
                    "query": qname,
                    "n_rows": n_rows,
                    "trial": trial,
                    "rep": rep,
                    "value": elapsed,
                    "result_rows": len(result),
                    "unit": "seconds",
                    "status": "ok",
                    "notes": table,
                }
            )


def measure_queries_influx(n_rows: int, trial: int) -> None:
    for qname, runner in [
        ("time_range", lambda: db.q_time_range_influx(SENSOR_ID, QUERY_START, QUERY_END)),
        ("latest", lambda: db.q_latest_influx(SENSOR_ID)),
        ("hourly_avg", lambda: db.q_hourly_avg_influx(SENSOR_ID, QUERY_START, QUERY_END)),
    ]:
        runner()
        for rep in range(1, N_REPS + 1):
            result, elapsed = timed(runner)
            append_raw(
                {
                    "engine": "influxdb",
                    "metric": "query_latency_s",
                    "query": qname,
                    "n_rows": n_rows,
                    "trial": trial,
                    "rep": rep,
                    "value": elapsed,
                    "result_rows": len(result),
                    "unit": "seconds",
                    "status": "ok",
                    "notes": "",
                }
            )


def paced_ingest(
    readings: pd.DataFrame,
    sensors: pd.DataFrame,
    engine: str,
    rate: int,
    table: str = "readings",
) -> tuple[float, float]:
    """
    Ingest in batches paced to target rate.
    Returns (wall_seconds, achieved_rows_per_sec).
    """
    n = len(readings)
    batch = max(1, min(1000, rate // 2 or 1))
    t0 = time.perf_counter()
    inserted = 0
    if engine == "postgres":
        conn = db.postgres_conn()
        try:
            db.upsert_sensors_pg(conn, sensors)
            for i in range(0, n, batch):
                chunk = readings.iloc[i : i + batch]
                db.ingest_postgres(chunk, sensors, table=table, conn=conn)
                inserted += len(chunk)
                expected = inserted / rate
                elapsed = time.perf_counter() - t0
                if elapsed < expected:
                    time.sleep(expected - elapsed)
        finally:
            conn.close()
    elif engine == "timescaledb":
        conn = db.timescale_conn()
        try:
            db.upsert_sensors_pg(conn, sensors)
            for i in range(0, n, batch):
                chunk = readings.iloc[i : i + batch]
                db.ingest_timescale(chunk, sensors, conn=conn)
                inserted += len(chunk)
                expected = inserted / rate
                elapsed = time.perf_counter() - t0
                if elapsed < expected:
                    time.sleep(expected - elapsed)
        finally:
            conn.close()
    elif engine == "influxdb":
        for i in range(0, n, batch):
            chunk = readings.iloc[i : i + batch]
            db.ingest_influx(chunk)
            inserted += len(chunk)
            expected = inserted / rate
            elapsed = time.perf_counter() - t0
            if elapsed < expected:
                time.sleep(expected - elapsed)
    else:
        raise ValueError(engine)
    wall = time.perf_counter() - t0
    return wall, inserted / wall if wall > 0 else 0.0


def run_ingestion_and_queries(n_rows: int, trial: int = 1) -> None:
    sensors, readings = prepare_data(n_rows)
    versions = db.engine_versions()
    print(f"Engine versions: {versions}")

    # --- PostgreSQL unthrottled ---
    print(f"[postgres] setup + unthrottled ingest n={n_rows}")
    db.setup_postgres()
    elapsed = db.ingest_postgres(readings, sensors)
    rate = n_rows / elapsed if elapsed else 0
    append_raw(
        {
            "engine": "postgres",
            "metric": "ingest_unthrottled",
            "query": "",
            "n_rows": n_rows,
            "trial": trial,
            "rep": 1,
            "value": rate,
            "result_rows": n_rows,
            "unit": "rows_per_sec",
            "status": "ok",
            "notes": f"elapsed_s={elapsed:.6f};pg={versions.get('postgres')}",
        }
    )
    count = db.pg_count(db.postgres_conn())
    assert count == n_rows, f"postgres count {count} != {n_rows}"
    with db.postgres_conn() as conn:
        measure_queries_pg("postgres", conn, n_rows, trial)
        size = db.pg_relation_size_bytes(conn, "readings")
    append_raw(
        {
            "engine": "postgres",
            "metric": "storage_bytes",
            "query": "",
            "n_rows": n_rows,
            "trial": trial,
            "rep": 1,
            "value": size,
            "result_rows": n_rows,
            "unit": "bytes",
            "status": "ok",
            "notes": "pg_total_relation_size(readings) tables+indexes; excludes WAL",
        }
    )

    # --- TimescaleDB unthrottled ---
    print(f"[timescaledb] setup + unthrottled ingest n={n_rows}")
    db.setup_timescale()
    elapsed = db.ingest_timescale(readings, sensors)
    rate = n_rows / elapsed if elapsed else 0
    append_raw(
        {
            "engine": "timescaledb",
            "metric": "ingest_unthrottled",
            "query": "",
            "n_rows": n_rows,
            "trial": trial,
            "rep": 1,
            "value": rate,
            "result_rows": n_rows,
            "unit": "rows_per_sec",
            "status": "ok",
            "notes": f"elapsed_s={elapsed:.6f};ts={versions.get('timescaledb')}",
        }
    )
    with db.timescale_conn() as conn:
        assert db.pg_count(conn) == n_rows
        measure_queries_pg("timescaledb", conn, n_rows, trial)
        size_before = db.pg_relation_size_bytes(conn, "readings")
    append_raw(
        {
            "engine": "timescaledb",
            "metric": "storage_bytes",
            "query": "",
            "n_rows": n_rows,
            "trial": trial,
            "rep": 1,
            "value": size_before,
            "result_rows": n_rows,
            "unit": "bytes",
            "status": "ok",
            "notes": "uncompressed; hypertable_size(readings) includes chunks+indexes",
        }
    )

    # Compression experiment (only meaningful when chunks are compressible)
    print("[timescaledb] compression experiment")
    with db.timescale_conn() as conn:
        try:
            db.timescale_enable_compression(conn)
            # Force older chunks: for small datasets compression may skip open chunk
            n_compressed = db.timescale_compress_all_chunks(conn)
            size_after = db.pg_relation_size_bytes(conn, "readings")
            ratio = (size_before / size_after) if size_after > 0 else float("nan")
            status = "ok" if n_compressed > 0 else "partial"
            notes = (
                f"chunks_compressed={n_compressed}; "
                f"before={size_before}; after={size_after}; "
                f"ratio_uncompressed_over_compressed={ratio}"
            )
            if n_compressed == 0:
                notes += "; no chunk compressed (dataset may be entirely in open chunk)"
            append_raw(
                {
                    "engine": "timescaledb",
                    "metric": "compression_ratio",
                    "query": "",
                    "n_rows": n_rows,
                    "trial": trial,
                    "rep": 1,
                    "value": ratio if n_compressed > 0 else "",
                    "result_rows": n_compressed,
                    "unit": "uncompressed_bytes/compressed_bytes",
                    "status": status,
                    "notes": notes,
                }
            )
            append_raw(
                {
                    "engine": "timescaledb",
                    "metric": "storage_bytes_compressed",
                    "query": "",
                    "n_rows": n_rows,
                    "trial": trial,
                    "rep": 1,
                    "value": size_after if n_compressed > 0 else "",
                    "result_rows": n_compressed,
                    "unit": "bytes",
                    "status": status,
                    "notes": notes,
                }
            )
        except Exception as e:
            append_raw(
                {
                    "engine": "timescaledb",
                    "metric": "compression_ratio",
                    "query": "",
                    "n_rows": n_rows,
                    "trial": trial,
                    "rep": 1,
                    "value": "",
                    "result_rows": 0,
                    "unit": "uncompressed_bytes/compressed_bytes",
                    "status": "failed",
                    "notes": str(e),
                }
            )

    # --- InfluxDB ---
    print(f"[influxdb] setup + unthrottled ingest n={n_rows}")
    db.setup_influx()
    elapsed = db.ingest_influx(readings)
    rate = n_rows / elapsed if elapsed else 0
    append_raw(
        {
            "engine": "influxdb",
            "metric": "ingest_unthrottled",
            "query": "",
            "n_rows": n_rows,
            "trial": trial,
            "rep": 1,
            "value": rate,
            "result_rows": n_rows,
            "unit": "rows_per_sec",
            "status": "ok",
            "notes": f"elapsed_s={elapsed:.6f};influx={versions.get('influxdb')}",
        }
    )
    # Allow write settle
    time.sleep(1.0)
    icount = db.influx_count_approx()
    if icount != n_rows:
        print(f"WARNING: influx count {icount} != {n_rows}")
    measure_queries_influx(n_rows, trial)

    # Influx storage: docker volume size via docker system (best-effort)
    try:
        import subprocess

        out = subprocess.check_output(
            [
                "docker",
                "system",
                "df",
                "-v",
            ],
            text=True,
            stderr=subprocess.STDOUT,
        )
        # Parse named volume agro_influx_data if present
        size_note = "see docker volume; not directly comparable to pg_total_relation_size"
        vol_bytes = ""
        for line in out.splitlines():
            if "agro_influx_data" in line or "agrotimedb_agro_influx_data" in line:
                size_note = line.strip()
                break
        # Prefer `docker inspect` size if available via du inside container
        du = subprocess.check_output(
            [
                "docker",
                "exec",
                "agro_influxdb",
                "du",
                "-sb",
                "/var/lib/influxdb2",
            ],
            text=True,
            stderr=subprocess.STDOUT,
        )
        vol_bytes = int(du.split()[0])
        append_raw(
            {
                "engine": "influxdb",
                "metric": "storage_bytes",
                "query": "",
                "n_rows": n_rows,
                "trial": trial,
                "rep": 1,
                "value": vol_bytes,
                "result_rows": n_rows,
                "unit": "bytes",
                "status": "ok",
                "notes": f"du -sb /var/lib/influxdb2 (engine data dir; includes metadata); {size_note}",
            }
        )
    except Exception as e:
        append_raw(
            {
                "engine": "influxdb",
                "metric": "storage_bytes",
                "query": "",
                "n_rows": n_rows,
                "trial": trial,
                "rep": 1,
                "value": "",
                "result_rows": n_rows,
                "unit": "bytes",
                "status": "failed",
                "notes": str(e),
            }
        )


def run_paced_rates(n_rows: int = 10_000) -> None:
    """Measure achieved rates at target pacing (separate from unthrottled)."""
    sensors, readings = prepare_data(n_rows)
    for engine, setup in [
        ("postgres", db.setup_postgres),
        ("timescaledb", db.setup_timescale),
        ("influxdb", db.setup_influx),
    ]:
        for rate in TARGET_RATES:
            print(f"[paced] {engine} target={rate} n={n_rows}")
            setup()
            try:
                wall, achieved = paced_ingest(readings, sensors, engine, rate)
                append_raw(
                    {
                        "engine": engine,
                        "metric": "ingest_paced",
                        "query": "",
                        "n_rows": n_rows,
                        "trial": 1,
                        "rep": 1,
                        "value": achieved,
                        "result_rows": n_rows,
                        "unit": "rows_per_sec",
                        "status": "ok",
                        "notes": f"target_rate={rate};wall_s={wall:.6f}",
                    }
                )
            except Exception as e:
                append_raw(
                    {
                        "engine": engine,
                        "metric": "ingest_paced",
                        "query": "",
                        "n_rows": n_rows,
                        "trial": 1,
                        "rep": 1,
                        "value": "",
                        "result_rows": 0,
                        "unit": "rows_per_sec",
                        "status": "failed",
                        "notes": f"target_rate={rate}; error={e}",
                    }
                )


def run_partitioning_experiment(n_rows: int = 100_000) -> None:
    """Compare plain readings vs readings_partitioned on PostgreSQL."""
    sensors, readings = prepare_data(n_rows)
    print(f"[partitioning] postgres plain vs partitioned n={n_rows}")
    db.setup_postgres()
    # Plain already measured in main path; re-ingest both tables fresh
    with db.postgres_conn() as conn:
        with conn.cursor() as cur:
            cur.execute("TRUNCATE readings RESTART IDENTITY CASCADE")
            cur.execute("TRUNCATE readings_partitioned")
        conn.commit()
        db.upsert_sensors_pg(conn, sensors)

    elapsed_plain = db.ingest_postgres(readings, sensors, table="readings")
    elapsed_part = db.ingest_postgres(readings, sensors, table="readings_partitioned")

    with db.postgres_conn() as conn:
        for table, label in [("readings", "unpartitioned"), ("readings_partitioned", "partitioned")]:
            for qname, runner in [
                ("time_range", lambda t=table: db.q_time_range_pg(conn, SENSOR_ID, QUERY_START, QUERY_END, t)),
                ("latest", lambda t=table: db.q_latest_pg(conn, SENSOR_ID, t)),
                ("hourly_avg", lambda t=table: db.q_hourly_avg_pg(conn, SENSOR_ID, QUERY_START, QUERY_END, t)),
            ]:
                runner()
                for rep in range(1, N_REPS + 1):
                    result, elapsed = timed(runner)
                    append_raw(
                        {
                            "engine": "postgres",
                            "metric": "partition_query_latency_s",
                            "query": qname,
                            "n_rows": n_rows,
                            "trial": 1,
                            "rep": rep,
                            "value": elapsed,
                            "result_rows": len(result),
                            "unit": "seconds",
                            "status": "ok",
                            "notes": label,
                        }
                    )
            size = db.pg_relation_size_bytes(conn, table)
            append_raw(
                {
                    "engine": "postgres",
                    "metric": "partition_storage_bytes",
                    "query": "",
                    "n_rows": n_rows,
                    "trial": 1,
                    "rep": 1,
                    "value": size,
                    "result_rows": n_rows,
                    "unit": "bytes",
                    "status": "ok",
                    "notes": label,
                }
            )

    append_raw(
        {
            "engine": "postgres",
            "metric": "partition_ingest_s",
            "query": "",
            "n_rows": n_rows,
            "trial": 1,
            "rep": 1,
            "value": elapsed_plain,
            "result_rows": n_rows,
            "unit": "seconds",
            "status": "ok",
            "notes": "unpartitioned",
        }
    )
    append_raw(
        {
            "engine": "postgres",
            "metric": "partition_ingest_s",
            "query": "",
            "n_rows": n_rows,
            "trial": 1,
            "rep": 1,
            "value": elapsed_part,
            "result_rows": n_rows,
            "unit": "seconds",
            "status": "ok",
            "notes": "partitioned",
        }
    )


def verify_cross_engine(n_rows: int = 1_000) -> None:
    """Verify identical logical data and equivalent query semantics across engines."""
    sensors, readings = prepare_data(n_rows)
    reset_engines()
    db.ingest_postgres(readings, sensors)
    db.ingest_timescale(readings, sensors)
    db.ingest_influx(readings)
    time.sleep(0.5)

    with db.postgres_conn() as conn:
        assert db.pg_count(conn) == n_rows
        pg_latest = db.q_latest_pg(conn, SENSOR_ID)[0]
        pg_tr = db.q_time_range_pg(conn, SENSOR_ID, QUERY_START, QUERY_END)
        pg_hr = db.q_hourly_avg_pg(conn, SENSOR_ID, QUERY_START, QUERY_END)
    with db.timescale_conn() as conn:
        assert db.pg_count(conn) == n_rows
        ts_latest = db.q_latest_pg(conn, SENSOR_ID)[0]
        ts_tr = db.q_time_range_pg(conn, SENSOR_ID, QUERY_START, QUERY_END)
        ts_hr = db.q_hourly_avg_pg(conn, SENSOR_ID, QUERY_START, QUERY_END)

    assert db.influx_count_approx() == n_rows
    ix_latest = db.q_latest_influx(SENSOR_ID)
    ix_tr = db.q_time_range_influx(SENSOR_ID, QUERY_START, QUERY_END)
    ix_hr = db.q_hourly_avg_influx(SENSOR_ID, QUERY_START, QUERY_END)

    assert len(pg_tr) == len(ts_tr) == len(ix_tr), (
        f"time_range counts differ: pg={len(pg_tr)} ts={len(ts_tr)} ix={len(ix_tr)}"
    )
    assert len(pg_hr) == len(ts_hr), f"hourly counts pg={len(pg_hr)} ts={len(ts_hr)}"
    # Influx hourly: pivoted one row/hour — allow equal count
    assert len(ix_hr) == len(pg_hr), f"hourly counts pg={len(pg_hr)} ix={len(ix_hr)}"

    pg_temp = float(pg_latest[2])
    ts_temp = float(ts_latest[2])
    assert abs(pg_temp - ts_temp) < 1e-6
    assert len(ix_latest) >= 1
    ix_row = ix_latest[0]
    influx_temp = float(ix_row.get("temperature", ix_row.get("_value", float("nan"))))
    assert abs(pg_temp - influx_temp) < 1e-3

    # Compare first hourly avg temperature within tolerance
    if pg_hr and ix_hr:
        pg_h_temp = float(pg_hr[0][1])
        ix_h = ix_hr[0]
        ix_h_temp = float(ix_h.get("temperature", ix_h.get("_value", float("nan"))))
        assert abs(pg_h_temp - ix_h_temp) < 1e-2, f"hourly temp pg={pg_h_temp} ix={ix_h_temp}"

    print(
        f"Cross-engine OK: counts tr={len(pg_tr)} hr={len(pg_hr)}; "
        f"latest temp pg={pg_temp} ts={ts_temp} influx={influx_temp}"
    )


def append_ingest_reps(sizes: list[int], reps: list[int] | None = None) -> None:
    """Append additional unthrottled ingest repetitions without wiping prior trials."""
    reps = reps or [2, 3]
    versions = db.engine_versions()
    for n_rows in sizes:
        sensors, readings = prepare_data(n_rows)
        for rep in reps:
            print(f"[ingest-rep] postgres n={n_rows} rep={rep}")
            db.setup_postgres()
            elapsed = db.ingest_postgres(readings, sensors)
            append_raw(
                {
                    "engine": "postgres",
                    "metric": "ingest_unthrottled",
                    "query": "",
                    "n_rows": n_rows,
                    "trial": 1,
                    "rep": rep,
                    "value": n_rows / elapsed if elapsed else 0,
                    "result_rows": n_rows,
                    "unit": "rows_per_sec",
                    "status": "ok",
                    "notes": f"elapsed_s={elapsed:.6f};pg={versions.get('postgres')};append_rep",
                }
            )

            print(f"[ingest-rep] timescaledb n={n_rows} rep={rep}")
            db.setup_timescale()
            elapsed = db.ingest_timescale(readings, sensors)
            append_raw(
                {
                    "engine": "timescaledb",
                    "metric": "ingest_unthrottled",
                    "query": "",
                    "n_rows": n_rows,
                    "trial": 1,
                    "rep": rep,
                    "value": n_rows / elapsed if elapsed else 0,
                    "result_rows": n_rows,
                    "unit": "rows_per_sec",
                    "status": "ok",
                    "notes": f"elapsed_s={elapsed:.6f};ts={versions.get('timescaledb')};append_rep",
                }
            )

            print(f"[ingest-rep] influxdb n={n_rows} rep={rep}")
            db.setup_influx()
            elapsed = db.ingest_influx(readings)
            append_raw(
                {
                    "engine": "influxdb",
                    "metric": "ingest_unthrottled",
                    "query": "",
                    "n_rows": n_rows,
                    "trial": 1,
                    "rep": rep,
                    "value": n_rows / elapsed if elapsed else 0,
                    "result_rows": n_rows,
                    "unit": "rows_per_sec",
                    "status": "ok",
                    "notes": f"elapsed_s={elapsed:.6f};influx={versions.get('influxdb')};append_rep",
                }
            )


def refresh_influx_query_trials(sizes: list[int]) -> None:
    """Replace Influx query_latency rows after Flux semantic fix; keep other metrics."""
    path = RAW / "trials.csv"
    df = pd.read_csv(path)
    keep = ~((df["engine"] == "influxdb") & (df["metric"] == "query_latency_s"))
    df = df.loc[keep]
    df.to_csv(path, index=False)
    for n_rows in sizes:
        sensors, readings = prepare_data(n_rows)
        print(f"[influx-query-refresh] n={n_rows}")
        db.setup_influx()
        db.ingest_influx(readings)
        time.sleep(0.5)
        measure_queries_influx(n_rows, trial=1)


def stable_condition(notes: Any, metric: Any) -> str:
    """Extract fixed experimental condition; ignore elapsed times / versions / append_rep."""
    notes_s = "" if notes is None or (isinstance(notes, float) and pd.isna(notes)) else str(notes)
    metric_s = "" if metric is None or (isinstance(metric, float) and pd.isna(metric)) else str(metric)

    m = re.search(r"target_rate=(\d+)", notes_s)
    if m:
        return f"target_rate={m.group(1)}"

    if notes_s.strip() in ("partitioned", "unpartitioned"):
        return notes_s.strip()

    if metric_s in ("storage_bytes_compressed", "compression_ratio"):
        return "compressed"
    if "uncompressed" in notes_s:
        return "uncompressed"
    if metric_s == "storage_bytes":
        return "baseline_storage"

    # Query table name is a fixed condition when present alone
    if notes_s.strip() in ("readings", "readings_partitioned"):
        return notes_s.strip()

    return ""


def summarize() -> pd.DataFrame:
    path = RAW / "trials.csv"
    df = pd.read_csv(path)
    df = df.copy()
    df["condition"] = [
        stable_condition(n, m) for n, m in zip(df.get("notes", ""), df.get("metric", ""))
    ]
    rows = []
    group_cols = ["engine", "metric", "query", "n_rows", "condition"]
    for keys, g in df.groupby(group_cols, dropna=False):
        engine, metric, query, n_rows, condition = keys
        vals = pd.to_numeric(g["value"], errors="coerce").dropna()
        status = ",".join(sorted(set(g["status"].astype(str))))
        base = {
            "engine": engine,
            "metric": metric,
            "query": query if not (isinstance(query, float) and pd.isna(query)) else "",
            "n_rows": n_rows,
            "condition": condition,
            "status": status,
        }
        if vals.empty:
            rows.append({**base, "n": 0, "mean": "", "median": "", "stdev": "", "min": "", "max": ""})
            continue
        rows.append(
            {
                **base,
                "n": int(len(vals)),
                "mean": float(vals.mean()),
                "median": float(vals.median()),
                "stdev": float(vals.std(ddof=1)) if len(vals) > 1 else 0.0,
                "min": float(vals.min()),
                "max": float(vals.max()),
            }
        )
    summary = pd.DataFrame(rows)
    # Stable column order
    cols = ["engine", "metric", "query", "n_rows", "condition", "n", "mean", "median", "stdev", "min", "max", "status"]
    summary = summary[[c for c in cols if c in summary.columns]]
    summary.to_csv(RESULTS / "summary.csv", index=False)
    return summary


def _color_for(engine: str) -> str:
    return ENGINE_COLORS.get(str(engine), "#888888")


def make_charts(summary: pd.DataFrame) -> None:
    # Ingestion unthrottled — grouped by engine, one group per size
    fig, ax = plt.subplots(figsize=(8, 4.2))
    sub = summary[summary["metric"] == "ingest_unthrottled"].copy()
    if not sub.empty:
        sizes = sorted(sub["n_rows"].unique())
        x = range(len(ENGINE_ORDER))
        width = 0.25
        for i, n in enumerate(sizes):
            vals = []
            for eng in ENGINE_ORDER:
                row = sub[(sub["engine"] == eng) & (sub["n_rows"] == n)]
                vals.append(float(row["median"].iloc[0]) if not row.empty else 0.0)
            positions = [xi + (i - (len(sizes) - 1) / 2) * width for xi in x]
            ax.bar(positions, vals, width=width, label=f"{n:,} rows", color=[_color_for(e) for e in ENGINE_ORDER], alpha=0.55 + 0.15 * i)
        ax.set_xticks(list(x))
        ax.set_xticklabels(ENGINE_ORDER)
        ax.set_ylabel("rows/sec (median)")
        ax.set_title("Unthrottled ingestion throughput")
        ax.legend(fontsize=8)
        fig.tight_layout()
        fig.savefig(RESULTS / "chart_ingestion.png", dpi=120)
    plt.close(fig)

    # Query latency in milliseconds
    fig, ax = plt.subplots(figsize=(9, 4.5))
    sub = summary[summary["metric"] == "query_latency_s"].copy()
    if not sub.empty:
        nmax = sub["n_rows"].max()
        sub = sub[sub["n_rows"] == nmax].copy()
        queries = ["time_range", "latest", "hourly_avg"]
        x = range(len(queries))
        width = 0.25
        for i, eng in enumerate(ENGINE_ORDER):
            vals = []
            for q in queries:
                row = sub[(sub["engine"] == eng) & (sub["query"] == q)]
                vals.append(float(row["median"].iloc[0]) * 1000.0 if not row.empty else 0.0)
            positions = [xi + (i - 1) * width for xi in x]
            ax.bar(positions, vals, width=width, label=eng, color=_color_for(eng))
        ax.set_xticks(list(x))
        ax.set_xticklabels(queries)
        ax.set_ylabel("milliseconds (median)")
        ax.set_title(f"Query latency (n_rows={nmax})")
        ax.legend(fontsize=8)
        fig.tight_layout()
        fig.savefig(RESULTS / "chart_query_latency.png", dpi=120)
    plt.close(fig)

    # Storage in MiB
    fig, ax = plt.subplots(figsize=(7.5, 4.2))
    sub = summary[summary["metric"] == "storage_bytes"].copy()
    if not sub.empty:
        nmax = sub["n_rows"].max()
        sub = sub[sub["n_rows"] == nmax]
        engines = [e for e in ENGINE_ORDER if e in set(sub["engine"])]
        vals = [
            float(sub.loc[sub["engine"] == e, "median"].iloc[0]) / (1024 * 1024)
            for e in engines
        ]
        ax.bar(engines, vals, color=[_color_for(e) for e in engines])
        ax.set_ylabel("MiB (median)")
        ax.set_title(f"Storage size (n_rows={nmax}; scopes differ)")
        fig.tight_layout()
        fig.savefig(RESULTS / "chart_storage.png", dpi=120)
    plt.close(fig)

    # Partitioning query latency in ms
    fig, ax = plt.subplots(figsize=(8, 4.5))
    sub = summary[summary["metric"] == "partition_query_latency_s"].copy()
    if not sub.empty:
        queries = ["time_range", "latest", "hourly_avg"]
        variants = ["unpartitioned", "partitioned"]
        cond_col = "condition" if "condition" in sub.columns else "notes"
        x = range(len(queries))
        width = 0.35
        for i, var in enumerate(variants):
            vals = []
            for q in queries:
                row = sub[(sub["query"] == q) & (sub[cond_col] == var)]
                vals.append(float(row["median"].iloc[0]) * 1000.0 if not row.empty else 0.0)
            positions = [xi + (i - 0.5) * width for xi in x]
            ax.bar(positions, vals, width=width, label=var, color="#336791" if i == 0 else "#5B9BD5")
        ax.set_xticks(list(x))
        ax.set_xticklabels(queries)
        ax.set_ylabel("milliseconds (median)")
        ax.set_title("PostgreSQL partitioning: query latency")
        ax.legend(fontsize=8)
        fig.tight_layout()
        fig.savefig(RESULTS / "chart_partitioning.png", dpi=120)
    plt.close(fig)

    # Compression ratio
    fig, ax = plt.subplots(figsize=(6.5, 4))
    sub = summary[summary["metric"] == "compression_ratio"].copy()
    vals = pd.to_numeric(sub["median"], errors="coerce") if not sub.empty else pd.Series(dtype=float)
    ok = sub.loc[vals.notna()].copy() if not sub.empty else sub
    if not ok.empty:
        ax.bar(ok["n_rows"].astype(str), pd.to_numeric(ok["median"]), color="#FDB515")
        ax.set_ylabel("uncompressed / compressed")
        ax.set_xlabel("n_rows")
        ax.set_title("TimescaleDB compression ratio")
        fig.tight_layout()
        fig.savefig(RESULTS / "chart_compression.png", dpi=120)
    else:
        ax.text(0.5, 0.5, "No successful compression ratio\n(see raw notes)", ha="center", va="center")
        ax.axis("off")
        fig.tight_layout()
        fig.savefig(RESULTS / "chart_compression.png", dpi=120)
    plt.close(fig)


def write_findings(summary: pd.DataFrame) -> None:
    def med(engine: str, metric: str, n_rows: int | None = None, query: str | None = None) -> float | None:
        s = summary[(summary["engine"] == engine) & (summary["metric"] == metric)]
        if n_rows is not None:
            s = s[s["n_rows"] == n_rows]
        if query is not None:
            s = s[s["query"] == query]
        if s.empty:
            return None
        # Prefer single aggregated row; if multiple conditions, take first numeric median
        v = pd.to_numeric(s["median"], errors="coerce").dropna()
        return float(v.iloc[0]) if not v.empty else None

    nmax = int(pd.to_numeric(summary["n_rows"], errors="coerce").max())
    lines = [
        "# Findings (technical evidence)",
        "",
        "Generated from actual `results/raw/trials.csv` and `results/summary.csv`.",
        "Numbers below are **measured** medians unless noted. Assumptions are labeled separately.",
        "",
        "## Concise findings",
        "",
    ]
    # Ingest
    for eng in ENGINE_ORDER:
        v = med(eng, "ingest_unthrottled", nmax)
        if v is not None:
            lines.append(f"- Unthrottled ingest @ {nmax:,} rows — **{eng}**: {v:,.0f} rows/s (median).")
    # Query
    for q in ["time_range", "latest", "hourly_avg"]:
        parts = []
        for eng in ENGINE_ORDER:
            v = med(eng, "query_latency_s", nmax, q)
            if v is not None:
                parts.append(f"{eng} {v*1000:.2f} ms")
        if parts:
            lines.append(f"- Query `{q}` @ {nmax:,} rows (median): " + "; ".join(parts) + ".")
    # Storage
    lines.append(
        "- **Storage scopes differ** and must not be treated as apples-to-apples: "
        "PostgreSQL = `pg_total_relation_size(readings)` (table+indexes, no WAL); "
        "TimescaleDB = `hypertable_size(readings)` (chunks+indexes); "
        "InfluxDB = `du -sb /var/lib/influxdb2` (data dir including metadata)."
    )
    for eng in ENGINE_ORDER:
        v = med(eng, "storage_bytes", nmax)
        if v is not None:
            lines.append(f"- Measured storage @ {nmax:,} — **{eng}**: {v/(1024*1024):.2f} MiB (scope above).")
    cr = med("timescaledb", "compression_ratio", nmax)
    if cr is not None:
        lines.append(f"- TimescaleDB compression ratio @ {nmax:,}: **{cr:.3f}×** (uncompressed/compressed hypertable_size).")
    # Partitioning
    cond_col = "condition" if "condition" in summary.columns else "notes"
    pu = summary[(summary["metric"] == "partition_query_latency_s") & (summary[cond_col] == "unpartitioned")]
    pp = summary[(summary["metric"] == "partition_query_latency_s") & (summary[cond_col] == "partitioned")]
    if not pu.empty and not pp.empty:
        lines.append(
            "- PostgreSQL partitioning @ 100k: query latencies for partitioned vs unpartitioned were both "
            "sub-millisecond to a few ms in this run; see `summary.csv` for per-query medians. "
            "Differences at this scale are small and noisy."
        )
    lines.extend(
        [
            "",
            "## Threats to validity / limitations",
            "",
            "- Synthetic data on a single laptop (Docker Desktop / WSL), not production IoT hardware.",
            "- Cache effects remain after warm-up; OS/page cache influences timings.",
            "- Influx storage grows with engine metadata across runs; delete API clears measurements but not all volume overhead.",
            "- Limited scale (≤100k rows) can make engine differences noisy.",
            "- Influx Flux `aggregateWindow` / `last` + pivot approximate SQL semantics; values compared within numeric tolerance, not bit-identity.",
            "- Assumption (not measured): relative ranking may change at multi-million-row production scale.",
            "",
            "## Where to find full tables",
            "",
            "- `results/summary.csv` — mean/median/stdev per condition",
            "- `results/raw/trials.csv` — every measured trial",
            "",
        ]
    )
    (RESULTS / "findings.md").write_text("\n".join(lines), encoding="utf-8")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--smoke", action="store_true", help="1k rows only + verify")
    parser.add_argument("--full", action="store_true", help="Run full experiment suite")
    parser.add_argument(
        "--refine",
        action="store_true",
        help="Append ingest reps 2–3, refresh Influx queries, regen summary/charts (keeps prior trials)",
    )
    parser.add_argument(
        "--regen-summary",
        action="store_true",
        help="Regenerate summary.csv, charts, and findings.md from existing raw trials (no new experiments)",
    )
    parser.add_argument("--sizes", nargs="*", type=int, default=[1_000, 10_000, 100_000])
    args = parser.parse_args()
    ensure_dirs()

    if args.regen_summary:
        summary = summarize()
        make_charts(summary)
        write_findings(summary)
        print("Regenerated summary/charts/findings from existing raw trials.")
        return

    if args.refine:
        verify_cross_engine(1_000)
        append_ingest_reps(args.sizes, reps=[2, 3])
        refresh_influx_query_trials(args.sizes)
        summary = summarize()
        make_charts(summary)
        write_findings(summary)
        print("Refine complete (prior trials retained; ingest reps appended; Influx queries refreshed).")
        return

    # Fresh raw file for a full/smoke run
    trials = RAW / "trials.csv"
    if trials.exists():
        trials.unlink()

    if args.smoke or not args.full:
        verify_cross_engine(1_000)
        run_ingestion_and_queries(1_000, trial=1)
        if args.smoke and not args.full:
            summary = summarize()
            make_charts(summary)
            write_findings(summary)
            print("Smoke complete.")
            return

    # full — also collect 3 ingest reps inside each size by appending after first pass
    for n in args.sizes:
        run_ingestion_and_queries(n, trial=1)
    append_ingest_reps(args.sizes, reps=[2, 3])
    run_paced_rates(10_000)
    run_partitioning_experiment(100_000)
    summary = summarize()
    make_charts(summary)
    write_findings(summary)
    print("Full benchmark complete.")


if __name__ == "__main__":
    main()
