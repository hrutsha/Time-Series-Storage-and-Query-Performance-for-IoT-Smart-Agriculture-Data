-- TimescaleDB schema (PostgreSQL 16 + timescaledb extension)
CREATE EXTENSION IF NOT EXISTS timescaledb;

DROP TABLE IF EXISTS readings CASCADE;
DROP TABLE IF EXISTS sensors CASCADE;

CREATE TABLE sensors (
    sensor_id   INTEGER PRIMARY KEY,
    name        TEXT NOT NULL,
    location    TEXT NOT NULL
);

CREATE TABLE readings (
    sensor_id   INTEGER NOT NULL REFERENCES sensors(sensor_id),
    ts          TIMESTAMPTZ NOT NULL,
    temperature DOUBLE PRECISION NOT NULL,
    humidity    DOUBLE PRECISION NOT NULL,
    soil_moisture DOUBLE PRECISION NOT NULL
);

-- 1-day chunks so closed chunks can be compressed in academic-scale datasets
SELECT create_hypertable(
    'readings',
    'ts',
    chunk_time_interval => INTERVAL '1 day',
    if_not_exists => TRUE,
    migrate_data => TRUE
);

CREATE INDEX IF NOT EXISTS idx_ts_readings_sensor_ts ON readings (sensor_id, ts DESC);
