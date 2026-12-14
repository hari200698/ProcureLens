-- Every flagged case must have a supporting event and vice versa.
with events as (
    select case_id, max(invoice_trigger) as inv, max(clearance_trigger) as clr
    from {{ ref('int_event_controls') }} group by case_id
)
select e.case_id from events e join {{ ref('fct_order_items') }} i on i.case_id=e.case_id
where e.inv<>i.premature_invoice or e.clr<>i.unsupported_clearance
