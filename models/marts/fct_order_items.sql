-- The current balance and historical controls answer different questions.
with flags as (
    select *,
        invoiced_cents - ordered_cents as invoice_variance_cents,
        case when policy in ('gr_first','invoice_first')
             then invoiced_cents - received_cents end as receipt_variance_cents
    from {{ ref('int_item_balances') }}
)
select *,
    case
        when policy='unknown' or creations <> 1 or invalid_value=1 then 'insufficient_data'
        when needs_review=1 then 'review_changes'
        when policy='consignment' then 'out_of_scope'
        when invoiced_cents < 0 or received_cents < 0 then 'negative_balance'
        when invoices=0 or (invoiced_cents=0 and ordered_cents>0) then 'awaiting_invoice'
        when invoice_variance_cents > {{ var('tolerance_cents') }} then 'over_invoiced'
        when policy <> 'two_way' and receipts=0 then 'awaiting_goods'
        when abs(receipt_variance_cents) > {{ var('tolerance_cents') }} then 'receipt_gap'
        when invoice_variance_cents < -{{ var('tolerance_cents') }} then 'partial'
        else 'matched'
    end as balance_status
from flags
