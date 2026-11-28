-- Downstream revenue/tip aggregates must not ingest missing/nonfinite money.
select trip_id
from {{ ref('stg_yellow_trips') }}
where total_amount is null or not isfinite(total_amount)
   or tip_amount is null or not isfinite(tip_amount)
