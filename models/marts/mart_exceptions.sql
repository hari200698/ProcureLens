-- An item can have multiple independent findings; never sum money across these rows.
select case_id, balance_status as reason from {{ ref('fct_order_items') }}
where balance_status not in ('matched','out_of_scope','partial','awaiting_invoice','awaiting_goods')
union all
select case_id, 'premature_invoice' from {{ ref('fct_order_items') }} where premature_invoice=1
union all
select case_id, 'unsupported_clearance' from {{ ref('fct_order_items') }} where unsupported_clearance=1
