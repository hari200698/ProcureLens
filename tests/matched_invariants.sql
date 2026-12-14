select case_id from {{ ref('fct_order_items') }}
where balance_status='matched' and (
    policy not in ('two_way','gr_first','invoice_first')
    or abs(invoice_variance_cents) > {{ var('tolerance_cents') }}
    or invoices=0 or invalid_value=1 or needs_review=1
    or (policy<>'two_way' and (receipts=0 or abs(receipt_variance_cents) > {{ var('tolerance_cents') }}))
)
