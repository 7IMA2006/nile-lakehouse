with trips as (
    select * from {{ ref('stg_yellow_trips') }}
),

zones as (
    select * from {{ ref('stg_taxi_zones') }}
)

select
    t.pickup_location_id,
    z.zone as pickup_zone,
    z.borough as pickup_borough,
    z.service_zone,
    count(*) as total_trips,
    round(sum(t.total_amount), 2) as total_revenue,
    round(avg(t.fare_amount), 2) as avg_fare,
    round(avg(t.trip_distance), 2) as avg_distance_miles,
    round(avg(t.tip_pct), 2) as avg_tip_pct,
    rank() over (order by count(*) desc) as trips_rank
from trips t
left join zones z on t.pickup_location_id = z.location_id
group by t.pickup_location_id, z.zone, z.borough, z.service_zone
order by total_trips desc
