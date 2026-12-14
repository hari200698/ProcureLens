"""Fast executable specifications. Uses the real model queries, not a second ledger implementation."""
import gzip
import zipfile
import sqlite3
import tempfile
import unittest
from pathlib import Path
from jinja2 import Environment, StrictUndefined
from fixtures import make, CASES
from ingest import load

ROOT = Path(__file__).parent
ORDER = ['stg_events','int_postings','int_event_controls','int_item_balances','fct_order_items','mart_exceptions','mart_vendor_review']
SQL = {p.stem:p for p in (ROOT/'models').rglob('*.sql')}
TESTS = sorted((ROOT/'tests').glob('*.sql'))


def render(path, incremental=False):
    template = Environment(undefined=StrictUndefined).from_string(path.read_text())
    return template.render(ref=lambda name:name, source=lambda schema,name:name, config=lambda **kw:"",
                           is_incremental=lambda:incremental, this='int_item_balances', var=lambda name:2)


def build(db, incremental=False):
    for name in ORDER:
        if incremental and name=='int_item_balances':
            db.execute("create temp table delta as " + render(SQL[name], True))
            db.execute("delete from int_item_balances where case_id in (select case_id from delta)")
            db.execute("insert into int_item_balances select * from delta")
            db.execute("drop table delta")
        else:
            db.execute(f"drop table if exists {name}")
            db.execute(f"create table {name} as " + render(SQL[name]))
    for test in TESTS:
        failures = db.execute(render(test)).fetchmany(3)
        if failures:
            raise AssertionError((test.name, failures))
    db.commit()


class Ledger(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.path = Path(tmp.name)/"sample.xes"
        make(self.path)
        self.db = sqlite3.connect(":memory:")
        self.addCleanup(self.db.close)
        self.n = load(self.db, self.path, sqlite=True)
        build(self.db)

    def rows(self, sql):
        return self.db.execute(sql).fetchall()

    def test_all_balances(self):
        actual = self.rows("select balance_status from fct_order_items order by case_id")
        expected = ("matched matched partial out_of_scope matched over_invoiced awaiting_goods matched "
                    "receipt_gap awaiting_invoice review_changes insufficient_data matched negative_balance matched matched")
        self.assertEqual([x[0] for x in actual], expected.split())

    def test_history_survives_matching(self):
        self.assertEqual(self.rows("select case_id from fct_order_items where unsupported_clearance=1"), [('L002',)])
        self.assertEqual(self.rows("select case_id from fct_order_items where premature_invoice=1 order by 1"),
                         [('L005',),('L006',),('L009',),('L013',)])

    def test_split_no_fanout(self):
        self.assertEqual(self.rows("select received_cents,invoiced_cents from fct_order_items where case_id='L001'"),
                         [(10000,10000)])

    def test_replay(self):
        self.assertEqual(load(self.db,self.path,sqlite=True),0)
        self.assertEqual(self.rows("select count(*) from raw_events"), [(self.n,)])

    def test_conflicting_replay_atomic(self):
        self.path.write_bytes(gzip.compress(self.path.read_bytes()))
        with self.assertRaises(sqlite3.IntegrityError):
            load(self.db,self.path,sqlite=True)
        self.assertEqual(self.rows("select count(*) from batches"), [(1,)])

    def test_bad_input(self):
        self.path.write_text('<log/>')
        with self.assertRaises(ValueError):
            load(self.db,self.path,sqlite=True)
        self.assertEqual(self.rows("select count(*) from raw_events"), [(self.n,)])

    def test_late_correction(self):
        self.db.execute("""insert into raw_events select 'L006:4',case_id,po_id,item_id,vendor_id,company_id,
            category,'Cancel Invoice Receipt','2018-02-03T09:00:00.000000+00:00',4,2,2500
            from raw_events where event_id='L006:1'""")
        build(self.db, True)
        self.assertEqual(self.rows("select balance_status from fct_order_items where case_id='L006'"), [('matched',)])
        snapshot = self.rows("select * from fct_order_items order by case_id")
        build(self.db, True)
        build(self.db)
        self.assertEqual(snapshot,self.rows("select * from fct_order_items order by case_id"))

    def test_fault_injection(self):
        self.db.execute("update fct_order_items set invoiced_cents=invoiced_cents+1 where case_id='L001'")
        self.assertEqual(self.rows(render(ROOT/'tests/check_postings.sql')), [('L001',)])

    def test_zip_and_timezone(self):
        make(self.path, CASES[:1], 101)
        archive = self.path.with_suffix('.zip')
        with zipfile.ZipFile(archive,'w') as z:
            z.write(self.path,'data/sample.xes')
        load(self.db,archive,sqlite=True)
        self.assertEqual(self.rows("select occurred_at from raw_events where event_id='L101:1'"),
                         [('2018-02-01T07:00:00.000000+00:00',)])

    def test_tolerance_boundary(self):
        make(self.path, [(2,'P100 I100.03'), (2,'P100 I99.98'), (2,'P100 I99.97')],101)
        load(self.db,self.path,sqlite=True)
        build(self.db,True)
        self.assertEqual(self.rows("select balance_status from fct_order_items where case_id>='L101' order by case_id"),
                         [('over_invoiced',),('matched',),('partial',)])

    def test_late_earlier_receipt(self):
        # Arrived in batch 2, but actually occurred before L013's invoice.
        self.db.execute('''insert into raw_events select 'L013:4',case_id,po_id,item_id,vendor_id,company_id,
            category,'Record Goods Receipt','2018-02-01T09:00:00.000000+00:00',4,2,10000
            from raw_events where event_id='L013:1' ''')
        build(self.db,True)
        self.assertEqual(self.rows("select premature_invoice,balance_status from fct_order_items where case_id='L013'"),
                         [(0,'receipt_gap')])

    def test_new_batch(self):
        make(self.path, CASES[:2], 101)
        load(self.db,self.path,sqlite=True)
        build(self.db,True)
        self.assertEqual(self.rows('select count(*) from fct_order_items'),[(18,)])

    def test_drift_detection(self):
        self.db.execute("update raw_events set vendor_id='bad' where event_id='L001:2'")
        with self.assertRaisesRegex(AssertionError,'consistent_case_metadata'):
            build(self.db)


if __name__ == '__main__':
    unittest.main(verbosity=2)
