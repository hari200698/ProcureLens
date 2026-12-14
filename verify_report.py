"""Offline checks against the actual distributable HTML, including long case histories."""
import json
from pathlib import Path

def payload(path):
    return json.JSONDecoder().raw_decode(path.read_text(encoding="utf8").split("const d=",1)[1])[0]

def check(path):
    data = payload(path)
    assert sum(row["items"] for row in data["counts"]) == data["totals"]["items"]
    for case in data["examples"]:
        rows = data["history"][case["case_id"]]
        assert len(rows)==case["event_count"]
        assert all(len(row)==8 for row in rows)
        assert rows[-1][3:5]==[case["received_cents"],case["invoiced_cents"]]
        if case["reason"]=="premature_invoice":
            assert any(row[5] for row in rows)
        if case["reason"]=="unsupported_clearance":
            assert any(row[6] for row in rows)
    return data

if __name__=="__main__":
    root=Path(__file__).parent
    real=check(root/"ProcureLens-Review.html")
    assert len(real["history"]["2000000016_00001"])==250
    assert real["totals"]==dict(items=251734,events=1595923,matched=176170,flagged=47506)
    demo=check(root/"Demo.html")
    assert demo["totals"]["items"]==16
    print("Published dashboard payloads agree with both source profiles and sampled histories.")
