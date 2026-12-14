select case_id from {{ ref('stg_events') }}
group by case_id
having count(distinct company_id)>1 or count(distinct vendor_id)>1
    or count(distinct category)>1 or count(distinct po_id)>1 or count(distinct item_id)>1
