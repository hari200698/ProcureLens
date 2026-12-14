"""Supplemental demonstration only. Never writes to the dbt warehouse or published report."""
import sqlite3
import tempfile
from pathlib import Path
from check import build
from fixtures import make
from ingest import load
from report import publish

if __name__ == '__main__':
    with tempfile.TemporaryDirectory() as folder:
        path = Path(folder)/'demo.xes'
        make(path)
        db=sqlite3.connect(':memory:')
        load(db,path,sqlite=True)
        build(db)
        publish(db,Path('Demo.html'),'Synthetic fixture · SQLite SQL check')
        print(db.execute("select balance_status,count(*) from fct_order_items group by 1").fetchall())
        db.close()
