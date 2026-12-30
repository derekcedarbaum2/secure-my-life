"""Kill a writer on either side of publication. All files and checks are local."""
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest

from test_review import fixture, r


# A real process exit skips cleanup. Interpose only on this worker's filesystem calls.
WORKER = """
from pathlib import Path
import os, sys, json
sys.path.insert(0, sys.argv[1])
import review
old, target, stop = Path(sys.argv[2]), Path(sys.argv[3]), sys.argv[4]
data = json.loads((old / "case.json").read_bytes())
read = Path.read_bytes
publish = Path.rename
def interrupt_read(path):
    value = read(path)
    if path.name == stop and path.parent.name.startswith(review.STAGING_PREFIX):
        os._exit(73)
    return value
def interrupt_publish(path, output):
    result = publish(path, output)
    if stop == "published":
        os._exit(73)
    return result
Path.read_bytes = interrupt_read
Path.rename = interrupt_publish
review.checkpoint(data, target, "2026-06-01")
"""


class InterruptedSave(unittest.TestCase):
    def interrupt(self, stop):
        with TemporaryDirectory() as tmp:
            base = Path(tmp)
            old, target = base / "original", base / "new"
            r.checkpoint(fixture(), old, "2026-05-15")
            original = {f.name: f.read_bytes() for f in old.iterdir()}
            process = subprocess.run([sys.executable, "-B", "-c", WORKER,
                                      str(Path(r.__file__).parent), str(old), str(target), stop],
                                     capture_output=True, text=True, timeout=15)
            self.assertEqual(process.returncode, 73, process.stderr)
            self.assertEqual({f.name: f.read_bytes() for f in old.iterdir()}, original)
            stage = list(base.glob(r.STAGING_PREFIX + "*"))
            if stop == "published":
                self.assertFalse(stage)
                self.assertTrue(target.is_dir())
            else:
                self.assertFalse(target.exists())
                self.assertEqual(len(stage), 1)
                with self.assertRaises(ValueError):
                    r.private_path(str(stage[0]))
                saved = json.loads(original["case.json"])
                r.restore(saved, old, base / "recovered")
                r.checkpoint(saved, target, "2026-06-01")
            final = json.loads((target / "case.json").read_bytes())
            r.restore(final, target, base / "readback")
            self.assertEqual([v["date"] for v in final["visits"]], ["2026-05-15", "2026-06-01"])
            self.assertEqual(len(final["answers"]), len(fixture()["answers"]))

    def test_interrupted_after_record_write(self):
        self.interrupt("case.json")

    def test_interrupted_after_csv_write(self):
        self.interrupt("Progress.csv")

    def test_interrupted_after_publication(self):
        self.interrupt("published")
