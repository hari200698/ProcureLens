"""Export aggregate evidence without redistributing the warehouse."""
import json
from pathlib import Path
from contextlib import closing
import duckdb

def evidence():
    queries = {
        'source': 'select digest, n as events from batches',
        'scope': 'select count(distinct po_id) as documents,count(*) as items,count(distinct vendor_id) as vendors,count(distinct company_id) as companies,sum(event_count) as events from fct_order_items',
        'policies': 'select policy,count(*) as items from fct_order_items group by 1 order by 2 desc',
        'balances': 'select balance_status,count(*) as items from fct_order_items group by 1 order by 2 desc',
        'findings': 'select reason,count(*) as items from mart_exceptions group by 1 order by 2 desc',
        'controls': """select count(*) as flagged, countif(balance_status='matched') as matched_with_flags
                       from fct_order_items where case_id in (select case_id from mart_exceptions)""",
        'profile': 'select activity,count(*) as events,count(amount_cents) as valued,countif(amount_cents<0) as negative from stg_events group by 1 order by 2 desc'
    }
    data = {}
    with closing(duckdb.connect('state/bpi/procure.duckdb', read_only=True)) as db:
        for key,sql in queries.items():
            result=db.execute(sql)
            names=[d[0] for d in result.description]
            data[key]=[dict(zip(names,row)) for row in result.fetchall()]
    Path('docs/bpi-profile.json').write_text(json.dumps(data,indent=2))
    print(data['scope'],data['controls'],data['balances'])

if __name__=='__main__':
    evidence()
