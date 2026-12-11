# Findings (technical evidence)

Generated from actual `results/raw/trials.csv` and `results/summary.csv`.

## Summary table

     engine                    metric      query  n_rows                                                                                                             notes  n         mean       median    stdev          min          max status
   influxdb              ingest_paced        NaN   10000                                                                                 target_rate=10000;wall_s=1.000437  1 9.995632e+03 9.995632e+03 0.000000 9.995632e+03 9.995632e+03     ok
   influxdb              ingest_paced        NaN   10000                                                                                 target_rate=1000;wall_s=10.000612  1 9.999388e+02 9.999388e+02 0.000000 9.999388e+02 9.999388e+02     ok
   influxdb              ingest_paced        NaN   10000                                                                                  target_rate=5000;wall_s=2.000597  1 4.998508e+03 4.998508e+03 0.000000 4.998508e+03 4.998508e+03     ok
   influxdb        ingest_unthrottled        NaN    1000                                                                                 elapsed_s=0.029289;influx=v2.7.11  1 3.414216e+04 3.414216e+04 0.000000 3.414216e+04 3.414216e+04     ok
   influxdb        ingest_unthrottled        NaN   10000                                                                                 elapsed_s=0.169853;influx=v2.7.11  1 5.887440e+04 5.887440e+04 0.000000 5.887440e+04 5.887440e+04     ok
   influxdb        ingest_unthrottled        NaN  100000                                                                                 elapsed_s=1.513316;influx=v2.7.11  1 6.608007e+04 6.608007e+04 0.000000 6.608007e+04 6.608007e+04     ok
   influxdb           query_latency_s hourly_avg    1000                                                                                                               NaN  3 1.170233e-02 5.723300e-03 0.010498 5.559700e-03 2.382400e-02     ok
   influxdb           query_latency_s hourly_avg   10000                                                                                                               NaN  3 2.186493e-02 2.641770e-02 0.013901 6.258600e-03 3.291850e-02     ok
   influxdb           query_latency_s hourly_avg  100000                                                                                                               NaN  3 6.382700e-03 6.259800e-03 0.000349 6.111700e-03 6.776600e-03     ok
   influxdb           query_latency_s     latest    1000                                                                                                               NaN  3 5.253100e-03 5.099400e-03 0.000301 5.059500e-03 5.600400e-03     ok
   influxdb           query_latency_s     latest   10000                                                                                                               NaN  3 1.268983e-02 6.073400e-03 0.012104 5.335700e-03 2.666040e-02     ok
   influxdb           query_latency_s     latest  100000                                                                                                               NaN  3 8.592900e-03 5.408300e-03 0.005773 5.113500e-03 1.525690e-02     ok
   influxdb           query_latency_s time_range    1000                                                                                                               NaN  3 7.776867e-03 6.868000e-03 0.002328 6.040100e-03 1.042250e-02     ok
   influxdb           query_latency_s time_range   10000                                                                                                               NaN  3 1.000613e-02 6.806100e-03 0.006085 6.189200e-03 1.702310e-02     ok
   influxdb           query_latency_s time_range  100000                                                                                                               NaN  3 1.580967e-02 8.442800e-03 0.013603 7.479500e-03 3.150670e-02     ok
   influxdb             storage_bytes        NaN    1000 du -sb /var/lib/influxdb2 (engine data dir; includes metadata); agrotimedb_agro_influx_data     1         44.71MB  1 4.523241e+07 4.523241e+07 0.000000 4.523241e+07 4.523241e+07     ok
   influxdb             storage_bytes        NaN   10000 du -sb /var/lib/influxdb2 (engine data dir; includes metadata); agrotimedb_agro_influx_data     1         45.55MB  1 4.607032e+07 4.607032e+07 0.000000 4.607032e+07 4.607032e+07     ok
   influxdb             storage_bytes        NaN  100000 du -sb /var/lib/influxdb2 (engine data dir; includes metadata); agrotimedb_agro_influx_data     1         53.64MB  1 5.416629e+07 5.416629e+07 0.000000 5.416629e+07 5.416629e+07     ok
   postgres              ingest_paced        NaN   10000                                                                                 target_rate=10000;wall_s=1.000768  1 9.992329e+03 9.992329e+03 0.000000 9.992329e+03 9.992329e+03     ok
   postgres              ingest_paced        NaN   10000                                                                                 target_rate=1000;wall_s=10.000574  1 9.999426e+02 9.999426e+02 0.000000 9.999426e+02 9.999426e+02     ok
   postgres              ingest_paced        NaN   10000                                                                                  target_rate=5000;wall_s=2.000736  1 4.998162e+03 4.998162e+03 0.000000 4.998162e+03 4.998162e+03     ok
   postgres        ingest_unthrottled        NaN    1000                                                              elapsed_s=0.022376;pg=16.6 (Debian 16.6-1.pgdg120+1)  1 4.469154e+04 4.469154e+04 0.000000 4.469154e+04 4.469154e+04     ok
   postgres        ingest_unthrottled        NaN   10000                                                              elapsed_s=0.168061;pg=16.6 (Debian 16.6-1.pgdg120+1)  1 5.950224e+04 5.950224e+04 0.000000 5.950224e+04 5.950224e+04     ok
   postgres        ingest_unthrottled        NaN  100000                                                              elapsed_s=1.502675;pg=16.6 (Debian 16.6-1.pgdg120+1)  1 6.654801e+04 6.654801e+04 0.000000 6.654801e+04 6.654801e+04     ok
   postgres        partition_ingest_s        NaN  100000                                                                                                       partitioned  1 1.558396e+00 1.558396e+00 0.000000 1.558396e+00 1.558396e+00     ok
   postgres        partition_ingest_s        NaN  100000                                                                                                     unpartitioned  1 1.627957e+00 1.627957e+00 0.000000 1.627957e+00 1.627957e+00     ok
   postgres partition_query_latency_s hourly_avg  100000                                                                                                       partitioned  3 7.827333e-04 7.594000e-04 0.000058 7.399000e-04 8.489000e-04     ok
   postgres partition_query_latency_s hourly_avg  100000                                                                                                     unpartitioned  3 8.819333e-04 8.325000e-04 0.000108 8.071000e-04 1.006200e-03     ok
   postgres partition_query_latency_s     latest  100000                                                                                                       partitioned  3 6.944667e-04 6.546000e-04 0.000082 6.399000e-04 7.889000e-04     ok
   postgres partition_query_latency_s     latest  100000                                                                                                     unpartitioned  3 5.562000e-04 5.570000e-04 0.000019 5.368000e-04 5.748000e-04     ok
   postgres partition_query_latency_s time_range  100000                                                                                                       partitioned  3 8.296000e-04 8.022000e-04 0.000061 7.872000e-04 8.994000e-04     ok
   postgres partition_query_latency_s time_range  100000                                                                                                     unpartitioned  3 2.060700e-03 1.112000e-03 0.001661 1.091300e-03 3.978800e-03     ok
   postgres   partition_storage_bytes        NaN  100000                                                                                                       partitioned  1 1.875149e+07 1.875149e+07 0.000000 1.875149e+07 1.875149e+07     ok
   postgres   partition_storage_bytes        NaN  100000                                                                                                     unpartitioned  1 1.782579e+07 1.782579e+07 0.000000 1.782579e+07 1.782579e+07     ok
   postgres           query_latency_s hourly_avg    1000                                                                                                          readings  3 6.508333e-04 6.325000e-04 0.000044 6.185000e-04 7.015000e-04     ok
   postgres           query_latency_s hourly_avg   10000                                                                                                          readings  3 7.944000e-04 7.490000e-04 0.000083 7.439000e-04 8.903000e-04     ok
   postgres           query_latency_s hourly_avg  100000                                                                                                          readings  3 7.555667e-04 7.585000e-04 0.000016 7.385000e-04 7.697000e-04     ok
   postgres           query_latency_s     latest    1000                                                                                                          readings  3 7.425333e-04 7.467000e-04 0.000050 6.909000e-04 7.900000e-04     ok
   postgres           query_latency_s     latest   10000                                                                                                          readings  3 7.125667e-04 7.632000e-04 0.000122 5.738000e-04 8.007000e-04     ok
   postgres           query_latency_s     latest  100000                                                                                                          readings  3 5.224000e-04 5.236000e-04 0.000018 5.036000e-04 5.400000e-04     ok
   postgres           query_latency_s time_range    1000                                                                                                          readings  3 7.688333e-04 7.979000e-04 0.000114 6.428000e-04 8.658000e-04     ok
   postgres           query_latency_s time_range   10000                                                                                                          readings  3 7.824667e-04 7.831000e-04 0.000009 7.729000e-04 7.914000e-04     ok
   postgres           query_latency_s time_range  100000                                                                                                          readings  3 8.779000e-04 8.764000e-04 0.000019 8.600000e-04 8.973000e-04     ok
   postgres             storage_bytes        NaN    1000                                                     pg_total_relation_size(readings) tables+indexes; excludes WAL  1 2.457600e+05 2.457600e+05 0.000000 2.457600e+05 2.457600e+05     ok
   postgres             storage_bytes        NaN   10000                                                     pg_total_relation_size(readings) tables+indexes; excludes WAL  1 1.802240e+06 1.802240e+06 0.000000 1.802240e+06 1.802240e+06     ok
   postgres             storage_bytes        NaN  100000                                                     pg_total_relation_size(readings) tables+indexes; excludes WAL  1 1.782579e+07 1.782579e+07 0.000000 1.782579e+07 1.782579e+07     ok
timescaledb         compression_ratio        NaN    1000           chunks_compressed=1; before=229376; after=122880; ratio_uncompressed_over_compressed=1.8666666666666667  1 1.866667e+00 1.866667e+00 0.000000 1.866667e+00 1.866667e+00     ok
timescaledb         compression_ratio        NaN   10000         chunks_compressed=7; before=1908736; after=1138688; ratio_uncompressed_over_compressed=1.6762589928057554  1 1.676259e+00 1.676259e+00 0.000000 1.676259e+00 1.676259e+00     ok
timescaledb         compression_ratio        NaN  100000       chunks_compressed=70; before=18825216; after=11362304; ratio_uncompressed_over_compressed=1.656813266041817  1 1.656813e+00 1.656813e+00 0.000000 1.656813e+00 1.656813e+00     ok
timescaledb              ingest_paced        NaN   10000                                                                                 target_rate=10000;wall_s=1.182875  1 8.453982e+03 8.453982e+03 0.000000 8.453982e+03 8.453982e+03     ok
timescaledb              ingest_paced        NaN   10000                                                                                 target_rate=1000;wall_s=10.000610  1 9.999390e+02 9.999390e+02 0.000000 9.999390e+02 9.999390e+02     ok
timescaledb              ingest_paced        NaN   10000                                                                                  target_rate=5000;wall_s=2.000631  1 4.998424e+03 4.998424e+03 0.000000 4.998424e+03 4.998424e+03     ok
timescaledb        ingest_unthrottled        NaN    1000                                                                                      elapsed_s=0.094037;ts=2.17.2  1 1.063409e+04 1.063409e+04 0.000000 1.063409e+04 1.063409e+04     ok
timescaledb        ingest_unthrottled        NaN   10000                                                                                      elapsed_s=0.794856;ts=2.17.2  1 1.258090e+04 1.258090e+04 0.000000 1.258090e+04 1.258090e+04     ok
timescaledb        ingest_unthrottled        NaN  100000                                                                                      elapsed_s=9.335397;ts=2.17.2  1 1.071192e+04 1.071192e+04 0.000000 1.071192e+04 1.071192e+04     ok
timescaledb           query_latency_s hourly_avg    1000                                                                                                          readings  3 1.231667e-03 1.219500e-03 0.000290 9.477000e-04 1.527800e-03     ok
timescaledb           query_latency_s hourly_avg   10000                                                                                                          readings  3 1.183467e-03 1.197400e-03 0.000028 1.150900e-03 1.202100e-03     ok
timescaledb           query_latency_s hourly_avg  100000                                                                                                          readings  3 1.686367e-03 1.450900e-03 0.000570 1.271300e-03 2.336900e-03     ok
timescaledb           query_latency_s     latest    1000                                                                                                          readings  3 8.523000e-04 7.007000e-04 0.000298 6.602000e-04 1.196000e-03     ok
timescaledb           query_latency_s     latest   10000                                                                                                          readings  3 9.390000e-04 9.520000e-04 0.000024 9.111000e-04 9.539000e-04     ok
timescaledb           query_latency_s     latest  100000                                                                                                          readings  3 2.307100e-03 2.254700e-03 0.000114 2.229100e-03 2.437500e-03     ok
timescaledb           query_latency_s time_range    1000                                                                                                          readings  3 8.750667e-04 8.843000e-04 0.000050 8.213000e-04 9.196000e-04     ok
timescaledb           query_latency_s time_range   10000                                                                                                          readings  3 1.251667e-03 1.224800e-03 0.000124 1.143100e-03 1.387100e-03     ok
timescaledb           query_latency_s time_range  100000                                                                                                          readings  3 1.544200e-03 1.486600e-03 0.000373 1.203800e-03 1.942200e-03     ok
timescaledb             storage_bytes        NaN    1000                                                   uncompressed; hypertable_size(readings) includes chunks+indexes  1 2.293760e+05 2.293760e+05 0.000000 2.293760e+05 2.293760e+05     ok
timescaledb             storage_bytes        NaN   10000                                                   uncompressed; hypertable_size(readings) includes chunks+indexes  1 1.908736e+06 1.908736e+06 0.000000 1.908736e+06 1.908736e+06     ok
timescaledb             storage_bytes        NaN  100000                                                   uncompressed; hypertable_size(readings) includes chunks+indexes  1 1.882522e+07 1.882522e+07 0.000000 1.882522e+07 1.882522e+07     ok
timescaledb  storage_bytes_compressed        NaN    1000           chunks_compressed=1; before=229376; after=122880; ratio_uncompressed_over_compressed=1.8666666666666667  1 1.228800e+05 1.228800e+05 0.000000 1.228800e+05 1.228800e+05     ok
timescaledb  storage_bytes_compressed        NaN   10000         chunks_compressed=7; before=1908736; after=1138688; ratio_uncompressed_over_compressed=1.6762589928057554  1 1.138688e+06 1.138688e+06 0.000000 1.138688e+06 1.138688e+06     ok
timescaledb  storage_bytes_compressed        NaN  100000       chunks_compressed=70; before=18825216; after=11362304; ratio_uncompressed_over_compressed=1.656813266041817  1 1.136230e+07 1.136230e+07 0.000000 1.136230e+07 1.136230e+07     ok

## Concise findings

- Compared plain PostgreSQL, TimescaleDB, and InfluxDB 2.x on identical synthetic sensor readings.
- Measured unthrottled ingestion, paced target rates, time-range / latest / hourly-average query latency,
  storage size, Timescale compression attempt, and PostgreSQL partitioned vs unpartitioned tables.
- Prefer median latency/throughput from repeated query reps; see summary.csv for mean/stdev.

## Threats to validity

- Synthetic data on a single laptop (Docker Desktop / WSL), not production IoT hardware.
- Cache effects: warm-up queries used, but OS/page cache still influences timings.
- Storage scopes differ: PostgreSQL/Timescale use `pg_total_relation_size`; Influx uses `du` on data dir.
- Small datasets may leave Timescale data in an open (incompressible) chunk — compression marked partial/N/A.
- Limited scale (up to ~100k rows) may make differences noisy; retain raw CSV as evidence.
- Influx Flux semantics (e.g., `last()`, `aggregateWindow`) may not be bit-identical to SQL aggregates.
