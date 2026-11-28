import duckdb
import pytest
from deltalake import DeltaTable
from dagster import Failure
from nile_lakehouse.delta import export_delta
from nile_lakehouse.orchestration import quality_gate

def test_delta_time_travel(tmp_path):
    db=tmp_path/'test.duckdb'
    with duckdb.connect(str(db)) as con:
        con.execute('create schema bronze; create table bronze.example as select 1 as id')
    root=tmp_path/'delta'
    assert export_delta(db,root)['bronze.example']['version']==0
    with duckdb.connect(str(db)) as con:
        con.execute('insert into bronze.example values (2)')
    assert export_delta(db,root)['bronze.example']['version']==1
    assert DeltaTable(str(root/'bronze/example'),version=0).to_pyarrow_table().num_rows==1
    assert DeltaTable(str(root/'bronze/example')).to_pyarrow_table().num_rows==2

def test_quality_gate_blocks_invalid(tmp_path):
    db=tmp_path/'test.duckdb'
    with duckdb.connect(str(db)) as con:
        con.execute('create schema gold; create schema silver; create table gold.daily_revenue as select 1 as total_trips; create table silver.stg_yellow_trips as select -1 as fare_amount,12.0 as total_amount,2.0 as tip_amount, 1 as trip_distance, 1 as trip_minutes')
    with pytest.raises(Failure): quality_gate(db)
