"""Run only on an installed dbt environment. A missing dbt executable is a failure."""
import tempfile
from contextlib import closing
from pathlib import Path

import duckdb
import run
from fixtures import make


def integration():
    with tempfile.TemporaryDirectory(dir=run.ROOT/'state') as tmp:
        base = Path(tmp)
        path = base/'segment.xes'
        make(path, [(1,'P100 I100 C100')], 20)
        def execute(full=False):
            run.pipeline('local',path,full,slot=base.name)
            with closing(duckdb.connect(str(base/'procure.duckdb'),read_only=True)) as db:
                return tuple(db.execute('select * from '+table+' order by all').fetchall()
                             for table in ['fct_order_items','mart_vendor_review','mart_exceptions'])
        before = execute()
        assert before[2] == [('L020','unsupported_clearance')]
        with closing(duckdb.connect(str(base/'procure.duckdb'))) as db:
            # A day-four delivery arrives after the first load. Preserve the historical violation.
            db.execute("""insert into raw_events
                select 'L020:4',case_id,po_id,item_id,vendor_id,company_id,category,
                       'Record Goods Receipt','2018-02-04T07:00:00.000000+00:00',4,2,10000
                from raw_events where event_id='L020:1'""")
            db.execute("insert into batches values ('integration-late-event',2,1)")
        after=execute()
        assert after[0][0][-1]=='matched' and after[2]==before[2]
        assert after==execute()==execute(full=True), 'Replay or full refresh changed results'
        print('Incremental, replay and full-refresh results agree.')


if __name__=='__main__':
    (run.ROOT/'state').mkdir(exist_ok=True)
    integration()
