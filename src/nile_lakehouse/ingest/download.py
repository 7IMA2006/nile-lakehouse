"""Download real NYC TLC yellow taxi trip files into the bronze layer.

Usage:
    python -m nile_lakehouse.ingest.download --months 2025-01 2025-02
"""
from __future__ import annotations

import argparse

import requests

from nile_lakehouse.config import BRONZE_DIR, NYC_TLC_BASE_URL, NYC_ZONES_URL


def fetch(url: str, dest) -> None:
    dest.parent.mkdir(parents=True, exist_ok=True)
    if dest.exists():
        print(f"skip {dest.name} (already downloaded)")
        return
    print(f"downloading {url}")
    with requests.get(url, stream=True, timeout=120) as r:
        r.raise_for_status()
        with open(dest, "wb") as fh:
            for chunk in r.iter_content(chunk_size=1 << 20):
                fh.write(chunk)
    print(f"saved -> {dest}")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--months", nargs="+", required=True, help="YYYY-MM list")
    args = parser.parse_args()

    fetch(NYC_ZONES_URL, BRONZE_DIR / "taxi_zone_lookup.csv")
    for month in args.months:
        fetch(
            f"{NYC_TLC_BASE_URL}/yellow_tripdata_{month}.parquet",
            BRONZE_DIR / f"yellow_tripdata_{month}.parquet",
        )


if __name__ == "__main__":
    main()
