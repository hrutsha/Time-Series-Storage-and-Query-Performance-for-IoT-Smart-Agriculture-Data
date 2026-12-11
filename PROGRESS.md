# AgroTimeDB — Progress Log

## Current Status Overview
| Task | Status |
|------|--------|
| R1. Dashboard improvements | COMPLETED |
| R2. Research accuracy (ingest×3, equivalence, charts) | COMPLETED |
| R3. Documentation corrections | COMPLETED |
| R4. Final verification + Streamlit :8501 | COMPLETED |
| R5. Git checkpoint | IN_PROGRESS |
| Academic deliverables (proposal/papers/report) | PENDING (student) |

## History

### 2026-12-12 — Original technical implementation
- COMPLETED: three DBs, datasets, schemas, full benchmark, docs, smoke.
- Note: earlier mistaken date label “2026-05-12” corrected to **2026-12-12**.

### 2026-12-12 — Refinement: dashboard
- COMPLETED: `app.py` — KPI cards, 4 tabs, 2-col charts, storage-scope note, no duplicated findings table dump.
- Files: `app.py`

### 2026-12-12 — Refinement: research accuracy
- COMPLETED
- Backups retained: `results/raw/trials_backup_pre_refine.csv`, `summary_backup_pre_refine.csv`, `findings_backup_pre_refine.md`
- Influx latest/hourly Flux pivoted for SQL-comparable row shape (`database.py`, `sql/influx_schema.md`)
- Cross-engine verify: `tr=50 hr=17`; latest temp match 24.6747 across engines
- Command: `python benchmark.py --refine`
  - Appended ingest_unthrottled reps 2–3 for all engines×sizes (now **3 reps each**)
  - Refreshed Influx `query_latency_s` only (prior non-Influx trials kept)
  - Regenerated `summary.csv`, charts, `findings.md`
- Evidence: **154** trial rows; compression ratios retained (1.87 / 1.68 / 1.66); partition storage retained
- `smoke_test.py` → **PASSED**

### 2026-12-12 — Documentation
- COMPLETED: methodology storage scopes (`hypertable_size` for Timescale); README Windows commands; schema note; findings without giant embedded table.

### 2026-12-12 — Final verification
- COMPLETED: DB connections OK; smoke PASSED; charts present; Streamlit http://127.0.0.1:8501 → **HTTP 200** (left running).
