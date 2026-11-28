select * from {{ ref('trip_quality') }} where rejection_reason is not null
