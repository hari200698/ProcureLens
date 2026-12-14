select
    event_id, case_id, po_id, item_id, vendor_id, company_id,
    category, activity, occurred_at, ordinal, arrived, amount_cents,
    case
        when lower(category) like '%consign%' then 'consignment'
        when lower(category) like '2-way%' then 'two_way'
        when lower(category) like '3-way%after%' then 'gr_first'
        when lower(category) like '3-way%before%' then 'invoice_first'
        else 'unknown'
    end as policy,
    case activity
        when 'Create Purchase Order Item' then 'create'
        when 'Record Goods Receipt' then 'gr'
        when 'Cancel Goods Receipt' then 'gr_cancel'
        when 'Record Invoice Receipt' then 'ir'
        when 'Cancel Invoice Receipt' then 'ir_cancel'
        when 'Clear Invoice' then 'clearing'
        when 'Change Price' then 'amendment'
        when 'Change Quantity' then 'amendment'
        when 'Delete Purchase Order Item' then 'deletion'
        when 'Record Subsequent Invoice' then 'amendment'
        when 'Cancel Subsequent Invoice' then 'amendment'
        when 'Vendor creates debit memo' then 'amendment'
        when 'Change Currency' then 'amendment'
        when 'Reactivate Purchase Order Item' then 'amendment'
        when 'UNKNOWN' then 'amendment'
        else 'other'
    end as kind
from {{ source('landing', 'raw_events') }}
