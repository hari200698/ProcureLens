"""Repeat fixtures under distinct identifiers. This measures SQLite only, not the BPI log."""
import argparse
import json
import sqlite3
import tempfile
import time
from pathlib import Path
from check import build
from fixtures import make
from ingest import load


def benchmark(copies):
    with tempfile.TemporaryDirectory() as tmp:
        path=Path(tmp)/'seed.xes'
        make(path)
        db=sqlite3.connect(str(Path(tmp)/'load.db'))
        load(db,path,sqlite=True)
        db.execute('create temp table seed as select * from raw_events')
        db.execute('create temp table ids (prefix text)')
        db.executemany('insert into ids values (?)', [(str(i)+'-',) for i in range(1,copies)])
        db.execute("""insert into raw_events select prefix||event_id,prefix||case_id,prefix||po_id,
            item_id,vendor_id,company_id,category,activity,occurred_at,ordinal,arrived,amount_cents
            from ids cross join seed""")
        db.commit()
        start=time.perf_counter()
        build(db)
        elapsed=time.perf_counter()-start
        count=db.execute("select count(*),sum(event_count),sum(case when balance_status='matched' then 1 else 0 end) from fct_order_items").fetchone()
        flagged=db.execute('select count(distinct case_id) from mart_exceptions').fetchone()[0]
        assert count==(16*copies,52*copies,7*copies) and flagged==8*copies
        print(json.dumps(dict(engine='SQLite '+sqlite3.sqlite_version, source='repeated synthetic fixture',
                              events=count[1],items=count[0], matched=count[2],review_items=flagged,
                              build_and_sql_checks_seconds=round(elapsed,3)),indent=2))
        db.close()


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--copies',type=int,default=2000)
    benchmark(parser.parse_args().copies)
