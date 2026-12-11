# Relational schema and normalization

## Relational schema (PostgreSQL baseline)

### sensors
| Column | Type | Constraints |
|--------|------|-------------|
| sensor_id | INTEGER | PRIMARY KEY |
| name | TEXT | NOT NULL |
| location | TEXT | NOT NULL |

### readings
| Column | Type | Constraints |
|--------|------|-------------|
| reading_id | BIGSERIAL | PRIMARY KEY |
| sensor_id | INTEGER | NOT NULL, FK → sensors(sensor_id) |
| ts | TIMESTAMPTZ | NOT NULL |
| temperature | DOUBLE PRECISION | NOT NULL |
| humidity | DOUBLE PRECISION | NOT NULL |
| soil_moisture | DOUBLE PRECISION | NOT NULL |

Indexes: `(sensor_id, ts DESC)`, `(ts)`.

### readings_partitioned
Same attributes as `readings`, `PRIMARY KEY (reading_id, ts)`, `PARTITION BY RANGE (ts)` with monthly partitions for the synthetic window.

## TimescaleDB
Same logical `sensors` + `readings` attributes; `readings` is a hypertable on `ts` with 1-day chunks. Compression settings (when enabled): segmentby `sensor_id`, orderby `ts DESC`.

**Storage measurement:** use `hypertable_size('readings')` (includes chunks + indexes). Do not use parent-only `pg_total_relation_size('readings')` for hypertables.

## InfluxDB 2.x
See `sql/influx_schema.md`. Measurement `readings`; tag `sensor_id`; fields `temperature`, `humidity`, `soil_moisture`.

## Normalization justification
- **1NF:** Atomic attributes only; no repeating groups.
- **2NF:** Non-key attributes of `sensors` depend on full PK `sensor_id`. Reading measures depend on the reading identity (`reading_id` or `(sensor_id, ts)` logically).
- **3NF / BCNF intent:** Sensor descriptive attributes (`name`, `location`) are stored once in `sensors`, not repeated per reading, avoiding transitive redundancy. Measure fields depend on the reading event, not on other non-key attributes.
- Denormalization avoided for the academic baseline; Influx tags/fields mirror the same logical separation (identity vs measures).
