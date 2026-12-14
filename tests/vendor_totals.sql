select 1 as broken
where (select sum(items) from {{ ref('mart_vendor_review') }}) <> (select count(*) from {{ ref('fct_order_items') }})
   or (select sum(review_items) from {{ ref('mart_vendor_review') }}) <> (select count(distinct case_id) from {{ ref('mart_exceptions') }})
