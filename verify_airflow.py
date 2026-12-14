"""Verify the latest successful local Airflow run against native dbt output."""
import argparse
import hashlib
import json
import re
from pathlib import Path
from verify_report import check

ROOT = Path(__file__).resolve().parent
STAGES = ["ingest","validate_source","build_models","reconcile","render","publish"]


def require(condition, message):
    if not condition:
        raise ValueError(message)


def digest(path):
    with path.open("rb") as file:
        return hashlib.file_digest(file,"sha256").hexdigest()


def verify(mode):
    folder = ROOT/"state"/("airflow-local" if mode=="demo" else "airflow-real")
    log = (folder/"airflow-test.log").read_text(encoding="utf8",errors="replace")
    ends = [line for line in log.splitlines() if "DagRun Finished: dag_id=procurelens_reconciliation," in line]
    require(ends and "state=success" in ends[-1],"No successful DAG completion")
    run_id = re.search(r"run_id=([^,]+)",ends[-1])[1]
    run = folder/mode/hashlib.sha256(run_id.encode()).hexdigest()[:24]
    receipts = {}
    for name in STAGES:
        receipt = json.loads((run/(name+".json")).read_text())
        require(receipt["stage"]==name and receipt["mode"]==mode,"Wrong receipt")
        receipts[name] = receipt
    results = json.loads((run/"target/run_results.json").read_text())
    tests = results["results"]
    require(len(tests)==receipts["reconcile"]["passed"]==34,"Expected 34 tests")
    require(all(x["status"]=="pass" for x in tests),"Nonpassing test")
    require(len(receipts["build_models"]["models"])==7,"Model count changed")
    require(digest(run/"candidate.duckdb")==receipts["reconcile"]["warehouse_sha256"],"Changed warehouse")
    latest = folder/mode/"latest.html"
    require(digest(latest)==digest(run/"review.html")==receipts["publish"]["html_sha256"]==
            receipts["render"]["html_sha256"],"Report hash mismatch")
    reference = ROOT/("Demo.html" if mode=="demo" else "ProcureLens-Review.html")
    data = check(latest)
    require(data==check(reference),"Published payload differs from native dbt output")
    if mode=="bpi":
        source = json.loads((ROOT/"docs/bpi-profile.json").read_text())["source"][0]
        require(receipts["ingest"]["sha256"]==source["digest"],"Archive hash mismatch")
    return dict(mode=mode,run_id=run_id,run_seconds=float(re.search(r"run_duration=([0-9.]+)",ends[-1])[1]),
                dag_state="success", dbt_version=results["metadata"]["dbt_version"],
                totals=data["totals"], payload_matches_native=True, receipts=receipts)


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("mode",choices=["demo","bpi"])
    mode=parser.parse_args().mode
    report=verify(mode)
    (ROOT/"docs"/("airflow-"+mode+".json")).write_text(json.dumps(report,indent=2))
    print(report["totals"],report["run_seconds"],"seconds. All checks passed.")
