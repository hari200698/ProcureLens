select company_id, vendor_id from {{ ref('mart_vendor_review') }}
group by company_id,vendor_id having count(*)<>1 or sum(review_items)>sum(items)
