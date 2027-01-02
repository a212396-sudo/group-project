with d as (
    select interaction_date as date_day from silver.interactions
    union
    select received_date from silver.openfda_events
)
select date_day,
       extract(year from date_day)::int as year,
       extract(month from date_day)::int as month
from d
