"""Benchmark native dbt on repeated synthetic order histories, in an isolated DuckDB."""
import json
import os
import subprocess
import tempfile
import time
from pathlib import Path
from contextlib import closing
import duckdb
from fixtures import make
from ingest import load

root = Path(__file__).resolve().parent

def main():
    (root/'state').mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory(dir=root/'state') as folder:
        base = Path(folder)
        path = base/'bench.duckdb'
        make(base/'seed.xes')
        with closing(duckdb.connect(str(path))) as db:
            load(db,base/'seed.xes')
            db.execute("""insert into raw_events
                select i||'-'||event_id,i||'-'||case_id,i||'-'||po_id,item_id,vendor_id,company_id,
                       category,activity,occurred_at,ordinal,arrived,amount_cents
                from raw_events cross join range(1,20000) as copies(i)""")
        env = dict(os.environ, PROCURE_DB=path.as_posix(),DBT_SEND_ANONYMOUS_USAGE_STATS='false')
        start = time.perf_counter()
        subprocess.run(['dbt','build','--profiles-dir','.','--target-path',str(base/'target')],
                       env=env,cwd=root,check=True)
        elapsed = time.perf_counter()-start
        result=json.loads((base/'target/run_results.json').read_text())
        with closing(duckdb.connect(str(path),read_only=True)) as db:
            row=db.execute("""select sum(event_count), count(*), countif(balance_status='matched'),
                (select count(distinct case_id) from mart_exceptions) from fct_order_items""").fetchone()
            assert row==(1040000,320000,140000,160000),row
        evidence=dict(source='Repeated synthetic cases, 20000 copies',dbt=result['metadata']['dbt_version'],
                      duckdb=duckdb.__version__,events=row[0],items=row[1],matched=row[2],flagged=row[3],
                      tests_passed=sum(x['status']=='pass' for x in result['results']),
                      dbt_build_wall_seconds=round(elapsed,2))
        print(evidence)
        (root/'native_stress.json').write_text(json.dumps(evidence,indent=2))

if __name__=='__main__':
    main()
