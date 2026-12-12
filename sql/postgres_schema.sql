-- Plain PostgreSQL schema (IoT smart-agriculture time-series study)
-- Sensors + readings; indexes for time-range and latest-value queries.

DROP TABLE IF EXISTS readings CASCADE;
DROP TABLE IF EXISTS sensors CASCADE;

CREATE TABLE sensors (
    sensor_id   INTEGER PRIMARY KEY,
    name        TEXT NOT NULL,
    location    TEXT NOT NULL
);

CREATE TABLE readings (
    reading_id  BIGSERIAL PRIMARY KEY,
    sensor_id   INTEGER NOT NULL REFERENCES sensors(sensor_id),
    ts          TIMESTAMPTZ NOT NULL,
    temperature DOUBLE PRECISION NOT NULL,
    humidity    DOUBLE PRECISION NOT NULL,
    soil_moisture DOUBLE PRECISION NOT NULL
);

CREATE INDEX idx_readings_sensor_ts ON readings (sensor_id, ts DESC);
CREATE INDEX idx_readings_ts ON readings (ts);

-- Partitioned variant used only for partitioning experiment
DROP TABLE IF EXISTS readings_partitioned CASCADE;

CREATE TABLE readings_partitioned (
    reading_id  BIGSERIAL,
    sensor_id   INTEGER NOT NULL,
    ts          TIMESTAMPTZ NOT NULL,
    temperature DOUBLE PRECISION NOT NULL,
    humidity    DOUBLE PRECISION NOT NULL,
    soil_moisture DOUBLE PRECISION NOT NULL,
    PRIMARY KEY (reading_id, ts)
) PARTITION BY RANGE (ts);

-- Partitions covering 2024-01-01 .. 2024-04-01 (dataset window)
CREATE TABLE readings_p_2024_01 PARTITION OF readings_partitioned
    FOR VALUES FROM ('2024-01-01') TO ('2024-02-01');
CREATE TABLE readings_p_2024_02 PARTITION OF readings_partitioned
    FOR VALUES FROM ('2024-02-01') TO ('2024-03-01');
CREATE TABLE readings_p_2024_03 PARTITION OF readings_partitioned
    FOR VALUES FROM ('2024-03-01') TO ('2024-04-01');
CREATE TABLE readings_p_default PARTITION OF readings_partitioned DEFAULT;

CREATE INDEX idx_readings_part_sensor_ts ON readings_partitioned (sensor_id, ts DESC);
CREATE INDEX idx_readings_part_ts ON readings_partitioned (ts);
