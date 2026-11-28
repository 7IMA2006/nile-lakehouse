with raw as (
    select * from {{ ref('trip_quality') }}
),

cleaned as (
    select
        md5(source_file || ':' || cast(source_row_number as varchar)) as trip_id,
        source_file,
        source_row_number,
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
    where rejection_reason is null
)

select * from cleaned
