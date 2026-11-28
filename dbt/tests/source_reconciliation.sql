select b.n as bronze_rows,s.n as accepted_rows,r.n as rejected_rows
from (select count(*) n from {{ source('bronze','yellow_trips') }}) b,
     (select count(*) n from {{ ref('stg_yellow_trips') }}) s,
     (select count(*) n from {{ ref('rejected_trips') }}) r
where b.n != s.n+r.n
