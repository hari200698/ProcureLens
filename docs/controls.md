# Controls and operations

## Decisions

The source contains anonymized values. No cash settlement or real euro amount can be inferred. Timestamps are UTC, with source ordinal breaking ties. Each order item accumulates goods and invoice amounts separately. Cancellations subtract absolute values and clearings have no posting impact.

| Policy | Balance test | Timing |
|---|---|---|
| gr_first | Order, goods and invoices | Flag invoices exceeding observed receipts at posting |
| invoice_first | Order, goods and invoices | Early invoice allowed |
| two_way | Order and invoices | No goods required |
| consignment | Excluded | Separate invoice process |

Both three-way policies flag clearance with no positive goods balance or inadequate cumulative receipts. A valid partial clearing can trigger review because a clearing-to-invoice key is unavailable. A finding is not proof of wrongdoing. Unmapped activities remain on the timeline with zero movement. Review credit memo semantics before using new data.

Invalid values and incomplete creation histories take priority. Price, quantity and deletion changes need manual review. A negative net position is flagged before evaluating open invoices. Over-invoicing precedes missing goods and receipt gaps. Shortfalls beyond the two-minor-unit tolerance are partial. Rounding is half up before addition. The tolerance is an assumption to calibrate with the data owner.

Matched and flagged counts can overlap. Open includes partial, awaiting goods and awaiting invoice. Excess sums positive differences for over-invoiced items. Never sum amounts after joining findings. The dashboard samples ten cases per reason, complete case histories and 100 vendor pairs. Headline counts cover every case.

## Recovery

Keep input immutable during extraction. Trusted archives only. A digest ledger and primary key prevent duplicate replay. A changed export with overlapping IDs fails and rolls back. New XES batches must contain disjoint complete traces. For extensions of existing cases, the upstream process must preserve stable ordinals and supply a new batch ID as in integration.py. An XES fragment with restarted numbering is unsafe.

The incremental balance model selects changed cases by arrival batch and recomputes their entire history in business time. Other tables rebuild. Use --full-refresh after rule changes. This does not reset landing tables. For replaced source snapshots archive the old state folder and start clean.

One writer at a time. Confirm no active process before removing a stale state/writer.lock. After a failure inspect logs/dbt.log and target/run_results.json, fix the issue and run a full refresh. The prior report stays intact until a successful build and atomic replacement. Working database tables can be partially refreshed. Treat report examples as sensitive when using private input.

Airflow uses separate per-run candidate databases. See [Airflow deployment and recovery](airflow.md).
