"""Synthetic, offline transfers between two local directories."""
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from test_review import SKILL, event, fixture, old_format, r
import transfer


def contents(folder):
    return {f.name: f.read_bytes() for f in folder.iterdir()}


class Transfer(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.base = Path(tmp.name).resolve()
        self.saved = self.base / "private-original"
        self.pack = self.base / "portable"
        self.file = self.pack / "Continue.json"
        self.output = self.base / "recovered"
        self.case = fixture()

    def cli(self, *args):
        return subprocess.run([sys.executable, "-B", str(SKILL / "scripts" / "transfer.py"), *args],
                              cwd=self.base, capture_output=True, text=True)

    def reject(self, *args):
        result = self.cli(*args)
        self.assertNotEqual(result.returncode, 0)
        self.assertEqual(result.stdout, "")
        self.assertNotIn("private-original", result.stderr)
        self.assertNotIn("Traceback", result.stderr)
        self.assertFalse(self.output.exists())

    def round_trip(self):
        r.checkpoint(self.case, self.saved, "2026-05-15", intake=not self.case["confirmed"])
        original = contents(self.saved)
        data = json.loads(original["case.json"])
        digest = hashlib.sha256(original["case.json"]).hexdigest()
        sentence = (f"Resume my Secure My Life review from save {digest[:12]}. "
                    "Check privacy and scope first. No changes authorized.\n")
        ticket = self.cli("ticket", self.saved)
        self.assertEqual((ticket.returncode, ticket.stdout, ticket.stderr), (0, sentence, ""))
        packed = self.cli("pack", self.saved, self.pack)
        self.assertEqual((packed.returncode, packed.stdout), (0, sentence), packed.stderr)
        self.assertIn("unencrypted", packed.stderr)
        self.assertEqual(list(self.pack.iterdir()), [self.file])
        if os.name == "posix":
            self.assertEqual(self.pack.stat().st_mode & 0o077, 0)
            self.assertEqual(self.file.stat().st_mode & 0o077, 0)
        self.assertEqual(json.loads(self.file.read_bytes()),
                         dict(format="secure-my-life/1", sha256=digest, case=data))
        result = self.cli("unpack", self.file, self.output, "--expect", digest[:12])
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(contents(self.saved), original)
        self.assertEqual(contents(self.output), original)
        working = self.base / "working"
        r.restore(data, self.output, working)
        self.assertEqual(contents(working), {"case.json": original["case.json"]})
        with self.assertRaises(FileExistsError):
            transfer.ticket(self.saved, self.pack)
        with self.assertRaises(FileExistsError):
            transfer.unpack(self.file, self.output, digest[:12])

    def test_complete_review(self):
        self.case["history"] = [event("T.equifax", "submitted"), event("T.equifax", "delivered")]
        self.case["visits"] = [dict(date="2026-05-03", through=1)]
        self.case["work"]["T.equifax"] = dict(review="2026-06-15")
        self.case["handoff"] = dict(next="Did the reply name a bureau?",
                                    inbox=[["2026-05-11", "home", "Unmatched reply."]])
        self.round_trip()

    def test_paused_with_answers(self):
        self.case["confirmed"] = False
        self.case["answers"] = {k: self.case["answers"][k] for k in ("home.scope", "A.email")}
        self.round_trip()

    def test_valid_but_different_save_and_missing_ticket(self):
        r.checkpoint(self.case, self.saved, "2026-05-15")
        transfer.ticket(self.saved, self.pack)
        other = self.base / "other"
        r.checkpoint(self.case, other, "2026-05-16")
        wrong = hashlib.sha256((other / "case.json").read_bytes()).hexdigest()[:12]
        for args in [(), ("--expect", wrong), ("--expect", wrong[:-1]), ("--expect", "private-original")]:
            self.reject("unpack", self.file, self.output, *args)

    def test_modified_checksum_case_and_envelope(self):
        r.checkpoint(self.case, self.saved, "2026-05-15")
        transfer.ticket(self.saved, self.pack)
        envelope = json.loads(self.file.read_bytes())
        digest = envelope["sha256"]
        changed = digest[:-1] + ("1" if digest[-1] == "0" else "0")
        for bad in [dict(envelope, sha256=changed), dict(envelope, format="secure-my-life/2"),
                    dict(envelope, other=True), dict(envelope, case=dict(envelope["case"], date="2026-04-28"))]:
            self.file.write_bytes(r.serialized(bad))
            with self.assertRaises(ValueError):
                transfer.unpack(self.file, self.output, digest[:12])
            self.assertFalse(self.output.exists())
        self.file.write_bytes(b'{"case":"private-original",' + r.serialized(envelope)[1:])
        self.reject("unpack", self.file, self.output, "--expect", digest[:12])

    def test_no_transfer_even_with_matching_checksum(self):
        self.case["subjects"]["A"]["consent"] = "unresolved"
        self.case["confirmed"] = False
        r.checkpoint(self.case, self.saved, "2026-05-15", intake=True)
        r.checkpoint(old_format(fixture(), 3), self.base / "legacy", "2026-05-15")
        r.save_copy(self.base / "no-visit", fixture(), b"")
        for saved in [self.saved, self.base / "legacy", self.base / "no-visit"]:
            with self.assertRaises(ValueError):
                transfer.ticket(saved, self.pack)
            self.assertFalse(self.pack.exists())
            record = (saved / "case.json").read_bytes()
            digest = hashlib.sha256(record).hexdigest()
            file = self.base / "Continue.json"
            file.write_bytes(r.serialized(dict(format=transfer.FORMAT, sha256=digest, case=json.loads(record))))
            with self.assertRaises(ValueError):
                transfer.unpack(file, self.output, digest[:12])
            self.assertFalse(self.output.exists())

    def test_private_paths_and_broken_pairs(self):
        r.checkpoint(self.case, self.saved, "2026-05-15")
        transfer.ticket(self.saved, self.pack)
        digest = json.loads(self.file.read_bytes())["sha256"]
        link = self.base / "link"
        link.symlink_to(self.file)
        with self.assertRaises(ValueError):
            transfer.unpack(link, self.output, digest[:12])
        for target in [self.saved / "inside", self.base / "OneDrive", Path("relative")]:
            with self.assertRaises(ValueError):
                transfer.ticket(self.saved, target)
        csv = self.saved / "Progress.csv"
        original = csv.rename(self.base / "original.csv")
        csv.symlink_to(original)
        with self.assertRaises(ValueError):
            transfer.ticket(self.saved)
        csv.unlink()
        csv.write_bytes(original.read_bytes() + b"private-original")
        self.reject("pack", self.saved, self.output)
