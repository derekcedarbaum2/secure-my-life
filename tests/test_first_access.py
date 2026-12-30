"""Synthetic first registration and saved review compatibility checks."""
import copy
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from xml.etree import ElementTree
from zipfile import ZipFile

from test_review import old_format, reconcile_fixture, SKILL, event, fixture, r, rows
import sheet


def legacy():
    case = fixture()
    case["version"] = 1
    required = r.questions(case)
    case["answers"] = {k: v for k, v in case["answers"].items() if k in required}
    case["work"]["T.equifax"] = {"review": "2026-05-18", "effort": "15 min"}
    case["history"] = [event("T.equifax", "submitted")]
    return old_format(case, 1)


class FirstAccess(unittest.TestCase):
    def setUp(self):
        self.case = fixture()
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.base = Path(tmp.name).resolve()

    def cli(self, *args, status=0):
        result = subprocess.run([sys.executable, "-I", "-B", str(SKILL / "scripts/review.py"), *args],
                                capture_output=True, text=True, cwd=self.base)
        self.assertEqual(result.returncode, status, result.stderr)
        return result.stdout

    def test_routes(self):
        qs = r.questions(self.case)
        for key in ("A.ssa", "A.workPlans", "Fund.enrollment", "T.taxPin", "T.medicalAccess",
                    "Work.defenses", "home.retired", "A.employmentId", "A.publicPortals", "A.mailWatch"):
            self.assertIn(key, qs)
        for key in ("T.ssa", "B.ssa", "TV.defenses"):
            self.assertNotIn(key, qs)

    def test_ssa_missing_even_with_tax_answer(self):
        del self.case["answers"]["A.ssa"]
        self.assertIn("A.tax", self.case["answers"])
        self.assertEqual(len(r.review(self.case)[1]), 1)
        with self.assertRaises(ValueError):
            r.plan(self.case)

    def test_assisted_adult_keeps_own_login(self):
        self.case["subjects"]["B"].update(access="authorized", authority="confirmed", consent="confirmed")
        self.case["answers"].update({k: ["reported", "Other checks reviewed", *r.NO_CHECK]
                                     for k in r.questions(self.case) if k.startswith("B.")})
        self.case["answers"]["B.ssa"] = ["gap", "Never registered", *r.NO_CHECK]
        result = rows(self.case)
        self.assertEqual(result["A.ssa"]["priority"], "Reported")
        self.assertEqual(result["B.ssa"]["owner"], "B")
        self.assertEqual(result["B.ssa"]["priority"], "P1")
        self.case["work"]["B.ssa"] = {"owner": "A"}
        with self.assertRaises(ValueError):
            r.plan(self.case)

    def test_overstated_confirmation(self):
        key = "A.ssa"
        self.case["answers"][key] = ["reported", "Already uses Login.gov", *r.NO_CHECK]
        self.assertEqual(rows(self.case)[key]["state"], "unverified")
        e = event(key, "verified", "test")
        self.case["history"] = [e]
        for note in ("Created ID.me account", "Login.gov identity verified", "Security freeze active",
                     "SSA dashboard access confirmed for B.ssa", "SSA dashboard access confirmed for a.ssa",
                     "SSA dashboard access confirmed for A.ssa?", "SSA sent a receipt"):
            e["note"] = note
            with self.subTest(note=note):
                item = next(row for row in r.progress(self.case, "2026-05-04") if row["id"] == key)
                self.assertEqual(item["state"], "unverified")
                self.assertEqual(item["queue"], "Follow up")
        e["note"] = "SSA dashboard access confirmed for A.ssa"
        self.assertEqual(rows(self.case)[key]["state"], "verified")
        e["source"] = "owner"
        with self.assertRaises(ValueError):
            r.plan(self.case)

    def test_later_report_cannot_inherit_old_dashboard_note(self):
        e = event("A.ssa", "reported")
        e["note"] = "Now only reaches the identity provider"
        self.case["history"] = [e]
        self.assertEqual(rows(self.case)["A.ssa"]["state"], "unverified")

    def test_service_proof(self):
        for key, note in (("A.workPlans", "Plan access untested"), ("A.medicalAccess", "Cannot see the claims"),
                          ("Fund.enrollment", "Other owner is locked out"), ("A.taxPin", "IRS login created")):
            with self.subTest(topic=key):
                e = event(key, "verified", "test")
                self.case["history"] = [e]
                e["note"] = note
                self.assertEqual(rows(self.case)[key]["state"], "unverified")
                e["note"] = "Access confirmed for Other.enrollment"
                self.assertEqual(rows(self.case)[key]["state"], "unverified")
                e["note"] = r.required_proof(self.case, key, e["date"])
                self.assertEqual(rows(self.case)[key]["state"], "verified")

    def test_calendar_year_pin_recheck_and_earlier_review(self):
        e = event("T.taxPin", "verified", "test")
        self.case["history"] = [e]
        e["note"] = "2025 IP PIN retrieval confirmed for T.taxPin"
        self.assertEqual(rows(self.case)["T.taxPin"]["state"], "unverified")
        e["note"] = "2026 IP PIN retrieval confirmed for T.taxPin"
        def check(as_of):
            return next(row for row in r.progress(self.case, as_of) if row["id"] == "T.taxPin")
        self.assertEqual(check("2026-12-31")["queue"], "Completed")
        self.assertEqual(check("2027-01-01")["queue"], "Maintenance")
        self.case["work"]["T.taxPin"] = {"review": "2026-12-20"}
        self.assertEqual(check("2026-12-21")["timing"], "Overdue")
        self.case["work"]["T.taxPin"] = {"review": "2026-15-21"}
        with self.assertRaises(ValueError):
            check("2026-12-21")

    def test_old_pair_round_trip_then_upgrade_and_pause(self):
        old = legacy()
        old_dir, working, current, paused, reopened = (self.base / name for name in
                                                       ("old", "working", "current", "pause", "again"))
        r.checkpoint(old, old_dir, "2026-05-05")
        before = {p.name: p.read_bytes() for p in old_dir.iterdir()}
        (self.base / "tabs.json").write_text(json.dumps(sheet.encode_native(old_dir)), encoding="utf-8")
        recovered = self.base / "recovered"
        sheet.decode(self.base, recovered)
        self.assertEqual(before, {p.name: p.read_bytes() for p in recovered.iterdir()})
        self.cli("restore", recovered, working)
        self.cli("plan", working, status=1)
        self.cli("upgrade", working, current)
        fresh = json.loads((current / "case.json").read_bytes())
        self.assertEqual(fresh["version"], r.VERSION)
        self.assertFalse(fresh["confirmed"])
        self.assertEqual(old_format(copy.deepcopy(fresh), 1), dict(json.loads(before["case.json"]), confirmed=False))
        self.assertTrue(r.scope_issues(fresh))
        reconcile_fixture(fresh)
        (current / "case.json").write_bytes(r.serialized(fresh))
        gaps = self.cli("pending", current, status=2)
        self.assertIn("A.ssa", gaps)
        for key in ("A.tax  ", "T.ssa", "B.ssa"):
            self.assertNotIn(key, gaps)
        self.cli("pause", current, paused, "--as-of", "2026-05-20")
        self.cli("restore", paused, reopened)
        prompt = self.cli("resume", reopened, "--as-of", "2026-05-21", status=2)
        self.assertIn("T.equifax", prompt)
        self.assertNotIn("Next for review", prompt)
        for key in r.questions(fresh):
            fresh["answers"].setdefault(key, ["gap", "Missing control in test", *r.NO_CHECK])
        with self.assertRaises(ValueError):
            r.plan(fresh)
        fresh["confirmed"] = True
        self.assertEqual(rows(fresh)["T.equifax"]["state"], "submitted")
        self.assertEqual(before, {p.name: p.read_bytes() for p in old_dir.iterdir()})

    def test_conflicting_custom_id_cannot_close_new_topic(self):
        old = legacy()
        old["extra"]["A.ssa"] = ["Other custom item?", "P2", "Check privately."]
        old["answers"]["A.ssa"] = ["reported", "Existing unrelated topic"]
        before = copy.deepcopy(old)
        out = self.base / "upgraded"
        with self.assertRaisesRegex(ValueError, "custom ID"):
            r.upgrade(old, out)
        self.assertFalse(out.exists())
        self.assertEqual(old, before)

    def test_template_version(self):
        with ZipFile(SKILL / "assets/tracker.xlsx") as book:
            tree = ElementTree.fromstring(book.read("xl/worksheets/sheet1.xml"))
            self.assertEqual(int(tree.find(".//{*}c[@r='A2']/{*}v").text), r.blank()["version"])
