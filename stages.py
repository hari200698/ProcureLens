"""Retryable Airflow stages. Each DAG run owns an isolated candidate warehouse."""
import argparse
import hashlib
import json
import os
import shutil
import subprocess
import time
from contextlib import closing
from pathlib import Path

import duckdb
from fixtures import make
from ingest import load
from report import publish

ROOT = Path(__file__).resolve().parent
STEPS = ("ingest", "validate_source", "build_models", "reconcile", "render", "publish")
EXPECTED = (1595923, 251734, 76349)


def sha(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def write(path, value):
    tmp = path.with_suffix(".pending")
    tmp.write_text(json.dumps(value, indent=2), encoding="utf8")
    tmp.replace(path)


class Candidate:
    def __init__(self, home, run_id, mode, source=None):
        if mode not in ("demo", "bpi", "local") or not run_id:
            raise ValueError("Provide an explicit run ID and supported mode")
        self.mode = mode
        self.home = Path(home).resolve()/mode
        self.folder = self.home/hashlib.sha256(run_id.encode()).hexdigest()[:24]
        self.folder.mkdir(parents=True, exist_ok=True)
        self.path = self.folder/"candidate.duckdb"
        self.source = Path(source) if source else self.folder/"fixture.xes"
        self.target = self.folder/"target"
        self.report = self.folder/"review.html"

    def db(self):
        return closing(duckdb.connect(str(self.path),read_only=True))

    def execute(self, stage):
        index = STEPS.index(stage)
        if index and not (self.folder/(STEPS[index-1]+".json")).exists():
            raise RuntimeError("Missing successful predecessor for "+stage)
        # Clearing a task invalidates every downstream approval from the old attempt.
        for step in STEPS[index:]:
            (self.folder/(step+".json")).unlink(missing_ok=True)
        start = time.monotonic()
        status = dict(stage=stage, mode=self.mode)
        try:
            status.update(getattr(self,stage)())
        except Exception as exc:
            write(self.folder/"failure.json",dict(status,error=type(exc).__name__))
            raise
        status["seconds"] = round(time.monotonic()-start,3)
        write(self.folder/(stage+".json"),status)
        print(json.dumps(status))

    def ingest(self):
        if self.mode=="demo":
            make(self.source)
        digest = sha(self.source)
        with closing(duckdb.connect(str(self.path))) as db:
            if db.execute("select count(*) from information_schema.tables where table_name='batches'").fetchone()[0]:
                if db.execute("select count(*) from batches where digest<>?",[digest]).fetchone()[0]:
                    raise ValueError("Changed input requires a new run ID")
            added = load(db,self.source)
            if db.execute("select digest from batches").fetchall()!=[(digest,)]:
                raise ValueError("Input changed during ingestion")
        return dict(added=added,sha256=digest)

    def validate_source(self):
        with self.db() as db:
            counts=db.execute("""select count(*),count(distinct case_id),count(distinct po_id)
                                 from raw_events""").fetchone()
            declared=db.execute("select sum(n) from batches").fetchone()[0]
            if not counts[0] or counts[0]!=declared:
                raise ValueError("Batch ledger mismatch")
            if self.mode=="bpi" and counts!=EXPECTED:
                raise ValueError("Unexpected BPI source counts")
            if db.execute("""select count(*) from raw_events where occurred_at is null
                             or nullif(trim(activity),'') is null or ordinal<1""").fetchone()[0]:
                raise ValueError("Invalid raw event")
        return dict(events=counts[0],items=counts[1],documents=counts[2])

    def dbt(self,*args):
        env = dict(os.environ,PROCURE_DB=self.path.as_posix(),DBT_SEND_ANONYMOUS_USAGE_STATS="false",
                   DBT_LOG_PATH=str(self.folder/"logs"))
        subprocess.run(["dbt",*args,"--profiles-dir",".","--target-path",str(self.target)],
                       cwd=ROOT,env=env,check=True)
        results=json.loads((self.target/"run_results.json").read_text())["results"]
        failures=[x["unique_id"] for x in results if x["status"] not in ("pass","success","no-op")]
        if failures:
            raise RuntimeError(failures)
        return results

    def build_models(self):
        results=self.dbt("build","--exclude","resource_type:test","--full-refresh")
        models=[x["unique_id"] for x in results if x["unique_id"].startswith("model.")]
        if len(models)<7:
            raise RuntimeError("Incomplete model selection")
        shutil.copyfile(self.target/"run_results.json",self.folder/"models-results.json")
        return dict(models=models)

    def reconcile(self):
        results=self.dbt("test")
        tests=[x for x in results if x["status"]=="pass"]
        if len(tests)<34:
            raise RuntimeError("Test coverage below baseline")
        with self.db() as db:
            n=db.execute("select count(*) from fct_order_items").fetchone()[0]
        if n!=json.loads((self.folder/"validate_source.json").read_text())["items"]:
            raise RuntimeError("Item conservation failed")
        return dict(passed=len(tests),warehouse_sha256=sha(self.path))

    def render(self):
        gate=json.loads((self.folder/"reconcile.json").read_text())
        if gate["warehouse_sha256"]!=sha(self.path):
            raise RuntimeError("Warehouse changed since validation")
        with self.db() as db:
            publish(db,self.report,{"demo":"Synthetic demonstration","local":"Local XES",
                                     "bpi":"BPI Challenge 2019"}[self.mode])
        return dict(html_sha256=sha(self.report))

    def publish(self):
        expected=json.loads((self.folder/"render.json").read_text())["html_sha256"]
        tmp=self.home/(self.folder.name+".tmp")
        shutil.copyfile(self.report,tmp)
        if sha(tmp)!=expected:
            tmp.unlink(missing_ok=True)
            raise RuntimeError("Report changed after render")
        tmp.replace(self.home/"latest.html")
        return dict(html_sha256=expected)


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("stage", choices=STEPS)
    args=parser.parse_args()
    Candidate(os.environ["PROCURE_STATE"],os.environ["PROCURE_RUN"],
              os.environ["PROCURE_MODE"],os.getenv("PROCURE_INPUT")).execute(args.stage)
