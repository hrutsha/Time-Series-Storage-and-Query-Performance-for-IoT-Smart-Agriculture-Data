# AgroTimeDB — Handover

## Last verified task
Summary aggregation audit: fixed grouping; regenerated summary/charts/findings from raw trials; smoke + dashboard OK.

## Current state
- Raw evidence unchanged: `results/raw/trials.csv` (154 rows) + pre-refine backups.
- `summary.csv` now aggregates ingest with **n=3** per engine×size.
- Dashboard: http://localhost:8501
- DBs: compose services healthy.

## Remaining / unresolved
- High run-to-run variance on some ingest configs (e.g. postgres 100k min≈25k max≈66k rows/s) — real laptop noise; reported via stdev.
- Storage scopes still not comparable across engines (documented).
- Academic: proposal, papers, report, slides, public push (student).

## Exact next action
Use corrected `results/summary.csv` / `findings.md` for the report. Demo at http://localhost:8501.

## Latest local Git checkpoint
- `e7725af` — Fix summary aggregation so ingest repetitions share stable condition keys.
