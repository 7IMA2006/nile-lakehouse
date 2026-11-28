"""Dagster asset graph. Quality failures stop gold publication to Delta."""
import os
import subprocess
import sys
from dagster import asset, Definitions, Failure, MaterializeResult, materialize
import duckdb
from nile_lakehouse.config import REPO_ROOT, DUCKDB_PATH, BRONZE_DIR
from nile_lakehouse.ingest.sample_data import generate_trips, generate_zones
from nile_lakehouse.load import load_bronze
from nile_lakehouse.delta import export_delta, publish_bundle


def quality_gate(path=DUCKDB_PATH):
    with duckdb.connect(str(path), read_only=True) as con:
        rows = con.execute('select count(*) from gold.daily_revenue').fetchone()[0]
        total = con.execute('select sum(total_trips) from gold.daily_revenue').fetchone()[0]
        silver = con.execute('select count(*) from silver.stg_yellow_trips').fetchone()[0]
        bad = con.execute('select count(*) from silver.stg_yellow_trips where fare_amount is null or not isfinite(fare_amount) or fare_amount<0 or total_amount is null or not isfinite(total_amount) or tip_amount is null or not isfinite(tip_amount) or trip_distance is null or not isfinite(trip_distance) or trip_distance<=0 or trip_minutes is null or not isfinite(trip_minutes) or trip_minutes<=0').fetchone()[0]
    if not rows or not silver or total != silver or bad:
        raise Failure(f'Quality gate failed: days={rows}, gold={total}, silver={silver}, invalid={bad}')
    return {'days':rows,'trips':silver,'invalid_rows':bad}

@asset
def sample_source():
    BRONZE_DIR.mkdir(parents=True, exist_ok=True)
    generate_trips(rows=20000).write_parquet(BRONZE_DIR/'yellow_tripdata_2025-01.parquet')
    generate_zones().write_csv(BRONZE_DIR/'taxi_zone_lookup.csv')

@asset(deps=[sample_source])
def bronze():
    load_bronze()

@asset(deps=[bronze])
def silver_gold():
    env = dict(os.environ, NILE_DUCKDB_PATH=str(DUCKDB_PATH))
    subprocess.run([sys.executable,'-m','dbt.cli.main','build','--project-dir','dbt','--profiles-dir','dbt'],cwd=REPO_ROOT,env=env,check=True)

@asset(deps=[silver_gold])
def validated_marts():
    return MaterializeResult(metadata=quality_gate())

@asset(deps=[validated_marts])
def delta_snapshots():
    manifest=publish_bundle()
    return MaterializeResult(metadata={'run_id':manifest['run_id'],'tables':len(manifest['tables'])})

assets=[sample_source,bronze,silver_gold,validated_marts,delta_snapshots]
defs=Definitions(assets=assets)
if __name__=='__main__':
    result=materialize(assets)
    if not result.success: raise SystemExit(1)
