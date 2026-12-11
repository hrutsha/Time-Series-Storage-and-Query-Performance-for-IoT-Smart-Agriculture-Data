"""Run AgroTimeDB research experiments and save results/charts."""
from __future__ import annotations

import argparse
import csv
import statistics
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
            "notes": "pg_total_relation_size(readings) includes indexes; excludes WAL",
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
            "notes": "uncompressed; pg_total_relation_size(readings)",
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
    """Smoke check that latest temperature matches within tolerance."""
    sensors, readings = prepare_data(n_rows)
    reset_engines()
    db.ingest_postgres(readings, sensors)
    db.ingest_timescale(readings, sensors)
    db.ingest_influx(readings)
    time.sleep(0.5)

    with db.postgres_conn() as conn:
        pg = db.q_latest_pg(conn, SENSOR_ID)[0]
    with db.timescale_conn() as conn:
        ts = db.q_latest_pg(conn, SENSOR_ID)[0]
    influx_rows = db.q_latest_influx(SENSOR_ID)
    # influx last() returns one record per field
    temps = [r for r in influx_rows if r.get("_field") == "temperature"]
    assert temps, "influx latest temperature missing"
    influx_temp = float(temps[0]["_value"])
    pg_temp = float(pg[2])
    ts_temp = float(ts[2])
    assert abs(pg_temp - ts_temp) < 1e-6
    assert abs(pg_temp - influx_temp) < 1e-3
    print(f"Cross-engine latest temp OK: pg={pg_temp} ts={ts_temp} influx={influx_temp}")


def summarize() -> pd.DataFrame:
    path = RAW / "trials.csv"
    df = pd.read_csv(path)
    rows = []
    group_cols = ["engine", "metric", "query", "n_rows", "notes"]
    for keys, g in df.groupby(group_cols, dropna=False):
        engine, metric, query, n_rows, notes = keys
        vals = pd.to_numeric(g["value"], errors="coerce").dropna()
        if vals.empty:
            rows.append(
                {
                    "engine": engine,
                    "metric": metric,
                    "query": query,
                    "n_rows": n_rows,
                    "notes": notes,
                    "n": 0,
                    "mean": "",
                    "median": "",
                    "stdev": "",
                    "min": "",
                    "max": "",
                    "status": ",".join(sorted(set(g["status"].astype(str)))),
                }
            )
            continue
        rows.append(
            {
                "engine": engine,
                "metric": metric,
                "query": query,
                "n_rows": n_rows,
                "notes": notes,
                "n": len(vals),
                "mean": float(vals.mean()),
                "median": float(vals.median()),
                "stdev": float(vals.std(ddof=1)) if len(vals) > 1 else 0.0,
                "min": float(vals.min()),
                "max": float(vals.max()),
                "status": ",".join(sorted(set(g["status"].astype(str)))),
            }
        )
    summary = pd.DataFrame(rows)
    summary.to_csv(RESULTS / "summary.csv", index=False)
    return summary


def make_charts(summary: pd.DataFrame) -> None:
    # Ingestion unthrottled
    fig, ax = plt.subplots(figsize=(7, 4))
    sub = summary[summary["metric"] == "ingest_unthrottled"].copy()
    if not sub.empty:
        for n, g in sub.groupby("n_rows"):
            ax.bar(
                [f"{e}\n{n}" for e in g["engine"]],
                g["median"].astype(float),
                label=str(n),
            )
        ax.set_ylabel("rows/sec (median)")
        ax.set_title("Unthrottled ingestion throughput")
        fig.tight_layout()
        fig.savefig(RESULTS / "chart_ingestion.png", dpi=120)
    plt.close(fig)

    # Query latency
    fig, ax = plt.subplots(figsize=(8, 4))
    sub = summary[summary["metric"] == "query_latency_s"].copy()
    if not sub.empty:
        # Use largest n_rows present
        nmax = sub["n_rows"].max()
        sub = sub[sub["n_rows"] == nmax]
        labels = [f"{r.engine}/{r.query}" for r in sub.itertuples()]
        ax.bar(range(len(sub)), sub["median"].astype(float))
        ax.set_xticks(range(len(sub)))
        ax.set_xticklabels(labels, rotation=45, ha="right", fontsize=8)
        ax.set_ylabel("seconds (median)")
        ax.set_title(f"Query latency (n_rows={nmax})")
        fig.tight_layout()
        fig.savefig(RESULTS / "chart_query_latency.png", dpi=120)
    plt.close(fig)

    # Storage
    fig, ax = plt.subplots(figsize=(7, 4))
    sub = summary[summary["metric"] == "storage_bytes"].copy()
    if not sub.empty:
        nmax = sub["n_rows"].max()
        sub = sub[sub["n_rows"] == nmax]
        ax.bar(sub["engine"], sub["median"].astype(float) / (1024 * 1024))
        ax.set_ylabel("MiB (median)")
        ax.set_title(f"Storage size (n_rows={nmax}; scopes differ — see notes)")
        fig.tight_layout()
        fig.savefig(RESULTS / "chart_storage.png", dpi=120)
    plt.close(fig)

    # Partitioning query latency
    fig, ax = plt.subplots(figsize=(7, 4))
    sub = summary[summary["metric"] == "partition_query_latency_s"].copy()
    if not sub.empty:
        labels = [f"{r.query}/{r.notes}" for r in sub.itertuples()]
        ax.bar(range(len(sub)), sub["median"].astype(float))
        ax.set_xticks(range(len(sub)))
        ax.set_xticklabels(labels, rotation=45, ha="right", fontsize=8)
        ax.set_ylabel("seconds (median)")
        ax.set_title("PostgreSQL partitioning: query latency")
        fig.tight_layout()
        fig.savefig(RESULTS / "chart_partitioning.png", dpi=120)
    plt.close(fig)

    # Compression (if any numeric)
    fig, ax = plt.subplots(figsize=(6, 4))
    sub = summary[summary["metric"] == "compression_ratio"].copy()
    vals = pd.to_numeric(sub["median"], errors="coerce").dropna() if not sub.empty else pd.Series(dtype=float)
    if not vals.empty:
        ax.bar(sub.loc[vals.index, "n_rows"].astype(str), vals)
        ax.set_ylabel("uncompressed/compressed")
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
    lines = [
        "# Findings (technical evidence)",
        "",
        "Generated from actual `results/raw/trials.csv` and `results/summary.csv`.",
        "",
        "## Summary table",
        "",
        summary.to_string(index=False),
        "",
        "## Concise findings",
        "",
        "- Compared plain PostgreSQL, TimescaleDB, and InfluxDB 2.x on identical synthetic sensor readings.",
        "- Measured unthrottled ingestion, paced target rates, time-range / latest / hourly-average query latency,",
        "  storage size, Timescale compression attempt, and PostgreSQL partitioned vs unpartitioned tables.",
        "- Prefer median latency/throughput from repeated query reps; see summary.csv for mean/stdev.",
        "",
        "## Threats to validity",
        "",
        "- Synthetic data on a single laptop (Docker Desktop / WSL), not production IoT hardware.",
        "- Cache effects: warm-up queries used, but OS/page cache still influences timings.",
        "- Storage scopes differ: PostgreSQL/Timescale use `pg_total_relation_size`; Influx uses `du` on data dir.",
        "- Small datasets may leave Timescale data in an open (incompressible) chunk — compression marked partial/N/A.",
        "- Limited scale (up to ~100k rows) may make differences noisy; retain raw CSV as evidence.",
        "- Influx Flux semantics (e.g., `last()`, `aggregateWindow`) may not be bit-identical to SQL aggregates.",
        "",
    ]
    (RESULTS / "findings.md").write_text("\n".join(lines), encoding="utf-8")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--smoke", action="store_true", help="1k rows only + verify")
    parser.add_argument("--full", action="store_true", help="Run full experiment suite")
    parser.add_argument("--sizes", nargs="*", type=int, default=[1_000, 10_000, 100_000])
    args = parser.parse_args()
    ensure_dirs()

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

    # full
    for n in args.sizes:
        run_ingestion_and_queries(n, trial=1)
    run_paced_rates(10_000)
    run_partitioning_experiment(100_000)
    summary = summarize()
    make_charts(summary)
    write_findings(summary)
    print("Full benchmark complete.")


if __name__ == "__main__":
    main()
