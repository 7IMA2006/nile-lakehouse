"""Run the actual model CASE on small edge fixtures, not a Python rewrite."""
from pathlib import Path
import duckdb
import pytest

@pytest.mark.parametrize('column,value,expected',[
 ('fare_amount',None,'invalid_fare'),('fare_amount',float('nan'),'invalid_fare'),
 ('fare_amount',float('inf'),'invalid_fare'),('fare_amount',-1,'invalid_fare'),
 ('total_amount',None,'invalid_total_amount'),('total_amount',float('nan'),'invalid_total_amount'),
 ('total_amount',float('inf'),'invalid_total_amount'),('tip_amount',None,'invalid_tip_amount'),
 ('tip_amount',float('nan'),'invalid_tip_amount'),('tip_amount',float('-inf'),'invalid_tip_amount'),
 ('trip_distance',float('nan'),'invalid_distance'),('trip_distance',float('inf'),'invalid_distance'),
 ('trip_distance',0,'invalid_distance'),('passenger_count',None,'missing_or_invalid_passengers'),
 ('passenger_count',0,'missing_or_invalid_passengers'),
 ('passenger_count',float('nan'),'missing_or_invalid_passengers'),
 ('passenger_count',float('inf'),'missing_or_invalid_passengers'),
 ('passenger_count',float('-inf'),'missing_or_invalid_passengers'),
 ('passenger_count',1.5,'missing_or_invalid_passengers'),
 ('passenger_count',2147483648,'missing_or_invalid_passengers'),
 ('tpep_dropoff_datetime','2025-01-01 00:00:00','invalid_duration'),
 ('tpep_pickup_datetime',None,'missing_timestamp'),
 ('source_file','yellow_tripdata_2024-12.parquet','outside_source_month'),
])
def test_actual_quarantine_expression(column,value,expected):
    row=dict(tpep_pickup_datetime='2025-01-01 00:00:00',tpep_dropoff_datetime='2025-01-01 00:10:00',source_file='yellow_tripdata_2025-01.parquet',fare_amount=10.0,trip_distance=1.0,passenger_count=1,total_amount=12.0,tip_amount=2.0)
    row[column]=value
    with duckdb.connect() as c:
        c.execute('create table raw(tpep_pickup_datetime timestamp,tpep_dropoff_datetime timestamp,source_file varchar,fare_amount double,trip_distance double,passenger_count double,total_amount double,tip_amount double)')
        c.execute('insert into raw values(?,?,?,?,?,?,?,?)',list(row.values()))
        sql=(Path(__file__).parents[1]/'dbt/models/staging/trip_quality.sql').read_text().replace("{{ source('bronze','yellow_trips') }}",'raw')
        result=c.execute(sql).fetchdf()
        assert result.rejection_reason.iloc[0]==expected


@pytest.mark.parametrize('value',[1.0,6.0,2147483647.0])
def test_valid_integral_passenger_values_are_castable(value):
    sql=(Path(__file__).parents[1]/'dbt/models/staging/trip_quality.sql').read_text().replace("{{ source('bronze','yellow_trips') }}",'raw')
    with duckdb.connect() as c:
        c.execute("""create table raw as select timestamp '2025-01-01' tpep_pickup_datetime,
           timestamp '2025-01-01 00:10:00' tpep_dropoff_datetime,
           'yellow_tripdata_2025-01.parquet' source_file,10.0 fare_amount,
           1.0 trip_distance,?::double passenger_count,12.0 total_amount,2.0 tip_amount""",[value])
        row=c.execute('select cast(passenger_count as integer),rejection_reason from ('+sql+')').fetchone()
        assert row==(int(value),None)
