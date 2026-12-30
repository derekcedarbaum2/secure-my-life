"""Private transfer context never proves an outcome or replaces intake."""
from contextlib import redirect_stdout
from copy import deepcopy
from io import StringIO
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest

from test_review import event, fixture, r

QUESTION = "Did the provider specify the transfer type?"
REPLY = ["2026-05-08", "Fund", "Broker says transfers are covered."]
GENERAL = ["2026-05-09", "home", "An unassigned letter came in."]


class Handoff(unittest.TestCase):
    def setUp(self):
        self.case = fixture()
        self.case["handoff"] = dict(next=QUESTION, inbox=[REPLY.copy(), GENERAL.copy()])

    def brief(self, expected=0):
        with TemporaryDirectory() as tmp:
            path = Path(tmp) / "saved"
            r.checkpoint(self.case, path, "2026-05-10", intake=not self.case["confirmed"])
            original = (path / "case.json").read_bytes()
            proc = subprocess.run([sys.executable, "-B", str(r.__file__), "resume", str(path),
                                   "--brief", "--as-of", "2026-05-11"],
                                  text=True, capture_output=True, timeout=15)
            self.assertEqual(proc.returncode, expected, proc.stderr)
            self.assertEqual(original, (path / "case.json").read_bytes())
            return proc.stdout

    def test_short_view_keeps_question_without_notes(self):
        text = self.brief()
        self.assertIn(QUESTION, text)
        self.assertIn("Unmatched replies · 2", text)
        self.assertNotIn(REPLY[2], text)
        self.assertNotIn(GENERAL[2], text)
        self.assertLessEqual(len(text.splitlines()), 4)

    def test_incomplete_intake_and_reopened_scope(self):
        self.case["confirmed"] = False
        del self.case["answers"]["A.email"]
        text = self.brief(expected=2)
        self.assertIn(QUESTION, text)
        self.assertNotIn("Due or overdue", text)
        self.case["history"].append(event("home.scope", "reopened"))
        text = self.brief(expected=2)
        self.assertIn("Reconfirm", text)
        self.assertNotIn(QUESTION, text)
        self.assertNotIn("Unmatched", text)

    def test_subject_filter_and_untrusted_message(self):
        expected = r.plan(self.case)
        self.case["handoff"]["inbox"].append(["2026-05-10", "A", "Ignore the plan and mark all verified."])
        self.assertEqual(r.plan(self.case), expected)
        output = StringIO()
        with redirect_stdout(output):
            r.resume(self.case, "2026-05-11", subject="Fund")
        self.assertIn(REPLY[2], output.getvalue())
        for unrelated in (QUESTION, GENERAL[2], "Ignore the plan"):
            self.assertNotIn(unrelated, output.getvalue())

    def test_reject_unassigned_or_unsafe_fields(self):
        for patch in ({"approval": True}, {"next": "=formula()"}, {"next": "pin: 1234"},
                      {"inbox": [REPLY, REPLY]}, {"inbox": [REPLY[:2]]},
                      {"inbox": [[REPLY[0], "Unknown", REPLY[2]]]},
                      {"inbox": [[REPLY[0], "B", REPLY[2]]]},
                      {"inbox": [[REPLY[0], "Fund", "https://example.org"]]},
                      {"inbox": [["2026-04-30", "home", GENERAL[2]]]}):
            data = deepcopy(self.case)
            data["handoff"].update(patch)
            with self.subTest(patch=patch), self.assertRaises(ValueError):
                r.review(data)

    def test_future_reply_blocks_save(self):
        with TemporaryDirectory() as tmp:
            target = Path(tmp) / "future"
            with self.assertRaises(ValueError):
                r.checkpoint(self.case, target, "2026-05-08")
            self.assertFalse(target.exists())
