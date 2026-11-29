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

- [x] Delta Lake snapshots of every layer, with tested time travel
- [x] Dagster asset orchestration with fail-closed quality gates
- [ ] Dagster schedules and partitions
- [ ] Great Expectations / dbt-expectations suites
- [ ] Docker Compose for one-command setup
- [ ] Streaming ingestion (Redpanda + Kafka consumer)

## License

MIT - see [LICENSE](LICENSE).

## Delta Lake and orchestration

Run `make orchestrate` to materialize five Dagster assets: sample_source -> bronze -> silver_gold -> validated_marts -> delta_snapshots. `dbt build` must pass, then a second gate checks non-empty marts, gold/silver count reconciliation, and invalid trip rows. A failure blocks Delta publication. The default orchestration uses clearly labelled synthetic data.

Delta snapshots are stored under `data/delta/{bronze,silver,gold}/`. Each overwrite creates a new transaction-log version. `tests/test_delta.py` verifies version 0 can still be read after version 1 is written and verifies that invalid rows fail the gate. `make delta` exports an existing DuckDB pipeline without generating sample data. DuckDB remains the query engine; this is not a distributed Spark implementation.


## Verified full-month run (28 November 2026)

Ran the official January 2025 NYC TLC yellow-taxi file, not a sample: **3,475,226 raw trips** and **265 zones**. The complete run passes 17 dbt nodes (6 models and 11 data tests), the Dagster quality-gate function, and Delta export. It produced **2,816,343 accepted trips**, **658,883 quarantined trips**, 31 daily rows and 251 pickup-zone aggregates. See `evidence/` for source SHA-256, byte counts, exact rejection counts and actual dbt output.

This exposed two defects hidden by sample data: the original trip hash collided for legitimate repeated records, and out-of-month source rows produced 33 days. IDs now use source filename plus physical row number. This is stable only for the same immutable source bytes, not a universal business ID. Out-of-month records are quarantined. No raw row is silently discarded: a dbt test reconciles bronze = accepted + rejected. Quarantine retains source values and a prioritized reason. Missing passenger counts are excluded by the current analytics contract, not asserted to be fraudulent trips. This removes many valid-looking records and may bias the aggregates; change the documented contract before using this for a business decision.

Use an isolated real-data directory so `make sample` cannot overwrite it:

```bash
export NILE_DATA_DIR=/tmp/nile-real
export NILE_DUCKDB_PATH=/tmp/nile-real/lakehouse.duckdb
export PYTHONPATH=src
python -m nile_lakehouse.ingest.download --months 2025-01
python -m nile_lakehouse.load
python -m dbt.cli.main build --project-dir dbt --profiles-dir dbt
python -m nile_lakehouse.delta
```

Do not use `make orchestrate` for this run: its first asset deliberately creates synthetic data. The full-month run calls each component explicitly. Source data is not redistributed in Git. See `docs/DATA_SOURCES.md` for access terms and limitations. This is a correctness run on one month, not a scale or performance benchmark.

## All-table publication boundary

Dagster now publishes a new immutable bundle under `data/published/<run-id>/` and replaces `current.json` only after all Delta tables and the bundle manifest have been written. Readers must load `current.json` once and use only that run's table paths. A failed second-table export leaves the previous pointer unchanged, verified by failure injection. Older bundles are retained for rollback. All exports use one DuckDB read transaction. The real January dataset was exported through this path, with its manifest committed in `evidence/tlc-2025-01-bundle.json`.

This is a local single-publisher filesystem protocol, NOT a distributed catalog transaction or crash-durability guarantee. Atomic rename requires the same local filesystem. Power loss, fsync durability, multiple competing publishers, cleanup/retention and remote object-store pointer semantics are not tested. A killed process can leave an unreferenced incomplete run directory, which readers must ignore. Direct `export_delta`/`make delta` remains available for per-table version demonstrations but does not offer an all-table publication boundary. Nine local tests pass.

## Edge-value and bronze rollback checks

The real dbt quarantine CASE is now tested directly against NULL, NaN, Infinity, invalid durations, missing passengers and out-of-month fixtures. Nonfinite fare/distance values are quarantined, not allowed to poison aggregates. The same full real month still passes all 17 dbt nodes after this change. Loading trips and zones now shares a DuckDB transaction: removing the zone file after an earlier successful load proves that a failed reload cannot leave new trips paired with old zones. 23 local tests pass. This does not provide all-model dbt transactional isolation; only the explicit bronze transaction and published bundle pointer have those documented boundaries.

Bundle cleanup now re-reads `current.json` after publication errors. A lost rename response must not delete the bundle the pointer already activated. If pointer inspection is unreadable/ambiguous, the candidate is retained for operator inspection rather than destroyed. Failure before rename still preserves the previous pointer and cleans an inactive candidate. Tests inject both pre-rename failure and successful-rename-then-error and reopen the active Delta tables. This remains local, single-publisher behavior, not distributed/power-loss durability.

Dashboard KPIs now aggregate by trips rather than averaging daily averages: average fare is total fares / accepted trips, and the tip indicator is explicitly total tips / fares. Dollar revenue and trip counts use separate charts, not one mixed-unit axis. Both marts are read in one DuckDB read transaction. The dashboard honors `NILE_DUCKDB_PATH`, labels that it reads working DuckDB marts (not the immutable Delta bundle), and warns that quarantined rows are excluded. Actual January 2025 accepted-trip dashboard smoke: 2,816,343 trips, $77,960,577 rounded total revenue, $18.25 average fare, 19.2% aggregate tips/fares. These are filtered-data descriptive metrics, not all TLC trips or a measure of cash tipping behavior.

### Optional pinned source verification

```bash
PYTHONPATH=src python -m nile_lakehouse.ingest.download --months 2025-01 \
  --checksum-manifest evidence/tlc-2025-01-source-manifest.json \
  --output-manifest /tmp/observed-sources.json
```

The optional reviewed manifest must cover every requested URL. Downloaded bytes and existing files are SHA-256 checked against it; mismatches fail instead of silently skipping a corrupt final file or publishing a bad partial. Without pins, hashes are reported but authenticity is not verified. Observed hashes identify bytes, not publisher endorsement or permission. The committed January manifest was measured in the documented real-month run, not signed by NYC. A publisher update needs deliberate review and new pins, not automatic replacement. Downloads now use unique private staging and no-clobber publication: a racing final file is preserved and the loser fails for inspection. Failed/interrupted staging is cleaned, not resumed. Same-filesystem hard links are required; there is no content-schema validation or multi-file atomic source commit. Both retained January source files were rehashed successfully against the manifest.

Accepted-row quality now additionally rejects missing/nonfinite `total_amount` and `tip_amount` with distinct prioritized reasons, after invalid fare and before distance. Previously these could pass the CASE and poison gold revenue/tip sums; a direct SQL edge fixture reproduced it. A dbt assertion and publication quality gate cover both fields. This intentionally tightens accepted-row semantics for future inputs; it does not newly reject all negative amounts or assert that fare plus fees equals total. Rechecking the retained January 2025 accepted set found zero rows affected, so the published month counts and dashboard figures remain unchanged.

Passenger validation now reflects TLC's DOUBLE source column: NaN/Infinity, fractional values and values above INT32 are quarantined before accepted rows cast to integer. An integer-only test fixture had hidden the NaN cast failure; edge tests now use DOUBLE and cover the valid cast boundary too. This is type/castability validation, not a claim that INT32-sized passenger counts are physically plausible. Retained January rebuild still passes 18 dbt nodes with unchanged accepted/rejection counts; evidence is in `evidence/tlc-2025-01-passenger-gate.json`.


## Operational release 0.2

Bronze loading now handles quoted operator paths safely through SQL parameters. Filesystem Delta export rejects unusual table names instead of allowing path traversal; failure leaves the current bundle pointer unchanged. Downloader uses unique private staging, optional hash verification and atomic no-clobber publication, with interruption/race tests. See [ADR](docs/adr/0001-paths-and-publication.md) and [security scope](SECURITY.md).

`make all` still runs the authored sample pipeline, not a real-source download. Optional isolated end-to-end sample: `docker build -t nile-lakehouse-local .` then `docker run --rm --network none --read-only --tmpfs /tmp:rw,noexec,nosuid,size=768m nile-lakehouse-local`. CI builds and runs this separately; no Docker daemon was available locally. Container writes its generated sample/dbt outputs under /tmp, never into retained real-data paths. Mutable base/dependency ranges are not a hermetic lock or production-readiness certificate.
