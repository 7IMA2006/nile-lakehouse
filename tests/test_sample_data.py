import datetime as dt

from nile_lakehouse.ingest.sample_data import generate_trips, generate_zones


def test_generate_trips_schema_and_rows():
    df = generate_trips(rows=500, month=dt.date(2025, 1, 1))
    assert df.height == 500
    for col in [
        "tpep_pickup_datetime",
        "tpep_dropoff_datetime",
        "PULocationID",
        "DOLocationID",
        "fare_amount",
        "total_amount",
    ]:
        assert col in df.columns


def test_generate_trips_values_sane():
    df = generate_trips(rows=500)
    assert df["fare_amount"].min() >= 0
    assert df["trip_distance"].min() > 0
    assert (df["tpep_dropoff_datetime"] > df["tpep_pickup_datetime"]).all()


def test_generate_zones():
    df = generate_zones()
    assert df.height == 263
    assert df["LocationID"].is_unique().all()
