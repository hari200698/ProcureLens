select case_id from (
    select case_id, count(*) as n from {{ source('landing','raw_events') }} group by case_id
    union all
    select case_id, -event_count from {{ ref('fct_order_items') }}
) movements group by case_id having sum(n) <> 0
