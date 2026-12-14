select case_id from {{ ref('fct_order_items') }}
where (premature_invoice=1 and policy<>'gr_first')
   or (unsupported_clearance=1 and policy not in ('gr_first','invoice_first'))
