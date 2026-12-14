-- Why a present-day balance alone is insufficient.
-- Execute against the built DuckDB warehouse. Counts overlap.
select count(*) as matched_with_timing_signal,
       countif(ordered_cents = 0) as zero_value,
       countif(invoices > 1) as multiple_invoice_receipts,
       countif(premature_invoice = 1) as premature_invoice,
       countif(unsupported_clearance = 1) as unsupported_clearance
from fct_order_items
where balance_status = 'matched'
  and (premature_invoice = 1 or unsupported_clearance = 1);

select occurred_at, ordinal, activity, amount_cents,
       received_to_date, invoiced_to_date, invoice_trigger, clearance_trigger
from int_event_controls
where case_id = '4507001628_00010'
order by occurred_at, ordinal;
