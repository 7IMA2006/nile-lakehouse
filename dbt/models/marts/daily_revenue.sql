select
    pickup_date,
    count(*) as total_trips,
    round(sum(total_amount), 2) as total_revenue,
    round(sum(fare_amount), 2) as total_fares,
    round(sum(tip_amount), 2) as total_tips,
    round(avg(fare_amount), 2) as avg_fare,
    round(avg(trip_distance), 2) as avg_distance_miles,
    round(avg(trip_minutes), 1) as avg_trip_minutes,
    round(avg(tip_pct), 2) as avg_tip_pct
from {{ ref('stg_yellow_trips') }}
group by pickup_date
order by pickup_date
