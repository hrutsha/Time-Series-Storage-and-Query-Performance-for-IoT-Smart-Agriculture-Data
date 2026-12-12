# Branding and persistent identifier notes

## Official title
**Time-Series Storage and Query Performance for IoT Smart Agriculture Data**

This file is the single place that documents legacy technical identifiers. Active user-facing docs use the official title only.

## Intentionally unchanged technical identifiers

These remain so existing Docker volumes and databases continue to work without data loss:

| Resource | Current value | Reason retained |
|----------|---------------|-----------------|
| Compose project / volume prefix | often `agrotimedb_*` | Named volumes already hold data |
| Container names | `agro_postgres`, `agro_timescaledb`, `agro_influxdb` | Running containers / scripts |
| Volume names | `agro_pg_data`, `agro_ts_data`, `agro_influx_data`, `agro_influx_config` | Persistent storage |
| PostgreSQL / Timescale DB name | `agrotimedb` (from `.env`) | Existing databases |
| Influx org | `agrotime` | Existing Influx setup |
| Benchmark volume-name probe | `agro_influx_data` / `agrotimedb_agro_influx_data` | Matches live Docker naming |

### Safe future migration (optional, not performed)

1. `docker compose down` (**without** `-v`).
2. Create new volumes/DB names if required; dump/restore PostgreSQL and Timescale data; export/import Influx bucket.
3. Update `.env`, `compose.yaml`, and any docs together.
4. Only then remove old volumes after verifying restores.

Do **not** rename volumes in place or run `docker compose down -v` during coursework submission.

## Local folder rename (later)

The Windows folder may still be `D:\AgroTimeDB`. After closing IDE/terminals:

```powershell
cd D:\
Rename-Item AgroTimeDB Time-Series-Storage-and-Query-Performance-for-IoT-Smart-Agriculture-Data
cd D:\Time-Series-Storage-and-Query-Performance-for-IoT-Smart-Agriculture-Data
```

Re-open the project from the new path. Git history is unaffected. Update any Cursor/IDE workspace shortcuts.

## Final report PDF

`docs/final_report.pdf` still contains the former name and old GitHub URL in a few places. Editable LaTeX/Word source is not in this repository; regenerate the PDF from source when available (see rebrand summary).
