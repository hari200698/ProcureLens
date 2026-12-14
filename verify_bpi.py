"""Compare the full archive with a two-batch load and an idempotent replay."""
import json
import os
import subprocess
import tempfile
from contextlib import closing
from pathlib import Path
import duckdb

ROOT = Path(__file__).resolve().parent
TABLES = ['fct_order_items','mart_exceptions','mart_vendor_review']

def main():
    source = ROOT/'state/bpi/procure.duckdb'
    if not source.exists():
        raise RuntimeError('First run python run.py bpi --docs')
    with tempfile.TemporaryDirectory(dir=ROOT/'state') as tmp:
        dest = Path(tmp)/'incremental.duckdb'
        def connect():
            db=duckdb.connect(str(dest))
            db.execute("attach '"+source.as_posix().replace("'","''")+"' as baseline (read_only)")
            return closing(db)
        def build():
            subprocess.run(['dbt','build','--profiles-dir','.','--target-path',str(Path(tmp)/'target')],
                           cwd=ROOT,check=True,env=dict(os.environ,PROCURE_DB=dest.as_posix(),
                                                      DBT_SEND_ANONYMOUS_USAGE_STATS='false'))
        with connect() as db:
            db.execute("""create table raw_events as select * from baseline.main.raw_events
                          where ordinal<>2 or hash(case_id)%5<>0""")
        build()
        with connect() as db:
            late=db.execute("""insert into raw_events select * replace (2 as arrived)
                               from baseline.main.raw_events where ordinal=2 and hash(case_id)%5=0""").fetchone()[0]
        summary={'delayed_events':late}
        assert late>0
        for phase in ['incremental','replay']:
            build()
            with connect() as db:
                summary[phase]={}
                for table in TABLES:
                    fields='* exclude(last_batch)' if table=='fct_order_items' else '*'
                    a=f'select {fields} from main.{table}'
                    b=f'select {fields} from baseline.main.{table}'
                    n=db.execute(f'select count(*) from (({a} except all {b}) union all ({b} except all {a})) diff').fetchone()[0]
                    summary[phase][table]=n
                    if n:
                        raise AssertionError(summary)
        print(summary)
        (ROOT/'docs/bpi-parity.json').write_text(json.dumps(summary,indent=2))

if __name__=='__main__':
    main()
