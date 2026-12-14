"""Publication contract: break a real dbt test, recover, then tamper with the output."""
import subprocess
import tempfile
import unittest
from pathlib import Path
from contextlib import closing

import duckdb

from stages import Candidate, STEPS, sha


class PublicationContract(unittest.TestCase):
    def setUp(self):
        Path("state").mkdir(exist_ok=True)

    def test_recovery(self):
        with tempfile.TemporaryDirectory(dir="state") as root:
            job = Candidate(root, "fixture-retry", "demo")
            latest = job.home/"latest.html"
            latest.write_text("prior successful build")
            with self.assertRaisesRegex(RuntimeError, "predecessor"):
                job.execute("publish")
            job.execute("ingest")
            job.execute("ingest")
            job.execute("validate_source")
            job.execute("build_models")
            with closing(duckdb.connect(str(job.path))) as db:
                db.execute("update fct_order_items set invoiced_cents=invoiced_cents+1 where case_id='L001'")
            with self.assertRaises(subprocess.CalledProcessError):
                job.execute("reconcile")
            self.assertTrue((job.folder/"failure.json").exists())
            self.assertFalse((job.folder/"reconcile.json").exists())
            self.assertEqual(latest.read_text(),"prior successful build")
            with self.assertRaises(RuntimeError):
                job.execute("render")
            for step in STEPS[2:5]:
                job.execute(step)
            job.report.write_text("changed after render")
            with self.assertRaisesRegex(RuntimeError,"changed after render"):
                job.execute("publish")
            self.assertEqual(latest.read_text(),"prior successful build")
            job.execute("render")
            job.execute("publish")
            self.assertEqual(sha(latest),sha(job.report))
            job.execute("publish")
            self.assertEqual(sha(latest),sha(job.report))
            job.execute("validate_source")
            self.assertFalse((job.folder/"publish.json").exists())
            self.assertEqual(sha(latest),sha(job.report))

    def test_isolation(self):
        with tempfile.TemporaryDirectory(dir="state") as root:
            first = Candidate(root,"a","demo")
            second = Candidate(root,"../a","demo")
            self.assertNotEqual(first.path,second.path)
            self.assertEqual(first.path.parent.parent,second.path.parent.parent)
            first.execute("ingest")
            with self.assertRaises(RuntimeError):
                second.execute("validate_source")

    def test_incomplete_archive(self):
        with tempfile.TemporaryDirectory(dir="state") as root:
            job = Candidate(root,"partial","demo")
            job.execute("ingest")
            with closing(duckdb.connect(str(job.path))) as db:
                db.execute("delete from raw_events where case_id='L001'")
            with self.assertRaisesRegex(ValueError,"ledger mismatch"):
                job.execute("validate_source")


if __name__=="__main__":
    unittest.main(verbosity=2)

