# Data provenance and use

NYC TLC official trip records:
https://www.nyc.gov/site/tlc/about/tlc-trip-record-data.page

Files used in the measured run:
- https://d37ci6vzurychx.cloudfront.net/trip-data/yellow_tripdata_2025-01.parquet
- https://d37ci6vzurychx.cloudfront.net/misc/taxi_zone_lookup.csv

Retrieved 28 November 2026. Byte counts and SHA-256 are in `evidence/tlc-2025-01-source-manifest.json`. Files may be revised upstream. A checksum identifies the exact source used, not its accuracy. TLC states that provider-supplied records may contain errors and makes no representation of accuracy.

NYC Open Data use terms:
https://opendata.cityofnewyork.us/overview/#termsofuse

NYC public datasets are made available subject to NYC.gov terms, privacy policy and any agency-specific terms. No Creative Commons or MIT license for the source records is asserted here. The repository MIT license covers our code, not third-party datasets. Download from the official host; raw records are excluded from Git. This is an open-government data source under its published terms, not a claim of a permissive dataset license for arbitrary redistribution.

## Analytics contract

Rows with missing timestamps, pickup outside the filename month, negative/missing fare, nonpositive/missing distance, missing/nonpositive passenger count or nonpositive duration are quarantined in that priority order. A row can violate multiple conditions; the recorded reason is the first one only. All raw fields remain in bronze and the rejected view. Excluding missing passenger counts is an analytical choice that can cause selection bias. These totals must not be presented as the full city's revenue.

Trip IDs are hashes of source basename and physical row number. Replacing a file under the same name changes its identity contract; verify the manifest before reusing IDs. This is not cross-file duplicate detection or an incremental merge strategy.
