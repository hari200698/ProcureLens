"""Streaming adapter for the BPI 2019 XES log. No per-event DB round trips."""
import csv
import gzip
import hashlib
import tempfile
import zipfile
from contextlib import contextmanager
from datetime import datetime, timezone
from decimal import Decimal, ROUND_HALF_UP
from pathlib import Path

FIELDS = "event_id case_id po_id item_id vendor_id company_id category activity occurred_at ordinal arrived amount_cents".split()
DDL = "create table if not exists raw_events (" + ",".join(
    f"{key} {'bigint' if key in FIELDS[-3:] else 'varchar'}" for key in FIELDS
) + ", primary key(event_id))"


@contextmanager
def stream(path):
    with path.open("rb") as raw:
        magic = raw.read(4)
        raw.seek(0)
        if magic.startswith(b'PK'):
            with zipfile.ZipFile(raw) as archive:
                names = [n for n in archive.namelist() if n.lower().endswith(".xes")]
                if len(names) != 1:
                    raise ValueError("Expected exactly one XES member")
                with archive.open(names[0]) as fh:
                    yield fh
        elif magic.startswith(bytes([31, 139])):
            with gzip.GzipFile(fileobj=raw) as fh:
                yield fh
        else:
            yield raw


def attributes(element):
    return {node.get("key").casefold(): node.get("value") for node in element if node.get("key")}


def events(fh, batch, parser=None):
    if parser is None:
        from defusedxml import ElementTree as parser
    it = parser.iterparse(fh, events=("start", "end"))
    _, root = next(it)
    for action, trace in it:
        if action != "end" or trace.tag.split("}")[-1] != "trace":
            continue
        case = attributes(trace)
        key = case["concept:name"]
        meta = [case[k] for k in ("purchasing document", "item", "vendor", "company", "item category")]
        if not all([key, *meta]):
            raise ValueError(f"Missing case metadata for {key}")
        for seq, event in enumerate(trace.findall("{*}event"), 1):
            data = attributes(event)
            dt = datetime.fromisoformat(data["time:timestamp"])
            if dt.tzinfo is None:
                raise ValueError(f"Timezone missing in {key}")
            ts = dt.astimezone(timezone.utc).isoformat(timespec="microseconds")
            value = data.get("cumulative net worth (eur)")
            cents = None if value is None else int((Decimal(value)*100).to_integral_value(rounding=ROUND_HALF_UP))
            yield (f"{key}:{seq}", key, *meta, data["concept:name"], ts, seq, batch, cents)
        root.clear()


def load(db, path, sqlite=False, parser=None):
    path = Path(path)
    with path.open("rb") as fh:
        digest = hashlib.file_digest(fh, "sha256").hexdigest()
    db.execute(DDL)
    db.execute("create table if not exists batches (digest varchar primary key, arrived bigint unique, n bigint)")
    db.commit()
    db.execute("begin")
    try:
        if db.execute("select 1 from batches where digest=?", [digest]).fetchone():
            db.rollback()
            return 0
        batch = db.execute("select coalesce(max(arrived),0)+1 from batches").fetchone()[0]
        count = 0
        with tempfile.TemporaryDirectory() as tmp:
            csvpath = Path(tmp) / "batch.csv"
            with stream(path) as fh, csvpath.open("w", newline="", encoding="utf8") as out:
                writer = csv.writer(out)
                for row in events(fh, batch, parser):
                    writer.writerow(row)
                    count += 1
            if not count:
                raise ValueError("Empty XES input")
            if sqlite:
                with csvpath.open(encoding="utf8", newline="") as src:
                    db.executemany("insert into raw_events values (" + ",".join("?" for _ in FIELDS) + ")",
                                   ([x if x else None for x in row] for row in csv.reader(src)))
            else:
                location = csvpath.as_posix().replace("'", "''")
                db.execute(f"COPY raw_events FROM '{location}' (FORMAT CSV, HEADER false)")
        db.execute("insert into batches values (?,?,?)", [digest, batch, count])
        db.commit()
        return count
    except BaseException:
        db.rollback()
        raise
