-- depends_on: {{ ref('int_postings') }}
{{ config(materialized='incremental', unique_key='case_id', incremental_strategy='delete+insert', on_schema_change='fail') }}
-- Arrival sequence, never business time. Re-read ALL events for each touched item.
with history as (
    select * from {{ ref('int_event_controls') }}
    {% if is_incremental() %}
    where case_id in (
        select case_id from {{ ref('int_postings') }}
        where arrived > (select coalesce(max(last_batch), 0) from {{ this }})
    )
    {% endif %}
)
select case_id, min(po_id) as po_id, min(item_id) as item_id,
    min(company_id) as company_id, min(vendor_id) as vendor_id, min(policy) as policy,
    min(occurred_at) as first_seen, max(occurred_at) as last_seen,
    max(arrived) as last_batch, count(*) as event_count,
    sum(case when kind='create' then 1 else 0 end) as creations,
    max(case when kind='create' then amount_cents end) as ordered_cents,
    sum(gr_delta) as received_cents, sum(ir_delta) as invoiced_cents,
    sum(case when kind='ir' then 1 else 0 end) as invoices,
    sum(case when kind='gr' then 1 else 0 end) as receipts,
    sum(case when kind in ('ir_cancel','gr_cancel') then 1 else 0 end) as reversals,
    sum(case when kind='clearing' then 1 else 0 end) as clearings,
    max(case when kind in ('amendment','deletion') then 1 else 0 end) as needs_review,
    max(invalid_value) as invalid_value,
    max(invoice_trigger) as premature_invoice,
    max(clearance_trigger) as unsupported_clearance
from history
group by case_id
