-- Independent totals from source activities catch dropped reversals and join inflation.
select case_id from (
    select case_id,
        case activity when 'Record Invoice Receipt' then amount_cents
          when 'Cancel Invoice Receipt' then -abs(amount_cents) else 0 end as ir,
        case activity when 'Record Goods Receipt' then amount_cents
          when 'Cancel Goods Receipt' then -abs(amount_cents) else 0 end as gr
    from {{ source('landing','raw_events') }}
    union all
    select case_id, -invoiced_cents, -received_cents from {{ ref('fct_order_items') }}
) t group by case_id having sum(ir)<>0 or sum(gr)<>0
