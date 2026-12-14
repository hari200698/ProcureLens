-- Aggregate postings independently; joining receipt rows to invoices creates fanout.
select *,
    case when kind = 'gr' then amount_cents
         when kind = 'gr_cancel' then -abs(amount_cents) else 0 end as gr_delta,
    case when kind = 'ir' then amount_cents
         when kind = 'ir_cancel' then -abs(amount_cents) else 0 end as ir_delta,
    case when kind in ('create','gr','ir','gr_cancel','ir_cancel')
           and (amount_cents is null or (amount_cents < 0 and kind in ('create','gr','ir')))
         then 1 else 0 end as invalid_value
from {{ ref('stg_events') }}
