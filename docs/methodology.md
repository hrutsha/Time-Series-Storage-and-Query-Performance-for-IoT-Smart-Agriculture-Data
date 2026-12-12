# Methodology

## Research question
How do TimescaleDB, InfluxDB, and plain PostgreSQL compare in storage size and range/downsampling query time for IoT smart-agriculture sensor readings?

## Dataset
- 20 synthetic sensors; UTC timestamps from `2024-01-01`.
- Fields: temperature (°C), humidity (%), soil moisture (%).
- Deterministic generation (`generate_dataset.py`, seed=42); identical CSV loaded into all engines.
- Target sizes: 1,000 (smoke), 10,000, 100,000 rows.

## Engines
| Engine | Image | Port |
|--------|-------|------|
| PostgreSQL | postgres:16.6 | 127.0.0.1:5432 |
| TimescaleDB | timescale/timescaledb:2.17.2-pg16 | 127.0.0.1:5433 |
| InfluxDB | influxdb:2.7.11 | 127.0.0.1:8086 |

## Workloads
1. **Ingestion (unthrottled):** bulk insert identical logical rows; **3 repetitions** per engine×size; record rows/sec.
2. **Ingestion (paced):** targets 1k / 5k / 10k rows/sec; record achieved rate.
3. **Queries (warm-up + 3 reps):** time-range, latest-value, hourly average for `sensor_id=1` over `[2024-01-01, 2024-01-03)`.
4. **Storage (scopes differ — not directly comparable):**
   - PostgreSQL: `pg_total_relation_size('readings')` (table + indexes; excludes WAL)
   - TimescaleDB: `hypertable_size('readings')` (chunks + indexes)
   - InfluxDB: `du -sb /var/lib/influxdb2` (engine data directory, includes metadata)
5. **Compression:** Timescale compress closed chunks; ratio = uncompressed/compressed `hypertable_size`.
6. **Partitioning:** PostgreSQL `readings` vs `readings_partitioned` with same indexes/data/queries.

## Query equivalence
- Same sensor filter, half-open time window `[start, end)`, and UTC timestamps.
- Influx Flux uses `pivot` so latest → one row and hourly → one row/hour (SQL-comparable shape).
- Cross-engine numeric checks use tolerances (≈1e-3 temperature; ≈1e-2 hourly means).

## Timing
- `time.perf_counter()`; query results fully consumed.
- Engines run sequentially; failed trials recorded, not counted as success.
- Prefer **median** over mean when summarizing noisy laptop timings.

## Measured vs assumed
- **Measured:** ingestion rates, query latencies, storage bytes under the scopes above, compression ratio, partition query times.
- **Assumed / not measured:** production multi-node behavior; ranking stability beyond 100k rows.

## Reproduction
See root `README.md` (Windows PowerShell commands).

## Academic integrity note
Development used Cursor (AI-assisted coding) under team supervision. Experimental numbers are from archived benchmark runs in `results/` (154 successful measurements); they were not fabricated. The final research report is `docs/final_report.pdf`.
