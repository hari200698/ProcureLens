select category, activity, count(*) as events, count(amount_cents) as valued_events,
       min(amount_cents) as min_value, max(amount_cents) as max_value,
       count(distinct case_id) as items
from {{ ref('stg_events') }}
group by category, activity
order by category, events desc
