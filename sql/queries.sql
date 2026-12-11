-- Shared logical queries (PostgreSQL / TimescaleDB)

-- Q1: Time-range filter for one sensor
-- SELECT ts, temperature, humidity, soil_moisture
-- FROM readings
-- WHERE sensor_id = :sensor_id AND ts >= :start_ts AND ts < :end_ts
-- ORDER BY ts;

-- Q2: Latest value per sensor (or for one sensor)
-- SELECT DISTINCT ON (sensor_id) sensor_id, ts, temperature, humidity, soil_moisture
-- FROM readings
-- WHERE sensor_id = :sensor_id
-- ORDER BY sensor_id, ts DESC;

-- Q3: Hourly averages in a window
-- SELECT date_trunc('hour', ts) AS hour,
--        avg(temperature) AS avg_temp,
--        avg(humidity) AS avg_humidity,
--        avg(soil_moisture) AS avg_soil
-- FROM readings
-- WHERE sensor_id = :sensor_id AND ts >= :start_ts AND ts < :end_ts
-- GROUP BY 1
-- ORDER BY 1;

-- Storage size (tables + indexes for readings)
-- SELECT pg_total_relation_size('readings');

-- Timescale compression (after setting policy / manual compress):
-- ALTER TABLE readings SET (
--   timescaledb.compress,
--   timescaledb.compress_segmentby = 'sensor_id',
--   timescaledb.compress_orderby = 'ts DESC'
-- );
-- SELECT compress_chunk(c) FROM show_chunks('readings') c;
