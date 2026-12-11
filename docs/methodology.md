# Methodology

## Research question
How do TimescaleDB, InfluxDB, and plain PostgreSQL compare in storage size and range/downsampling query time for IoT smart-agriculture sensor readings?

## Dataset
- 20 synthetic sensors; UTC timestamps from `2024-01-01`.
- Fields: temperature (°C), humidity (%), soil moisture (%).
- Deterministic generation (`generate_dataset.py`, seed=42).
- Target sizes: 1,000 (smoke), 10,000, 100,000 rows.

## Engines
| Engine | Image | Port |
|--------|-------|------|
| PostgreSQL | postgres:16.6 | 127.0.0.1:5432 |
| TimescaleDB | timescale/timescaledb:2.17.2-pg16 | 127.0.0.1:5433 |
| InfluxDB | influxdb:2.7.11 | 127.0.0.1:8086 |

## Workloads
1. **Ingestion (unthrottled):** bulk insert identical logical rows; record rows/sec.
2. **Ingestion (paced):** targets 1k / 5k / 10k rows/sec; record achieved rate.
3. **Queries (warm-up + 3 reps):** time-range, latest-value, hourly average for sensor_id=1 over `[2024-01-01, 2024-01-03)`.
4. **Storage:** PostgreSQL/Timescale `pg_total_relation_size('readings')`; Influx `du -sb /var/lib/influxdb2`.
5. **Compression:** Timescale compress closed chunks; report uncompressed/compressed ratio or partial/N/A.
6. **Partitioning:** PostgreSQL `readings` vs `readings_partitioned` with same indexes/data/queries.

## Timing
- `time.perf_counter()`; query results fully consumed.
- Engines run sequentially; failed trials recorded, not counted as success.

## Reproduction
See root `README.md`.
