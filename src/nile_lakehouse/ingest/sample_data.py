"""Generate a deterministic synthetic sample of NYC-style taxi trips.

Used for CI and for trying the pipeline without downloading gigabytes of
real TLC data. The sample mirrors the real yellow taxi schema closely
enough for the dbt models to run unchanged.
"""
from __future__ import annotations

import argparse
import datetime as dt

import polars as pl

from nile_lakehouse.config import BRONZE_DIR

ZONE_COUNT = 263


def generate_trips(rows: int = 50_000, month: dt.date = dt.date(2025, 1, 1), seed: int = 42) -> pl.DataFrame:
    """Build a synthetic trips DataFrame matching the TLC yellow schema."""
    import numpy as np

    rng = np.random.default_rng(seed)
    days_in_month = 31
    base = dt.datetime(month.year, month.month, 1)

    pickup_offsets_sec = rng.integers(0, days_in_month * 86_400, size=rows)
    durations_sec = rng.integers(60, 7_200, size=rows)
    pickups = [base + dt.timedelta(seconds=int(s)) for s in pickup_offsets_sec]
    dropoffs = [p + dt.timedelta(seconds=int(d)) for p, d in zip(pickups, durations_sec)]

    distances = np.round(rng.gamma(shape=2.0, scale=2.5, size=rows), 2)
    fares = np.round(4.5 + distances * 2.8 + rng.normal(0, 2.0, size=rows), 2)
    tips = np.round(np.maximum(0.0, fares * rng.normal(0.15, 0.08, size=rows)), 2)
    tolls = np.round(rng.choice([0.0, 0.0, 0.0, 6.55, 10.17], size=rows), 2)
    extras = rng.choice([0.0, 1.0, 2.5], size=rows).astype(float)
    mta = np.full(rows, 0.5)
    improvement = np.full(rows, 1.0)
    totals = np.round(fares + tips + tolls + extras + mta + improvement, 2)

    return pl.DataFrame(
        {
            "VendorID": rng.integers(1, 3, size=rows),
            "tpep_pickup_datetime": pickups,
            "tpep_dropoff_datetime": dropoffs,
            "passenger_count": rng.integers(1, 5, size=rows).astype(float),
            "trip_distance": distances,
            "RatecodeID": np.ones(rows),
            "store_and_fwd_flag": rng.choice(["N", "N", "N", "Y"], size=rows),
            "PULocationID": rng.integers(1, ZONE_COUNT + 1, size=rows),
            "DOLocationID": rng.integers(1, ZONE_COUNT + 1, size=rows),
            "payment_type": rng.integers(1, 7, size=rows),
            "fare_amount": fares,
            "extra": extras,
            "mta_tax": mta,
            "tip_amount": tips,
            "tolls_amount": tolls,
            "improvement_surcharge": improvement,
            "total_amount": totals,
            "congestion_surcharge": np.full(rows, 2.5),
            "airport_fee": np.zeros(rows),
        }
    )


def generate_zones() -> pl.DataFrame:
    """Small synthetic zone lookup matching the TLC taxi_zone_lookup schema."""
    boroughs = ["Manhattan", "Brooklyn", "Queens", "Bronx", "Staten Island"]
    return pl.DataFrame(
        {
            "LocationID": list(range(1, ZONE_COUNT + 1)),
            "Borough": [boroughs[(i - 1) % len(boroughs)] for i in range(1, ZONE_COUNT + 1)],
            "Zone": [f"Sample Zone {i}" for i in range(1, ZONE_COUNT + 1)],
            "service_zone": ["Yellow Zone" if i % 4 else "Boro Zone" for i in range(1, ZONE_COUNT + 1)],
        }
    )


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--rows", type=int, default=50_000)
    parser.add_argument("--month", default="2025-01", help="YYYY-MM")
    args = parser.parse_args()

    BRONZE_DIR.mkdir(parents=True, exist_ok=True)
    month = dt.date.fromisoformat(args.month + "-01")

    trips = generate_trips(rows=args.rows, month=month)
    trips_path = BRONZE_DIR / f"yellow_tripdata_{args.month}.parquet"
    trips.write_parquet(trips_path)

    zones = generate_zones()
    zones_path = BRONZE_DIR / "taxi_zone_lookup.csv"
    zones.write_csv(zones_path)

    print(f"wrote {trips.height} trips -> {trips_path}")
    print(f"wrote {zones.height} zones -> {zones_path}")


if __name__ == "__main__":
    main()
