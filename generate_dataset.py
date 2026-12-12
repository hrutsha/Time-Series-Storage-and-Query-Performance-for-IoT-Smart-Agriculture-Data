"""Deterministic synthetic IoT agriculture sensor data."""
from __future__ import annotations

import argparse
import math
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent
DATA_DIR = ROOT / "data"

N_SENSORS = 20
START_TS = pd.Timestamp("2024-01-01T00:00:00Z")


def make_sensors(n: int = N_SENSORS) -> pd.DataFrame:
    return pd.DataFrame(
        {
            "sensor_id": list(range(1, n + 1)),
            "name": [f"sensor_{i:02d}" for i in range(1, n + 1)],
            "location": [f"field_{(i - 1) % 5 + 1}" for i in range(1, n + 1)],
        }
    )


def make_readings(n_rows: int, n_sensors: int = N_SENSORS, seed: int = 42) -> pd.DataFrame:
    """Generate n_rows deterministic readings across sensors."""
    rng = np.random.default_rng(seed)
    sensor_ids = (np.arange(n_rows) % n_sensors) + 1
    # 1 reading every 60 seconds across the fleet (per-sensor interval = n_sensors minutes)
    offsets_sec = np.arange(n_rows, dtype=np.int64) * 60
    ts = START_TS + pd.to_timedelta(offsets_sec, unit="s")

    # Smooth diurnal-ish patterns + small noise
    hour = (offsets_sec % 86400) / 3600.0
    base_temp = 22.0 + 6.0 * np.sin(2 * math.pi * (hour - 6) / 24.0)
    base_hum = 60.0 + 15.0 * np.cos(2 * math.pi * hour / 24.0)
    base_soil = 35.0 + 5.0 * np.sin(2 * math.pi * offsets_sec / (7 * 86400.0))

    temperature = base_temp + (sensor_ids - 1) * 0.1 + rng.normal(0, 0.3, n_rows)
    humidity = np.clip(base_hum + rng.normal(0, 1.5, n_rows), 5.0, 100.0)
    soil_moisture = np.clip(base_soil + rng.normal(0, 0.8, n_rows), 1.0, 80.0)

    return pd.DataFrame(
        {
            "sensor_id": sensor_ids.astype(int),
            "ts": ts,
            "temperature": np.round(temperature, 4),
            "humidity": np.round(humidity, 4),
            "soil_moisture": np.round(soil_moisture, 4),
        }
    )


def save_dataset(n_rows: int, out_dir: Path = DATA_DIR) -> tuple[Path, Path]:
    out_dir.mkdir(parents=True, exist_ok=True)
    sensors = make_sensors()
    readings = make_readings(n_rows)
    sensors_path = out_dir / "sensors.csv"
    readings_path = out_dir / f"readings_{n_rows}.csv"
    sensors.to_csv(sensors_path, index=False)
    readings.to_csv(readings_path, index=False)
    return sensors_path, readings_path


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Generate synthetic IoT smart-agriculture sensor dataset"
    )
    parser.add_argument("--rows", type=int, default=100_000, help="Number of reading rows")
    parser.add_argument(
        "--sizes",
        nargs="*",
        type=int,
        default=[1_000, 10_000, 100_000],
        help="Also generate these sizes (default smoke/target sizes)",
    )
    args = parser.parse_args()
    sizes = sorted(set(args.sizes + [args.rows]))
    sensors_path = None
    for n in sizes:
        sensors_path, readings_path = save_dataset(n)
        print(f"Wrote {readings_path} ({n} rows)")
    print(f"Wrote {sensors_path}")


if __name__ == "__main__":
    main()
