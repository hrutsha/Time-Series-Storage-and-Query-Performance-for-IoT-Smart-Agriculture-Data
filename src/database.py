"""Database connections, schema setup, ingest and query helpers."""
from __future__ import annotations

import os
import time
from pathlib import Path
from typing import Any

import pandas as pd
import psycopg
from dotenv import load_dotenv
from influxdb_client import InfluxDBClient, Point, WritePrecision
from influxdb_client.client.write_api import SYNCHRONOUS

# Project root is one level above src/
ROOT = Path(__file__).resolve().parent.parent
load_dotenv(ROOT / ".env")

SQL_DIR = ROOT / "sql"


def env(key: str, default: str | None = None) -> str:
    val = os.getenv(key, default)
    if val is None:
        raise RuntimeError(f"Missing env var: {key}")
    return val


def pg_conninfo(host_port_key: str = "POSTGRES_PORT", user_key: str = "POSTGRES_USER",
                password_key: str = "POSTGRES_PASSWORD", db_key: str = "POSTGRES_DB") -> str:
    return (
        f"host=127.0.0.1 port={env(host_port_key)} "
        f"user={env(user_key)} password={env(password_key)} dbname={env(db_key)}"
    )


def postgres_conn() -> psycopg.Connection:
    return psycopg.connect(pg_conninfo())


def timescale_conn() -> psycopg.Connection:
    return psycopg.connect(
        pg_conninfo(
            "TIMESCALE_PORT",
            "TIMESCALE_USER",
            "TIMESCALE_PASSWORD",
            "TIMESCALE_DB",
        )
    )


def influx_client() -> InfluxDBClient:
    return InfluxDBClient(
        url=f"http://127.0.0.1:{env('INFLUX_PORT')}",
        token=env("INFLUX_TOKEN"),
        org=env("INFLUX_ORG"),
    )


def run_sql_file(conn: psycopg.Connection, path: Path) -> None:
    sql = path.read_text(encoding="utf-8")
    with conn.cursor() as cur:
        cur.execute(sql)
    conn.commit()


def setup_postgres(conn: psycopg.Connection | None = None) -> None:
    own = conn is None
    if own:
        conn = postgres_conn()
    try:
        run_sql_file(conn, SQL_DIR / "postgres_schema.sql")
    finally:
        if own:
            conn.close()


def setup_timescale(conn: psycopg.Connection | None = None) -> None:
    own = conn is None
    if own:
        conn = timescale_conn()
    try:
        run_sql_file(conn, SQL_DIR / "timescale_schema.sql")
    finally:
        if own:
            conn.close()


def setup_influx() -> None:
    """Ensure bucket exists (created by Docker init). Delete measurement data via delete API."""
    org = env("INFLUX_ORG")
    bucket = env("INFLUX_BUCKET")
    with influx_client() as client:
        buckets_api = client.buckets_api()
        b = buckets_api.find_bucket_by_name(bucket)
        if b is None:
            raise RuntimeError(f"Influx bucket '{bucket}' not found; check Docker init")
        # Delete all data in bucket for clean trials
        delete_api = client.delete_api()
        delete_api.delete(
            start="1970-01-01T00:00:00Z",
            stop="2100-01-01T00:00:00Z",
            predicate='_measurement="readings"',
            bucket=bucket,
            org=org,
        )


def load_sensors_csv(path: Path | None = None) -> pd.DataFrame:
    path = path or (ROOT / "data" / "sensors.csv")
    return pd.read_csv(path)


def load_readings_csv(n_rows: int) -> pd.DataFrame:
    path = ROOT / "data" / f"readings_{n_rows}.csv"
    df = pd.read_csv(path, parse_dates=["ts"])
    if df["ts"].dt.tz is None:
        df["ts"] = df["ts"].dt.tz_localize("UTC")
    else:
        df["ts"] = df["ts"].dt.tz_convert("UTC")
    return df


def upsert_sensors_pg(conn: psycopg.Connection, sensors: pd.DataFrame) -> None:
    with conn.cursor() as cur:
        for row in sensors.itertuples(index=False):
            cur.execute(
                """
                INSERT INTO sensors (sensor_id, name, location)
                VALUES (%s, %s, %s)
                ON CONFLICT (sensor_id) DO UPDATE
                SET name = EXCLUDED.name, location = EXCLUDED.location
                """,
                (int(row.sensor_id), row.name, row.location),
            )
    conn.commit()


def ingest_postgres(
    readings: pd.DataFrame,
    sensors: pd.DataFrame,
    table: str = "readings",
    conn: psycopg.Connection | None = None,
) -> float:
    """Insert readings; return elapsed seconds."""
    own = conn is None
    if own:
        conn = postgres_conn()
    try:
        upsert_sensors_pg(conn, sensors)
        cols = ("sensor_id", "ts", "temperature", "humidity", "soil_moisture")
        rows = [
            (
                int(r.sensor_id),
                r.ts.to_pydatetime(),
                float(r.temperature),
                float(r.humidity),
                float(r.soil_moisture),
            )
            for r in readings.itertuples(index=False)
        ]
        t0 = time.perf_counter()
        with conn.cursor() as cur:
            cur.executemany(
                f"""
                INSERT INTO {table}
                    (sensor_id, ts, temperature, humidity, soil_moisture)
                VALUES (%s, %s, %s, %s, %s)
                """,
                rows,
            )
        conn.commit()
        return time.perf_counter() - t0
    finally:
        if own:
            conn.close()


def ingest_timescale(
    readings: pd.DataFrame,
    sensors: pd.DataFrame,
    conn: psycopg.Connection | None = None,
) -> float:
    own = conn is None
    if own:
        conn = timescale_conn()
    try:
        upsert_sensors_pg(conn, sensors)
        rows = [
            (
                int(r.sensor_id),
                r.ts.to_pydatetime(),
                float(r.temperature),
                float(r.humidity),
                float(r.soil_moisture),
            )
            for r in readings.itertuples(index=False)
        ]
        t0 = time.perf_counter()
        with conn.cursor() as cur:
            cur.executemany(
                """
                INSERT INTO readings
                    (sensor_id, ts, temperature, humidity, soil_moisture)
                VALUES (%s, %s, %s, %s, %s)
                """,
                rows,
            )
        conn.commit()
        return time.perf_counter() - t0
    finally:
        if own:
            conn.close()


def ingest_influx(readings: pd.DataFrame, batch_size: int = 5_000) -> float:
    org = env("INFLUX_ORG")
    bucket = env("INFLUX_BUCKET")
    with influx_client() as client:
        write_api = client.write_api(write_options=SYNCHRONOUS)
        points: list[Point] = []
        for r in readings.itertuples(index=False):
            p = (
                Point("readings")
                .tag("sensor_id", str(int(r.sensor_id)))
                .field("temperature", float(r.temperature))
                .field("humidity", float(r.humidity))
                .field("soil_moisture", float(r.soil_moisture))
                .time(r.ts.to_pydatetime(), WritePrecision.NS)
            )
            points.append(p)
        t0 = time.perf_counter()
        for i in range(0, len(points), batch_size):
            write_api.write(bucket=bucket, org=org, record=points[i : i + batch_size])
        return time.perf_counter() - t0


# ---- Queries (consume all results) ----

def q_time_range_pg(
    conn: psycopg.Connection,
    sensor_id: int,
    start_ts: pd.Timestamp,
    end_ts: pd.Timestamp,
    table: str = "readings",
) -> list[tuple]:
    with conn.cursor() as cur:
        cur.execute(
            f"""
            SELECT ts, temperature, humidity, soil_moisture
            FROM {table}
            WHERE sensor_id = %s AND ts >= %s AND ts < %s
            ORDER BY ts
            """,
            (sensor_id, start_ts.to_pydatetime(), end_ts.to_pydatetime()),
        )
        return cur.fetchall()


def q_latest_pg(conn: psycopg.Connection, sensor_id: int, table: str = "readings") -> list[tuple]:
    with conn.cursor() as cur:
        cur.execute(
            f"""
            SELECT sensor_id, ts, temperature, humidity, soil_moisture
            FROM {table}
            WHERE sensor_id = %s
            ORDER BY ts DESC
            LIMIT 1
            """,
            (sensor_id,),
        )
        return cur.fetchall()


def q_hourly_avg_pg(
    conn: psycopg.Connection,
    sensor_id: int,
    start_ts: pd.Timestamp,
    end_ts: pd.Timestamp,
    table: str = "readings",
) -> list[tuple]:
    with conn.cursor() as cur:
        cur.execute(
            f"""
            SELECT date_trunc('hour', ts) AS hour,
                   avg(temperature), avg(humidity), avg(soil_moisture)
            FROM {table}
            WHERE sensor_id = %s AND ts >= %s AND ts < %s
            GROUP BY 1
            ORDER BY 1
            """,
            (sensor_id, start_ts.to_pydatetime(), end_ts.to_pydatetime()),
        )
        return cur.fetchall()


def q_time_range_influx(
    sensor_id: int, start_ts: pd.Timestamp, end_ts: pd.Timestamp
) -> list[dict[str, Any]]:
    org = env("INFLUX_ORG")
    bucket = env("INFLUX_BUCKET")
    start = start_ts.strftime("%Y-%m-%dT%H:%M:%SZ")
    stop = end_ts.strftime("%Y-%m-%dT%H:%M:%SZ")
    flux = f'''
from(bucket: "{bucket}")
  |> range(start: {start}, stop: {stop})
  |> filter(fn: (r) => r._measurement == "readings" and r.sensor_id == "{sensor_id}")
  |> pivot(rowKey: ["_time"], columnKey: ["_field"], valueColumn: "_value")
  |> sort(columns: ["_time"])
'''
    with influx_client() as client:
        tables = client.query_api().query(flux, org=org)
        rows: list[dict[str, Any]] = []
        for table in tables:
            for record in table.records:
                rows.append(record.values)
        return rows


def q_latest_influx(sensor_id: int) -> list[dict[str, Any]]:
    """Latest reading for one sensor; pivoted to one row with all fields (SQL-equivalent shape)."""
    org = env("INFLUX_ORG")
    bucket = env("INFLUX_BUCKET")
    flux = f'''
from(bucket: "{bucket}")
  |> range(start: 0)
  |> filter(fn: (r) => r._measurement == "readings" and r.sensor_id == "{sensor_id}")
  |> last()
  |> group()
  |> pivot(rowKey: ["_time"], columnKey: ["_field"], valueColumn: "_value")
'''
    with influx_client() as client:
        tables = client.query_api().query(flux, org=org)
        rows: list[dict[str, Any]] = []
        for table in tables:
            for record in table.records:
                rows.append(record.values)
        return rows


def q_hourly_avg_influx(
    sensor_id: int, start_ts: pd.Timestamp, end_ts: pd.Timestamp
) -> list[dict[str, Any]]:
    """Hourly means pivoted to one row per hour (SQL-equivalent shape)."""
    org = env("INFLUX_ORG")
    bucket = env("INFLUX_BUCKET")
    start = start_ts.strftime("%Y-%m-%dT%H:%M:%SZ")
    stop = end_ts.strftime("%Y-%m-%dT%H:%M:%SZ")
    flux = f'''
from(bucket: "{bucket}")
  |> range(start: {start}, stop: {stop})
  |> filter(fn: (r) => r._measurement == "readings" and r.sensor_id == "{sensor_id}")
  |> aggregateWindow(every: 1h, fn: mean, createEmpty: false)
  |> pivot(rowKey: ["_time"], columnKey: ["_field"], valueColumn: "_value")
  |> sort(columns: ["_time"])
'''
    with influx_client() as client:
        tables = client.query_api().query(flux, org=org)
        rows: list[dict[str, Any]] = []
        for table in tables:
            for record in table.records:
                rows.append(record.values)
        return rows


def pg_relation_size_bytes(conn: psycopg.Connection, relation: str) -> int:
    """Total bytes for a table, including indexes.

    For partitioned tables, sums all partitions (parent alone is typically empty).
    For Timescale hypertables, prefers hypertable_size() which includes chunks.
    """
    with conn.cursor() as cur:
        cur.execute(
            """
            SELECT c.relkind, c.oid
            FROM pg_class c
            JOIN pg_namespace n ON n.oid = c.relnamespace
            WHERE c.relname = %s AND n.nspname = current_schema()
            """,
            (relation,),
        )
        row = cur.fetchone()
        if not row:
            cur.execute("SELECT pg_total_relation_size(%s::regclass)", (relation,))
            return int(cur.fetchone()[0])
        relkind, oid = row[0], row[1]

        # Timescale hypertable
        cur.execute(
            """
            SELECT EXISTS (
                SELECT 1 FROM pg_extension WHERE extname = 'timescaledb'
            )
            """
        )
        has_ts = bool(cur.fetchone()[0])
        if has_ts:
            cur.execute(
                """
                SELECT EXISTS (
                    SELECT 1 FROM timescaledb_information.hypertables
                    WHERE hypertable_name = %s
                )
                """,
                (relation,),
            )
            if cur.fetchone()[0]:
                cur.execute("SELECT hypertable_size(%s::regclass)", (relation,))
                val = cur.fetchone()[0]
                return int(val) if val is not None else 0

        # Native partitioned table: sum children
        if relkind == "p":
            cur.execute(
                """
                SELECT COALESCE(SUM(pg_total_relation_size(i.inhrelid)), 0)
                FROM pg_inherits i
                WHERE i.inhparent = %s
                """,
                (oid,),
            )
            return int(cur.fetchone()[0])

        cur.execute("SELECT pg_total_relation_size(%s::regclass)", (relation,))
        return int(cur.fetchone()[0])


def pg_count(conn: psycopg.Connection, table: str = "readings") -> int:
    with conn.cursor() as cur:
        cur.execute(f"SELECT count(*) FROM {table}")
        return int(cur.fetchone()[0])


def influx_count_approx(sensor_id: int | None = None) -> int:
    """Count temperature field points (one per reading)."""
    org = env("INFLUX_ORG")
    bucket = env("INFLUX_BUCKET")
    filt = 'r._measurement == "readings" and r._field == "temperature"'
    if sensor_id is not None:
        filt += f' and r.sensor_id == "{sensor_id}"'
    flux = f'''
from(bucket: "{bucket}")
  |> range(start: 0)
  |> filter(fn: (r) => {filt})
  |> count()
  |> group()
  |> sum(column: "_value")
'''
    with influx_client() as client:
        tables = client.query_api().query(flux, org=org)
        total = 0
        for table in tables:
            for record in table.records:
                total += int(record.get_value())
        return total


def timescale_enable_compression(conn: psycopg.Connection) -> None:
    with conn.cursor() as cur:
        cur.execute(
            """
            ALTER TABLE readings SET (
                timescaledb.compress,
                timescaledb.compress_segmentby = 'sensor_id',
                timescaledb.compress_orderby = 'ts DESC'
            )
            """
        )
    conn.commit()


def timescale_compress_all_chunks(conn: psycopg.Connection) -> int:
    """Compress eligible chunks; return number compressed."""
    with conn.cursor() as cur:
        cur.execute("SELECT show_chunks('readings')")
        chunks = [r[0] for r in cur.fetchall()]
    compressed = 0
    for chunk in chunks:
        try:
            with conn.cursor() as cur:
                cur.execute("SELECT compress_chunk(%s::regclass)", (chunk,))
            conn.commit()
            compressed += 1
        except Exception:
            # chunk may already be compressed or still open/ineligible
            conn.rollback()
            continue
    return compressed


def engine_versions() -> dict[str, str]:
    versions: dict[str, str] = {}
    with postgres_conn() as conn:
        with conn.cursor() as cur:
            cur.execute("SHOW server_version")
            versions["postgres"] = cur.fetchone()[0]
    with timescale_conn() as conn:
        with conn.cursor() as cur:
            cur.execute("SELECT extversion FROM pg_extension WHERE extname = 'timescaledb'")
            row = cur.fetchone()
            versions["timescaledb"] = row[0] if row else "unknown"
            cur.execute("SHOW server_version")
            versions["timescaledb_pg"] = cur.fetchone()[0]
    with influx_client() as client:
        health = client.health()
        versions["influxdb"] = getattr(health, "version", None) or str(health.status)
    return versions


if __name__ == "__main__":
    print("Versions:", engine_versions())
