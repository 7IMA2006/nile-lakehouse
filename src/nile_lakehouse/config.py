"""Central paths and settings for the nile-lakehouse pipeline."""
from pathlib import Path
import os

REPO_ROOT = Path(__file__).resolve().parents[2]
DATA_DIR = Path(os.environ.get("NILE_DATA_DIR", REPO_ROOT / "data"))
BRONZE_DIR = DATA_DIR / "bronze"
DUCKDB_PATH = Path(os.environ.get("NILE_DUCKDB_PATH", DATA_DIR / "lakehouse.duckdb"))

NYC_TLC_BASE_URL = "https://d37ci6vzurychx.cloudfront.net/trip-data"
NYC_ZONES_URL = "https://d37ci6vzurychx.cloudfront.net/misc/taxi_zone_lookup.csv"

PAYMENT_TYPES = {
    1: "Credit card",
    2: "Cash",
    3: "No charge",
    4: "Dispute",
    5: "Unknown",
    6: "Voided trip",
}
