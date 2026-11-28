# Nile Lakehouse

An end-to-end, open-source **medallion lakehouse** that runs entirely on a laptop with free tools.
Raw NYC TLC taxi data flows through **bronze -> silver -> gold** layers and lands in a Streamlit dashboard.

Built as a hands-on data engineering portfolio project by [Ebrahim Fathy](https://github.com/7IMA2006).

## Architecture

```
NYC TLC data (parquet/CSV)          synthetic sample (CI / demo)
            |                                   |
            v                                   v
        +-------------------------------------------+
        | BRONZE  raw tables in DuckDB              |
        |   bronze.yellow_trips                     |
        |   bronze.taxi_zones                       |
        +-------------------------------------------+
            |  dbt-duckdb (staging, views)
            v
        +-------------------------------------------+
        | SILVER  cleaned, typed, tested            |
        |   silver.stg_yellow_trips                 |
        |   silver.stg_taxi_zones                   |
        |   tests: unique, not_null, relationships  |
        +-------------------------------------------+
            |  dbt-duckdb (marts, tables)
            v
        +-------------------------------------------+
        | GOLD  business aggregates                 |
        |   gold.daily_revenue                      |
        |   gold.zone_performance                   |
        +-------------------------------------------+
            |
            v
        Streamlit dashboard (app/dashboard.py)
```

## Stack (100% free and open source)

| Layer | Tool |
| --- | --- |
| Ingestion | Python, Polars, requests |
| Lakehouse storage | DuckDB + Parquet |
| Transformations + data tests | dbt Core (dbt-duckdb) |
| Dashboard | Streamlit |
| CI | GitHub Actions |

## Quickstart (5 minutes, no downloads)

```bash
make setup    # pip install -r requirements.txt
make all      # sample data -> bronze -> dbt build (silver + gold + tests)
make dash     # open the dashboard
```

`make sample` generates 50k deterministic synthetic trips that mirror the real
TLC schema, so the whole pipeline runs offline and in CI.

## Real data

```bash
make download   # fetches January 2025 yellow taxi data (~100 MB)
make load dbt-build
```

Change months in the `Makefile` or call the downloader directly:

```bash
python -m nile_lakehouse.ingest.download --months 2024-10 2024-11 2024-12
```

## Data quality

`dbt build` runs schema tests on every layer: uniqueness and not-null on keys,
accepted values on `payment_type`, and a referential test that every trip's
pickup zone exists in the zone lookup.

## Roadmap

- [ ] Delta Lake storage (delta-rs) with time travel
- [ ] Dagster orchestration with schedules and partitions
- [ ] Great Expectations / dbt-expectations suites
- [ ] Docker Compose for one-command setup
- [ ] Streaming ingestion (Redpanda + Kafka consumer)

## License

MIT - see [LICENSE](LICENSE).
