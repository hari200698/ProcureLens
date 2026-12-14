-- dbt compile --select review_history
select e.case_id, e.po_id, e.item_id, e.activity, e.occurred_at, e.ordinal,
       e.amount_cents, e.gr_delta, e.ir_delta, i.balance_status
from {{ ref('int_postings') }} e
join {{ ref('fct_order_items') }} i on i.case_id=e.case_id
where exists (select 1 from {{ ref('mart_exceptions') }} f where e.case_id=f.case_id)
order by e.case_id, e.occurred_at, e.ordinal
