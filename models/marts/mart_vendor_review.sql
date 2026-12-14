with flagged as (
    select distinct case_id from {{ ref('mart_exceptions') }}
)
select i.company_id, i.vendor_id, count(*) as items,
    sum(case when i.balance_status='matched' then 1 else 0 end) as matched,
    count(f.case_id) as review_items,
    sum(case when i.balance_status in ('partial','awaiting_goods','awaiting_invoice') then 1 else 0 end) as open_items,
    sum(case when i.balance_status='over_invoiced' then i.invoice_variance_cents else 0 end) as excess_cents
from {{ ref('fct_order_items') }} i
left join flagged f on i.case_id=f.case_id
group by i.company_id, i.vendor_id
