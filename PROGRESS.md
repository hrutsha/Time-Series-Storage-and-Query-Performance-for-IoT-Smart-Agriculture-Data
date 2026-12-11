# AgroTimeDB — Progress Log

## Current Status Overview
| Task | Status |
|------|--------|
| 0. Bootstrap (PROGRESS/HANDOVER, project skeleton) | COMPLETED |
| 1. Configure and start three databases | COMPLETED |
| 2. Synthetic data + schemas + queries | COMPLETED |
| 3. Benchmark experiments | COMPLETED |
| 4. Results CSV + charts + findings | COMPLETED |
| 5. Streamlit dashboard | COMPLETED |
| 6. Docs, README, smoke tests | COMPLETED |
| 7. Git checkpoints | COMPLETED |

## History

### 2026-05-12 — Bootstrap
- COMPLETED: PROGRESS/HANDOVER, compose, env example, requirements, plan mirror.

### 2026-05-12 — Databases
- COMPLETED: postgres:16.6 (:5432), timescale/timescaledb:2.17.2-pg16 (:5433), influxdb:2.7.11 (:8086) healthy.

### 2026-05-12 — Data + schemas + smoke
- COMPLETED: 1k/10k/100k readings, 20 sensors; schemas applied; `smoke_test.py` PASSED.

### 2026-05-12 — Full benchmark (corrected storage)
- COMPLETED: `python benchmark.py --full`
- Evidence: `results/raw/trials.csv` (136 rows), `results/summary.csv`, charts, `results/findings.md`.
- Fix: hypertable_size + partitioned sum (parent-only size was wrong; compression now ~1.66–1.87× at 100k).
- Sample (100k, real): PG storage 17.8 MiB; TS uncompressed 18.8 MiB → compressed 11.4 MiB; Influx du data dir ~54 MiB (not comparable scope).

### 2026-05-12 — Dashboard + docs
- COMPLETED: Streamlit HTTP 200 on :8501; README + docs/er, schema, methodology.
- Smoke re-run after results: PASSED.

### Academic (not technical — student follow-up)
- PENDING: 2-page proposal, 10–20 verified papers, conference report, slides, live demo, public repo push.
