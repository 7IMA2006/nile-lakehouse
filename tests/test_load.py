import duckdb
import polars as pl
from nile_lakehouse.ingest.sample_data import generate_trips,generate_zones

def test_source_lineage_is_unique_and_repeatable(tmp_path,monkeypatch):
    import nile_lakehouse.load as mod
    bronze=tmp_path/'bronze';bronze.mkdir()
    trip=generate_trips(rows=1)
    pl.concat([trip,trip]).write_parquet(bronze/'yellow_tripdata_2025-01.parquet')
    generate_zones().write_csv(bronze/'taxi_zone_lookup.csv')
    db=tmp_path/'lake.duckdb'
    monkeypatch.setattr(mod,'BRONZE_DIR',bronze);monkeypatch.setattr(mod,'DUCKDB_PATH',db)
    results=[]
    for _ in range(2):
        mod.load_bronze()
        with duckdb.connect(str(db)) as c:
            rows=c.execute('select source_file,source_row_number from bronze.yellow_trips order by 2').fetchall()
        assert rows==[('yellow_tripdata_2025-01.parquet',0),('yellow_tripdata_2025-01.parquet',1)]
        results.append(rows)
    assert results[0]==results[1]

def test_zone_load_failure_cannot_half_replace_bronze(tmp_path,monkeypatch):
    import nile_lakehouse.load as mod
    import pytest
    bronze=tmp_path/'bronze';bronze.mkdir();db=tmp_path/'lake.db'
    monkeypatch.setattr(mod,'BRONZE_DIR',bronze);monkeypatch.setattr(mod,'DUCKDB_PATH',db)
    generate_trips(rows=2).write_parquet(bronze/'yellow_tripdata_2025-01.parquet')
    generate_zones().write_csv(bronze/'taxi_zone_lookup.csv');mod.load_bronze()
    generate_trips(rows=5).write_parquet(bronze/'yellow_tripdata_2025-01.parquet')
    (bronze/'taxi_zone_lookup.csv').unlink()
    with pytest.raises(duckdb.IOException):mod.load_bronze()
    with duckdb.connect(str(db)) as c:
        assert c.execute('select count(*) from bronze.yellow_trips').fetchone()[0]==2
        assert c.execute('select count(*) from bronze.taxi_zones').fetchone()[0]>0


def test_quoted_operator_paths_are_data_not_sql(tmp_path,monkeypatch):
    import nile_lakehouse.load as mod
    bronze=tmp_path/"operator's bronze";bronze.mkdir();db=tmp_path/'lake.db'
    monkeypatch.setattr(mod,'BRONZE_DIR',bronze);monkeypatch.setattr(mod,'DUCKDB_PATH',db)
    generate_trips(rows=2).write_parquet(bronze/'yellow_tripdata_2025-01.parquet')
    generate_zones().write_csv(bronze/'taxi_zone_lookup.csv')
    mod.load_bronze()
    with duckdb.connect(str(db)) as c:assert c.execute('select count(*) from bronze.yellow_trips').fetchone()[0]==2
