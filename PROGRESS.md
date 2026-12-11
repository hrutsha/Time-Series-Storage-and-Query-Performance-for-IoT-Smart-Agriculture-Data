# AgroTimeDB — Progress Log

## Current Status Overview
| Task | Status |
|------|--------|
| Summary aggregation audit fix | COMPLETED |
| Regen summary/charts/findings (no re-run) | COMPLETED |
| Smoke + dashboard verify | COMPLETED |
| Git checkpoint | COMPLETED |
| Academic deliverables | PENDING (student) |

## History

### 2026-12-12 — Summary aggregation fix
- **Bug:** `summarize()` grouped by raw `notes`, which included variable `elapsed_s=...` / `append_rep`, so each ingest rep became its own summary row with `n=1`.
- **Fix:** Group by stable conditions only via `stable_condition()`: `engine`, `metric`, `query`, `n_rows`, plus fixed keys (`target_rate`, `partitioned`/`unpartitioned`, compression/storage state, table name). Ignore elapsed/version/append_rep text.
- **Command:** `python benchmark.py --regen-summary` (raw `trials.csv` preserved; no new experiments).
- **Verified:** unthrottled ingest `n=3` for all 3 engines × 3 sizes; manual mean/median match raw for postgres 1k; paced still split by `target_rate`; partition queries `n=3` per mode.
- **Ingest methodology check:** each ingest rep calls `setup_postgres` / `setup_timescale` / `setup_influx` first (schema recreate / measurement delete) — fresh insert, not overwrite of duplicates. No re-run required.
- **Dashboard:** Findings tab previously re-assembled markdown and duplicated “Concise findings”; now renders `findings.md` once.
- **Tests:** `smoke_test.py` PASSED; Streamlit http://127.0.0.1:8501 → HTTP 200.
- Charts + `findings.md` regenerated; ingest medians now correctly use all 3 reps (e.g. PG 100k median 52,018 rows/s).

### Prior work
- See earlier commits `770d44b` (refine), `0bb673e` (initial results). Progress dates are 2026-12-12.
