# InfluxDB 2.x schema (Flux)

## Organization / bucket
- Org: `agrotime` (from `.env`)
- Bucket: `sensors`

## Measurement
- Measurement name: `readings`

## Tags
- `sensor_id` (string) — sensor identity for filtering

## Fields
- `temperature` (float) — °C
- `humidity` (float) — %
- `soil_moisture` (float) — %

## Timestamp
- Point timestamp = reading UTC time (`ts`)

## Equivalent queries (Flux)

### Time-range
```
from(bucket: "sensors")
  |> range(start: start, stop: stop)
  |> filter(fn: (r) => r._measurement == "readings" and r.sensor_id == "1")
  |> pivot(rowKey: ["_time"], columnKey: ["_field"], valueColumn: "_value")
```

### Latest value (pivoted to one row)
```
from(bucket: "sensors")
  |> range(start: 0)
  |> filter(fn: (r) => r._measurement == "readings" and r.sensor_id == "1")
  |> last()
  |> group()
  |> pivot(rowKey: ["_time"], columnKey: ["_field"], valueColumn: "_value")
```

### Hourly average (pivoted to one row per hour)
```
from(bucket: "sensors")
  |> range(start: start, stop: stop)
  |> filter(fn: (r) => r._measurement == "readings" and r.sensor_id == "1")
  |> aggregateWindow(every: 1h, fn: mean, createEmpty: false)
  |> pivot(rowKey: ["_time"], columnKey: ["_field"], valueColumn: "_value")
  |> sort(columns: ["_time"])
```
