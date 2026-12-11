# AgroTimeDB — Handover

## Last verified task
Final refinement verified: dashboard, research accuracy (3 ingest reps + query equivalence), docs, smoke, Streamlit on :8501.

## Current state
- Containers healthy: postgres `:5432`, timescaledb `:5433`, influxdb `:8086`
- Measurements: **154** rows in `results/raw/trials.csv` (ingest 3× per engine×size)
- Dashboard: http://localhost:8501 (running)
- Backups of pre-refine results kept under `results/`

## Remaining work (academic / student)
1. Proposal + 10–20 **verified** papers (do not invent citations)
2. Final report + slides using `results/` + `docs/`
3. Class live demo
4. Public repo push only with authorization

## Unresolved experimental limitations
- Storage scopes differ (PG relation size vs Timescale `hypertable_size` vs Influx `du` data dir)
- Laptop/Docker cache noise; ≤100k rows
- Influx metadata accumulates in volume size across runs
- Flux vs SQL aggregates compared within tolerance, not bit-identical

## Exact next action (student)
Open http://localhost:8501 and draft academic write-up from `results/findings.md`.

## Latest local Git checkpoint
- `770d44b` — Refine dashboard, 3x ingest reps, Influx query equivalence, and docs.
- Prior: `78262d2`, `0bb673e`, `516990b`
