{{ config(materialized='view') }}
-- Events with identical timestamps follow original trace order.
with running as (
    select *,
        sum(gr_delta) over w as received_to_date,
        sum(ir_delta) over w as invoiced_to_date,
        count(*) over(partition by case_id, occurred_at) as simultaneous_events
    from {{ ref('int_postings') }}
    window w as (partition by case_id order by occurred_at, ordinal rows unbounded preceding)
)
select *,
    case when kind='ir' and policy='gr_first'
             and invoiced_to_date > received_to_date + {{ var('tolerance_cents') }}
         then 1 else 0 end as invoice_trigger,
    case when kind='clearing' and policy in ('gr_first','invoice_first')
             and (received_to_date <= 0 or invoiced_to_date > received_to_date + {{ var('tolerance_cents') }})
         then 1 else 0 end as clearance_trigger
from running
