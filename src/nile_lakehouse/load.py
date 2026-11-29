"""Load bronze parquet/CSV files into the DuckDB lakehouse (bronze schema).

dbt then builds silver and gold on top of these tables inside the same
DuckDB file.
"""
from __future__ import annotations

import duckdb

from nile_lakehouse.config import BRONZE_DIR, DUCKDB_PATH


def load_bronze() -> None:
    DUCKDB_PATH.parent.mkdir(parents=True, exist_ok=True)
    trips_glob = (BRONZE_DIR / "yellow_tripdata_*.parquet").as_posix()
    zones_csv = (BRONZE_DIR / "taxi_zone_lookup.csv").as_posix()

    con = duckdb.connect(str(DUCKDB_PATH))
    try:
        con.execute("BEGIN TRANSACTION")
        con.execute("CREATE SCHEMA IF NOT EXISTS bronze")
        con.execute(
            f"""
            CREATE OR REPLACE TABLE bronze.yellow_trips AS
            SELECT * EXCLUDE(filename,file_row_number),
              regexp_extract(filename, '[^/]+$') AS source_file,
              file_row_number AS source_row_number
            FROM read_parquet(?, union_by_name = true, filename=true, file_row_number=true)
            """,[trips_glob]
        )
        con.execute(
            f"""
            CREATE OR REPLACE TABLE bronze.taxi_zones AS
            SELECT * FROM read_csv_auto(?, header = true)
            """,[zones_csv]
        )
        trips = con.execute("SELECT count(*) FROM bronze.yellow_trips").fetchone()[0]
        zones = con.execute("SELECT count(*) FROM bronze.taxi_zones").fetchone()[0]
        con.execute("COMMIT")
        print(f"bronze.yellow_trips: {trips} rows")
        print(f"bronze.taxi_zones:   {zones} rows")
    except BaseException:
        try:con.execute("ROLLBACK")
        except duckdb.TransactionException:pass
        raise
    finally:
        con.close()


if __name__ == "__main__":
    load_bronze()
