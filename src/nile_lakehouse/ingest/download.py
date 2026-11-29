"""Download real NYC TLC yellow taxi trip files into the bronze layer.

Usage:
    python -m nile_lakehouse.ingest.download --months 2025-01 2025-02
"""
from __future__ import annotations

import argparse
import re
import hashlib
import json
import os
import tempfile
from pathlib import Path

import requests

from nile_lakehouse.config import BRONZE_DIR, NYC_TLC_BASE_URL, NYC_ZONES_URL


def checksum(path):
    digest=hashlib.sha256()
    with open(path,'rb') as f:
        for chunk in iter(lambda:f.read(1<<20),b''):digest.update(chunk)
    return digest.hexdigest()


def fetch(url: str, dest, expected_sha256=None) -> dict:
    """Optional independent hash pins. Never trusts a sidecar as authentication."""
    if expected_sha256 is not None and not re.fullmatch('[a-fA-F0-9]{64}',expected_sha256):
        raise ValueError('expected_sha256 must be 64 hexadecimal characters')
    expected_sha256=expected_sha256.lower() if expected_sha256 else None
    dest.parent.mkdir(parents=True,exist_ok=True)
    if dest.exists():
        digest=checksum(dest)
        if expected_sha256 and digest!=expected_sha256:
            raise ValueError('Existing file checksum mismatch; inspect/remove explicitly')
        print(f"skip {dest.name} (existing, hash computed; pin verified={bool(expected_sha256)})")
        return {'url':url,'bytes':dest.stat().st_size,'sha256':digest,'pin_verified':bool(expected_sha256),'downloaded':False}
    print(f"downloading {url}")
    # Unique private staging prevents concurrent downloads sharing/truncating bytes.
    fd,stage=tempfile.mkstemp(prefix='.'+dest.name+'-',suffix='.partial',dir=dest.parent)
    partial=Path(stage)
    try:
        with os.fdopen(fd,'wb') as fh, requests.get(url,stream=True,timeout=120) as r:
            r.raise_for_status()
            total=0
            for chunk in r.iter_content(chunk_size=1<<20):
                total+=len(chunk)
                if total>2_000_000_000:raise ValueError('download exceeds 2 GB local safety budget')
                fh.write(chunk)
            fh.flush();os.fsync(fh.fileno())
        digest=checksum(partial)
        if expected_sha256 and digest!=expected_sha256:
            raise ValueError('Downloaded file checksum mismatch; final file untouched')
        # Atomic no-clobber publication. A racing winner must be inspected,
        # never overwritten by last-finisher-wins.
        os.link(partial,dest)
    finally:
        partial.unlink(missing_ok=True)
    print(f"saved -> {dest}")
    return {'url':url,'bytes':dest.stat().st_size,'sha256':digest,'pin_verified':bool(expected_sha256),'downloaded':True}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--months", nargs="+", required=True, help="YYYY-MM list")
    parser.add_argument('--checksum-manifest',help='Optional JSON list of independently reviewed url/sha256 entries; must cover every requested source')
    parser.add_argument('--output-manifest',help='Write observed hashes (not proof of publisher authenticity) after all downloads pass')
    args = parser.parse_args()

    if any(not re.fullmatch(r"[0-9]{4}-(0[1-9]|1[0-2])", month) for month in args.months):
        parser.error("months must use YYYY-MM with a valid month")
    sources=[(NYC_ZONES_URL,BRONZE_DIR/'taxi_zone_lookup.csv')]+[
        (f"{NYC_TLC_BASE_URL}/yellow_tripdata_{month}.parquet",BRONZE_DIR/f"yellow_tripdata_{month}.parquet") for month in args.months]
    pins={}
    if args.checksum_manifest:
        from pathlib import Path
        entries=json.loads(Path(args.checksum_manifest).read_text())
        for item in entries:
            if item['url'] in pins:parser.error('Duplicate source URL in checksum manifest')
            pins[item['url']]=item['sha256']
        if any(url not in pins for url,_ in sources):parser.error('Checksum manifest must cover every source')
    results=[fetch(url,path,pins.get(url)) for url,path in sources]
    if args.output_manifest:
        from pathlib import Path
        Path(args.output_manifest).write_text(json.dumps(results,indent=2))



if __name__ == "__main__":
    main()
