# Time-Series Storage and Query Performance for IoT Smart Agriculture Data

Comparative benchmark of **PostgreSQL**, **TimescaleDB**, and **InfluxDB** for IoT smart-agriculture time-series data.

## Academic information

| Item | Detail |
|------|--------|
| Course | CSE311 — Database Management Systems |
| Section | RE_A (3C), Semester 263 |
| University | Daffodil International University |
| Department | Computer Science and Engineering |
| Team | 7 |
| Supervisor | MD. Hasanuzzaman Dipu (Assistant Professor) |
| Repository | https://github.com/hrutsha/Time-Series-Storage-and-Query-Performance-for-IoT-Smart-Agriculture-Data |

### Team members

| ID | Name |
|----|------|
| 222-15-6174 | Md. Harun-Ur-Rashid Utsha |
| 222-15-6477 | Md. Jisan Islam Shakib |

## Overview

This project is a Python + Docker academic platform that ingests identical synthetic sensor readings into three engines and measures ingestion throughput, query latency, storage size (with documented scope differences), TimescaleDB compression, and PostgreSQL partitioning. Results are archived under `results/` and visualized with a minimal Streamlit dashboard.

## Research objectives

Compare plain PostgreSQL 16, TimescaleDB (PostgreSQL 16 extension), and InfluxDB 2.x on a controlled IoT agriculture workload (temperature, humidity, soil moisture).

### Research questions

1. **RQ1 — Ingestion:** How do the three engines compare in unthrottled (and paced) ingestion throughput?
2. **RQ2 — Query latency:** How do they compare on time-range, latest-value, and hourly-average queries?
3. **RQ3 — Storage / layout:** How do recorded storage size, TimescaleDB compression, and PostgreSQL partitioning behave under this workload?

## Technology stack

- Python 3.13, pandas, matplotlib, Streamlit, psycopg, influxdb-client
- Docker Compose: `postgres:16.6`, `timescale/timescaledb:2.17.2-pg16`, `influxdb:2.7.11`
- SQL schemas + Flux-equivalent queries

## System architecture

```text
generate_dataset.py  →  identical logical CSV readings
        ↓
benchmark / database controller  →  PostgreSQL | TimescaleDB | InfluxDB
        ↓
results/raw/trials.csv → summary.csv + charts + findings.md
        ↓
Streamlit app.py (reads archived files; does not live-benchmark)
```

## Repository structure

```text
Time-Series-Storage-and-Query-Performance-for-IoT-Smart-Agriculture-Data/
├── data/                 # sensors.csv; readings_*.csv generated locally
├── src/                  # implementation package (database helpers)
├── sql/                  # PostgreSQL, TimescaleDB, Influx schema notes
├── results/              # archived experiments (do not overwrite lightly)
│   ├── raw/trials.csv
│   ├── summary.csv
│   ├── findings.md
│   └── chart_*.png
├── docs/
│   ├── final_report.pdf
│   ├── assignment.pdf
│   ├── er_diagram.md
│   ├── schema_and_normalization.md
│   └── methodology.md
├── app.py                # Streamlit dashboard
├── benchmark.py          # experiments + summary/charts
├── smoke_test.py
├── generate_dataset.py
├── database.py           # thin import shim → src.database
├── compose.yaml          # Docker Compose (legacy agro_* resource names retained)
├── requirements.txt
├── .env.example
└── README.md
```

## Prerequisites

- Docker Desktop with Compose
- Python 3.13+
- Git

## Installation (Windows PowerShell)

```powershell
git clone https://github.com/hrutsha/Time-Series-Storage-and-Query-Performance-for-IoT-Smart-Agriculture-Data.git
cd Time-Series-Storage-and-Query-Performance-for-IoT-Smart-Agriculture-Data
copy .env.example .env
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

Edit `.env` for local credentials if needed. **Never commit `.env`.**

> Persistent Docker resource names (`agro_*` containers/volumes, database `agrotimedb`, Influx org `agrotime`) are retained so existing named volumes and databases keep working. Do not run `docker compose down -v` unless you intentionally delete those volumes.

## Start databases

```powershell
docker compose --env-file .env up -d
docker compose --env-file .env ps
```

Wait until `agro_postgres`, `agro_timescaledb`, and `agro_influxdb` are **healthy**.

Stop (keeps named volumes):

```powershell
docker compose --env-file .env down
```

Do **not** use `docker compose down -v` unless you intentionally delete database volumes.

## Generate dataset

```powershell
python generate_dataset.py --sizes 1000 10000 100000
```

## Smoke test

```powershell
python smoke_test.py
```

> Recreates schemas and loads a small dataset into the running containers. It does **not** rewrite `results/` archives.

## Benchmark

**Warning:** `python benchmark.py --full` **overwrites** `results/raw/trials.csv` and recreates database tables. The academic report is based on the **archived** 154-measurement results already in this repository. Prefer not to run `--full` unless you intentionally replace that archive.

Safe regeneration of summary/charts from existing raw trials:

```powershell
python benchmark.py --regen-summary
```

Optional destructive full re-benchmark (overwrites archives):

```powershell
python benchmark.py --full
```

## Dashboard

```powershell
streamlit run app.py
```

Open http://localhost:8501

## Experimental results (archived, 100,000 readings)

Median values from `results/summary.csv` (154 successful raw records). Query latencies shown in milliseconds.

| Metric | PostgreSQL | TimescaleDB | InfluxDB |
|--------|----------:|------------:|---------:|
| Ingestion (readings/s) | 52,018 | 10,708 | 63,982 |
| Range query (ms) | 0.876 | 1.487 | 18.962 |
| Latest query (ms) | 0.524 | 2.255 | 6.549 |
| Hourly average (ms) | 0.758 | 1.451 | 7.922 |
| Recorded storage (MiB) | 17.00 | 17.95 | 51.66 |

### TimescaleDB compression (100,000 readings)

| Before | After | Ratio | Reduction |
|-------:|------:|------:|----------:|
| 17.95 MiB | 10.84 MiB | 1.657× | 39.64% |

**Storage scopes differ** (PostgreSQL `pg_total_relation_size`, TimescaleDB `hypertable_size`, InfluxDB `du` on data directory). Do **not** declare a storage-efficiency winner from these figures.

## Key findings

- InfluxDB led median unthrottled ingestion at 100k readings; TimescaleDB was slowest to ingest in this setup.
- PostgreSQL had the lowest median latency for all three query types at 100k readings.
- TimescaleDB compression reduced its measured hypertable footprint by about 40% at 100k.
- Partitioning effects at this scale were small and mixed; see the final report.

## Limitations

- Single laptop, Docker/WSL2, shared resources, non-randomized staged runs.
- Synthetic data (seed 42), ≤100,000 readings, one client.
- Unequal storage measurement boundaries.
- At most three timed repetitions for core conditions; some paced/storage metrics are single observations.

## Final Research Report and Assignment

- [Research Report (PDF)](docs/final_report.pdf)
- [Course Assignment (PDF)](docs/assignment.pdf)

## License / submission note

Academic coursework for CSE311 Team 7. Local credentials in `.env` are for development only.
