# ER Diagram — Time-Series Storage and Query Performance for IoT Smart Agriculture Data

## Mermaid source

```mermaid
erDiagram
    SENSORS ||--o{ READINGS : produces
    SENSORS {
        int sensor_id PK
        text name
        text location
    }
    READINGS {
        bigint reading_id PK
        int sensor_id FK
        timestamptz ts
        float temperature
        float humidity
        float soil_moisture
    }
```

## Notes
- Logical model is identical across engines.
- TimescaleDB: `readings` is a hypertable on `ts` (no separate `reading_id` required).
- InfluxDB: measurement `readings`; tag `sensor_id`; fields `temperature`, `humidity`, `soil_moisture`; timestamp = `ts`.
- PostgreSQL partitioning experiment uses `readings_partitioned` with the same attributes, range-partitioned by `ts`.
