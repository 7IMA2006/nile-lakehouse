"""Download real NYC TLC yellow taxi trip files into the bronze layer.

Usage:
    python -m nile_lakehouse.ingest.download --months 2025-01 2025-02
"""
from __future__ import annotations

import argparse
import re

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
        partial = dest.with_suffix(dest.suffix + ".partial")
        with open(partial, "wb") as fh:
            for chunk in r.iter_content(chunk_size=1 << 20):
                fh.write(chunk)
        partial.replace(dest)
    print(f"saved -> {dest}")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--months", nargs="+", required=True, help="YYYY-MM list")
    args = parser.parse_args()

    if any(not re.fullmatch(r"[0-9]{4}-(0[1-9]|1[0-2])", month) for month in args.months):
        parser.error("months must use YYYY-MM with a valid month")
    fetch(NYC_ZONES_URL, BRONZE_DIR / "taxi_zone_lookup.csv")
    for month in args.months:
        fetch(
            f"{NYC_TLC_BASE_URL}/yellow_tripdata_{month}.parquet",
            BRONZE_DIR / f"yellow_tripdata_{month}.parquet",
        )


if __name__ == "__main__":
    main()
