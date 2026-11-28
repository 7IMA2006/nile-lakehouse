PYTHONPATH := src
export PYTHONPATH
export NILE_DUCKDB_PATH := $(CURDIR)/data/lakehouse.duckdb

.PHONY: setup sample load dbt-build all dash test

setup:
	pip install -r requirements.txt

sample:
	python -m nile_lakehouse.ingest.sample_data --rows 50000

download:
	python -m nile_lakehouse.ingest.download --months 2025-01

load:
	python -m nile_lakehouse.load

dbt-build:
	dbt build --project-dir dbt --profiles-dir dbt

all: sample load dbt-build

dash:
	streamlit run app/dashboard.py

test:
	pytest tests/ -q

orchestrate:
	python -m nile_lakehouse.orchestration

delta:
	python -m nile_lakehouse.delta
