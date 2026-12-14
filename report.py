"""Static, offline review dashboard. Only selected examples leave the warehouse."""
import json
from pathlib import Path


def records(db, sql):
    cur = db.execute(sql)
    keys = [col[0] for col in cur.description]
    return [dict(zip(keys, row)) for row in cur.fetchall()]


def publish(db, destination, label):
    data = dict(
        label=label,
        counts=records(db, """select balance_status as status, count(*) as items
            from fct_order_items group by balance_status order by items desc, status"""),
        totals=records(db, """select count(*) as items, sum(event_count) as events,
            sum(case when balance_status='matched' then 1 else 0 end) as matched,
            (select count(distinct case_id) from mart_exceptions) as flagged from fct_order_items""")[0],
        vendors=records(db, "select * from mart_vendor_review order by review_items desc, company_id, vendor_id limit 100"),
        examples=records(db, """with ranked as (
            select f.case_id, f.reason, row_number() over(partition by f.reason
                order by case when b.balance_status='matched' then 0 else 1 end, f.case_id) as rn
            from mart_exceptions f join fct_order_items b on b.case_id=f.case_id
        )
        select r.reason, i.case_id, i.vendor_id, i.policy, i.balance_status, i.ordered_cents,
               i.received_cents, i.invoiced_cents, i.event_count
        from ranked r join fct_order_items i on r.case_id=i.case_id where rn<=10 order by case when i.balance_status='matched' then 0 else 1 end, r.reason, r.case_id"""),
        history={}
    )
    cases = sorted({row['case_id'] for row in data['examples']})
    if cases:
        marks = ','.join('?' for _ in cases)
        query = f"""select case_id, occurred_at, activity, amount_cents, received_to_date, invoiced_to_date, invoice_trigger, clearance_trigger, simultaneous_events from (
            select *, row_number() over(partition by case_id order by occurred_at,ordinal) as seq
            from int_event_controls where case_id in ({marks})
        ) picked order by case_id,seq"""
        for case,*values in db.execute(query,cases).fetchall():
            data['history'].setdefault(case,[]).append(values)
    for item in data['examples']:
        timeline = data['history'][item['case_id']]
        if len(timeline) != item['event_count']:
            raise ValueError("Incomplete event history")
        trigger = {"premature_invoice":5,"unsupported_clearance":6}.get(item["reason"])
        if trigger and not any(row[trigger] for row in timeline):
            raise ValueError("Missing evidence for timing flag")
    page = Path(__file__).with_name('dashboard.html').read_text(encoding='utf8')
    payload = json.dumps(data,allow_nan=False).replace('<',r'\u003c')
    temp = destination.with_suffix('.tmp')
    temp.write_text(page.replace('/*DATA*/null', payload), encoding='utf8')
    temp.replace(destination)
