# AgroTimeDB

CSE311 Team 7 — Time-Series Storage and Query Performance for IoT Smart Agriculture Data.

Compares **PostgreSQL 16**, **TimescaleDB (PG16)**, and **InfluxDB 2.x** on identical synthetic sensor readings.

## Prerequisites
- Docker Desktop + Compose
- Python 3.13+
- Project path: `D:\AgroTimeDB`

## Setup

```powershell
cd D:\AgroTimeDB
copy .env.example .env
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
docker compose --env-file .env up -d
docker compose ps
```

Wait until `agro_postgres`, `agro_timescaledb`, and `agro_influxdb` are healthy.

## Dataset

```powershell
python generate_dataset.py --sizes 1000 10000 100000
```

## Schema apply (also done by benchmark/smoke)

```powershell
python -c "import database as db; db.setup_postgres(); db.setup_timescale(); db.setup_influx(); print(db.engine_versions())"
```

## Smoke test

```powershell
python smoke_test.py
```

## Full benchmark (writes real results)

```powershell
python benchmark.py --full
```

Outputs:
- `results/raw/trials.csv` — raw measurements
- `results/summary.csv` — mean/median/stdev
- `results/chart_*.png` — charts
- `results/findings.md` — findings + threats to validity

Smoke-only:

```powershell
python benchmark.py --smoke
```

## Dashboard

```powershell
streamlit run app.py
```

## Docs
- `docs/er_diagram.md`
- `docs/schema_and_normalization.md`
- `docs/methodology.md`
- `sql/` — SQL schemas and Influx schema notes
- `PROJECT_MASTER_PLAN.md` — primary plan

## Stop databases

```powershell
docker compose --env-file .env down
```

Do **not** delete named volumes unless explicitly authorized (`docker compose down -v`).
