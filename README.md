# AgroTimeDB

CSE311 Team 7 — Time-Series Storage and Query Performance for IoT Smart Agriculture Data.

Compares **PostgreSQL 16**, **TimescaleDB (PG16)**, and **InfluxDB 2.x** on identical synthetic sensor readings.

## Prerequisites
- Windows with Docker Desktop + Compose
- Python 3.13+
- Project path: `D:\AgroTimeDB`

## Setup (PowerShell)

```powershell
cd D:\AgroTimeDB
copy .env.example .env
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
docker compose --env-file .env up -d
docker compose --env-file .env ps
```

Wait until `agro_postgres`, `agro_timescaledb`, and `agro_influxdb` show **healthy**.

## Dataset

```powershell
.\.venv\Scripts\Activate.ps1
python generate_dataset.py --sizes 1000 10000 100000
```

## Apply schemas / check versions

```powershell
python -c "import database as db; db.setup_postgres(); db.setup_timescale(); db.setup_influx(); print(db.engine_versions())"
```

## Smoke test

```powershell
python smoke_test.py
```

## Benchmark

Full run (writes new `results/raw/trials.csv`):

```powershell
python benchmark.py --full
```

Refine without wiping prior trials (append ingest reps 2–3; refresh Influx query latency after Flux fixes):

```powershell
python benchmark.py --refine
```

Outputs:
- `results/raw/trials.csv`
- `results/summary.csv`
- `results/chart_*.png`
- `results/findings.md`

## Dashboard

```powershell
streamlit run app.py --server.port 8501
```

Open http://localhost:8501

## Docs
- `docs/er_diagram.md` — ER (Mermaid)
- `docs/schema_and_normalization.md` — schema + normalization
- `docs/methodology.md` — method, storage scopes, measured vs assumed
- `sql/` — SQL + Influx schema notes
- `PROJECT_MASTER_PLAN.md` — plan

## Stop databases

```powershell
docker compose --env-file .env down
```

Do **not** delete named volumes unless authorized (`docker compose down -v`).
