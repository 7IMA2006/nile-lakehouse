import duckdb

from nile_lakehouse.config import BRONZE_DIR, DUCKDB_PATH
from nile_lakehouse.load import load_bronze


def test_load_bronze(tmp_path, monkeypatch):
    import nile_lakehouse.load as load_mod

    trips_path = BRONZE_DIR / "yellow_tripdata_2025-01.parquet"
    zones_path = BRONZE_DIR / "taxi_zone_lookup.csv"
    if not trips_path.exists() or not zones_path.exists():
        import pytest

        pytest.skip("run `make sample` first")

    load_bronze()
    con = duckdb.connect(str(DUCKDB_PATH), read_only=True)
    try:
        trips = con.execute("select count(*) from bronze.yellow_trips").fetchone()[0]
        zones = con.execute("select count(*) from bronze.taxi_zones").fetchone()[0]
    finally:
        con.close()
    assert trips > 0
    assert zones > 0
    assert load_mod.DUCKDB_PATH == DUCKDB_PATH
