-- One prioritized reason per rejected source row. Retain raw values for audit.
select *, case
    when tpep_pickup_datetime is null or tpep_dropoff_datetime is null then 'missing_timestamp'
    when strftime(tpep_pickup_datetime, '%Y-%m') != regexp_extract(source_file, '[0-9]{4}-[0-9]{2}') then 'outside_source_month'
    when fare_amount is null or not isfinite(fare_amount) or fare_amount < 0 then 'invalid_fare'
    when total_amount is null or not isfinite(total_amount) then 'invalid_total_amount'
    when tip_amount is null or not isfinite(tip_amount) then 'invalid_tip_amount'
    when trip_distance is null or not isfinite(trip_distance) or trip_distance <= 0 then 'invalid_distance'
    when passenger_count is null or not isfinite(passenger_count)
         or passenger_count <= 0 or passenger_count > 2147483647
         or passenger_count != trunc(passenger_count) then 'missing_or_invalid_passengers'
    when tpep_dropoff_datetime <= tpep_pickup_datetime then 'invalid_duration'
    else null end as rejection_reason
from {{ source('bronze','yellow_trips') }}
