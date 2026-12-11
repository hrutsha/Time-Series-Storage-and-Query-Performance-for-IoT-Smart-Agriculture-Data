"""Essential end-to-end smoke assertions."""
from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd

import database as db
from generate_dataset import save_dataset

ROOT = Path(__file__).resolve().parent


def main() -> int:
    errors: list[str] = []
    save_dataset(1000)
    sensors = db.load_sensors_csv()
    readings = db.load_readings_csv(1000)
    assert len(sensors) == 20
    assert len(readings) == 1000

    db.setup_postgres()
    db.setup_timescale()
    db.setup_influx()

    db.ingest_postgres(readings, sensors)
    db.ingest_timescale(readings, sensors)
    db.ingest_influx(readings)

    with db.postgres_conn() as conn:
        if db.pg_count(conn) != 1000:
            errors.append("postgres count != 1000")
        latest = db.q_latest_pg(conn, 1)
        if not latest:
            errors.append("postgres latest empty")
        tr = db.q_time_range_pg(
            conn, 1, pd.Timestamp("2024-01-01T00:00:00Z"), pd.Timestamp("2024-01-02T00:00:00Z")
        )
        if not tr:
            errors.append("postgres time_range empty")

    with db.timescale_conn() as conn:
        if db.pg_count(conn) != 1000:
            errors.append("timescale count != 1000")

    icount = db.influx_count_approx()
    if icount != 1000:
        errors.append(f"influx count {icount} != 1000")

    versions = db.engine_versions()
    print("versions:", versions)

    summary = ROOT / "results" / "summary.csv"
    if not summary.exists():
        print("NOTE: results/summary.csv missing (run benchmark.py --full)")
    else:
        print("summary.csv present")

    if errors:
        print("SMOKE FAILED:")
        for e in errors:
            print(" -", e)
        return 1
    print("SMOKE PASSED")
    return 0


if __name__ == "__main__":
    sys.exit(main())
