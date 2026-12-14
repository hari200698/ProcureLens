"""Single writer per dataset. Published HTML changes only after a successful dbt build."""
import argparse
import os
from pathlib import Path
import subprocess
import sys
import shutil
import urllib.request
from contextlib import closing

from fixtures import make
from ingest import load
from report import publish

ROOT = Path(__file__).resolve().parent
URL = "https://data.4tu.nl/file/35ed7122-966a-484e-a0e1-749b64e3366d/864493d1-3a58-47f6-ad6f-27f95f995828"


def download(dest):
    if dest.exists():
        return
    temp = dest.with_suffix(".part")
    with urllib.request.urlopen(URL, timeout=120) as response, temp.open("wb") as out:
        shutil.copyfileobj(response, out)
    temp.replace(dest)


def pipeline(mode, path=None, full=False, docs=False, slot=None):
    if not shutil.which('dbt'):
        raise SystemExit('dbt Core is required. Activate the environment and install requirements.txt.')
    import duckdb
    state = ROOT/'state'/(slot or mode)
    state.mkdir(parents=True, exist_ok=True)
    dbfile = state/'procure.duckdb'
    env = dict(os.environ, PROCURE_DB=dbfile.as_posix(), DBT_SEND_ANONYMOUS_USAGE_STATS='false')
    lock = ROOT/'state'/'writer.lock'
    with lock.open('x') as marker:
        marker.write(str(os.getpid()))
    try:
        if mode == 'demo':
            path = state/'sample.xes'
            make(path)
        elif mode == 'bpi':
            path = state/'BPI2019.xes'
            download(path)
        with closing(duckdb.connect(str(dbfile))) as db:
            new = load(db, path)
            counts = db.execute("select count(*), count(distinct case_id), count(distinct po_id) from raw_events").fetchone()
            print(f'Added {new} rows. Events / items / documents: {counts}',flush=True)
            if mode=='bpi' and counts != (1595923,251734,76349):
                raise ValueError("Unexpected source cardinality. Inspect the input before publication.")
        def dbt(*args):
            subprocess.run(['dbt',*args,'--profiles-dir','.'],cwd=ROOT,env=env,check=True)
        dbt('build', *(['--full-refresh'] if full else []))
        if docs:
            dbt('docs','generate')
        with closing(duckdb.connect(str(dbfile),read_only=True)) as db:
            label = {'demo':'Synthetic demonstration','bpi':'BPI Challenge 2019 · B. van Dongen','local':'Local XES file'}[mode]
            publish(db,state/'review.html',label)
        print(state/'review.html')
    finally:
        lock.unlink()


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('mode',choices=['demo','bpi','local'])
    parser.add_argument('--file',type=Path)
    parser.add_argument('--full-refresh',action='store_true')
    parser.add_argument('--docs',action='store_true')
    args=parser.parse_args()
    if args.mode=='local' and not args.file:
        parser.error('local requires --file')
    pipeline(args.mode,args.file,args.full_refresh,args.docs)
