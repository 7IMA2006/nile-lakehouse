with raw as (
    select * from {{ source('bronze', 'yellow_trips') }}
),

cleaned as (
    select
        md5(
            coalesce(cast("VendorID" as varchar), '') || '|' ||
            coalesce(cast(tpep_pickup_datetime as varchar), '') || '|' ||
            coalesce(cast("PULocationID" as varchar), '') || '|' ||
            coalesce(cast("DOLocationID" as varchar), '')
        ) as trip_id,
        cast("VendorID" as integer) as vendor_id,
        cast(tpep_pickup_datetime as timestamp) as pickup_datetime,
        cast(tpep_dropoff_datetime as timestamp) as dropoff_datetime,
        cast(tpep_pickup_datetime as date) as pickup_date,
        cast(passenger_count as integer) as passenger_count,
        cast(trip_distance as double) as trip_distance,
        cast("RatecodeID" as integer) as ratecode_id,
        cast("PULocationID" as integer) as pickup_location_id,
        cast("DOLocationID" as integer) as dropoff_location_id,
        cast(payment_type as integer) as payment_type,
        cast(fare_amount as double) as fare_amount,
        cast(extra as double) as extra,
        cast(mta_tax as double) as mta_tax,
        cast(tip_amount as double) as tip_amount,
        cast(tolls_amount as double) as tolls_amount,
        cast(improvement_surcharge as double) as improvement_surcharge,
        cast(total_amount as double) as total_amount,
        cast(congestion_surcharge as double) as congestion_surcharge,
        epoch(cast(tpep_dropoff_datetime as timestamp) - cast(tpep_pickup_datetime as timestamp)) / 60.0 as trip_minutes,
        case
            when fare_amount > 0 then round(tip_amount / fare_amount * 100, 2)
            else 0
        end as tip_pct
    from raw
    where
        fare_amount >= 0
        and trip_distance > 0
        and coalesce(passenger_count, 0) > 0
        and tpep_dropoff_datetime > tpep_pickup_datetime
)

select * from cleaned
