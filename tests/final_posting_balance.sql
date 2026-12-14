with last_event as (
    select case_id, received_to_date, invoiced_to_date,
           row_number() over(partition by case_id order by occurred_at desc,ordinal desc) as seq
    from {{ ref('int_event_controls') }}
)
select e.case_id from last_event e join {{ ref('fct_order_items') }} i on e.case_id=i.case_id
where seq=1 and (i.received_cents<>e.received_to_date or i.invoiced_cents<>e.invoiced_to_date)
