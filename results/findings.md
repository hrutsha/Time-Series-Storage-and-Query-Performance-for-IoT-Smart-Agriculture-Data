# Findings (technical evidence)

Generated from actual `results/raw/trials.csv` and `results/summary.csv`.
Numbers below are **measured** medians unless noted. Assumptions are labeled separately.

## Concise findings

- Unthrottled ingest @ 100,000 rows — **postgres**: 66,548 rows/s (median).
- Unthrottled ingest @ 100,000 rows — **timescaledb**: 10,712 rows/s (median).
- Unthrottled ingest @ 100,000 rows — **influxdb**: 66,080 rows/s (median).
- Query `time_range` @ 100,000 rows (median): postgres 0.88 ms; timescaledb 1.49 ms; influxdb 18.96 ms.
- Query `latest` @ 100,000 rows (median): postgres 0.52 ms; timescaledb 2.25 ms; influxdb 6.55 ms.
- Query `hourly_avg` @ 100,000 rows (median): postgres 0.76 ms; timescaledb 1.45 ms; influxdb 7.92 ms.
- **Storage scopes differ** and must not be treated as apples-to-apples: PostgreSQL = `pg_total_relation_size(readings)` (table+indexes, no WAL); TimescaleDB = `hypertable_size(readings)` (chunks+indexes); InfluxDB = `du -sb /var/lib/influxdb2` (data dir including metadata).
- Measured storage @ 100,000 — **postgres**: 17.00 MiB (scope above).
- Measured storage @ 100,000 — **timescaledb**: 17.95 MiB (scope above).
- Measured storage @ 100,000 — **influxdb**: 51.66 MiB (scope above).
- TimescaleDB compression ratio @ 100,000: **1.657×** (uncompressed/compressed hypertable_size).
- PostgreSQL partitioning @ 100k: query latencies for partitioned vs unpartitioned were both sub-millisecond to a few ms in this run; see `summary.csv` for per-query medians. Differences at this scale are small and noisy.

## Threats to validity / limitations

- Synthetic data on a single laptop (Docker Desktop / WSL), not production IoT hardware.
- Cache effects remain after warm-up; OS/page cache influences timings.
- Influx storage grows with engine metadata across runs; delete API clears measurements but not all volume overhead.
- Limited scale (≤100k rows) can make engine differences noisy.
- Influx Flux `aggregateWindow` / `last` + pivot approximate SQL semantics; values compared within numeric tolerance, not bit-identity.
- Assumption (not measured): relative ranking may change at multi-million-row production scale.

## Where to find full tables

- `results/summary.csv` — mean/median/stdev per condition
- `results/raw/trials.csv` — every measured trial
