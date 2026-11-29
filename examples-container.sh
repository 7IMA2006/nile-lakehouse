#!/bin/sh
set -eu
cp -R /app/dbt /tmp/dbt
python -m nile_lakehouse.ingest.sample_data --rows 2000
python -m nile_lakehouse.load
dbt build --project-dir /tmp/dbt --profiles-dir /tmp/dbt
python -c 'from nile_lakehouse.orchestration import quality_gate; from nile_lakehouse.delta import publish_bundle; print(quality_gate()); print(publish_bundle())'
