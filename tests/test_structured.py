"""Fictional v4 intake, return visits, scoping and export regressions."""
import csv
import itertools
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from test_review import event, fixture, r, rows


class StructuredRecord(unittest.TestCase):
    def test_full_intake_matrix(self):
        data = fixture()
        scope = ["confirmed", "limited", "withdrawn", "unresolved"]
        states = ["reported", "gap", "na", "unverified"]
        attempts = ["checked", "not-checked", "na", "unresolved"]
        evidence = ["obtained", "none", "inconclusive", "na", "unresolved"]
        permitted = {("reported", "checked", "obtained"), ("reported", "not-checked", "none"),
                     ("gap", "checked", "obtained"), ("gap", "not-checked", "none"),
                     ("unverified", "checked", "inconclusive"), ("na", "na", "na")}
        count = passed = 0
        for auth, consent, state, attempt, proof in itertools.product(scope, scope, states, attempts, evidence):
            data["subjects"]["Fund"].update(authority=auth, consent=consent)
            data["answers"]["A.email"] = [state, "Specific fictional finding", attempt, proof]
            expected = auth == consent == "confirmed" and (state, attempt, proof) in permitted
            try:
                complete = not r.review(data)[1]
            except ValueError:
                complete = False
            self.assertEqual(complete, expected, (auth, consent, state, attempt, proof))
            count += 1
            passed += complete
        self.assertEqual((count, passed), (1280, 6))

    def test_omitted_or_invalid_codes(self):
        for field in ("authority", "consent"):
            for val in (True, False, None, "yes", "Confirmed", ""):
                data = fixture()
                sub = data["subjects"]["A"]
                if val is None:
                    del sub[field]
                else:
                    sub[field] = val
                with self.assertRaises(ValueError):
                    r.plan(data)
        for pair in ([], ["checked"], [True, "obtained"], ["checked", ""]):
            data = fixture()
            data["answers"]["A.email"][2:] = pair
            with self.assertRaises(ValueError):
                r.plan(data)

    def test_support_only_is_narrow(self):
        data = fixture()
        data["extra"]["B.private"] = ["Private login?", "P1", "Check settings"]
        data["answers"]["B.private"] = ["gap", "No login", *r.NO_CHECK]
        with self.assertRaises(ValueError):
            r.review(data)
        data = fixture()
        data["subjects"]["Phone"].update(access="plan-only", authority="limited", consent="limited")
        with self.assertRaises(ValueError):
            r.review(data)

    def test_ambiguous_proof_cannot_appear_obtained(self):
        data = fixture()
        sample = event("Fund.enrollment", "verified", "provider")
        sample["note"] = "Provider received the request"
        data["history"] = [sample]
        row = rows(data)["Fund.enrollment"]
        self.assertEqual((row["state"], row["attempt"], row["evidence_status"]),
                         ("unverified", "checked", "inconclusive"))
        self.assertEqual(sample["evidence"], "obtained")  # Raw history is immutable.
        with TemporaryDirectory() as tmp:
            folder = Path(tmp) / "csv"
            r.export(data, folder)
            with (folder / "History.csv").open(encoding="utf-8-sig") as stream:
                entry = next(csv.DictReader(stream))
            self.assertEqual((entry["state"], entry["evidence"]), ("unverified", "inconclusive"))

    def test_reopened_requires_retest(self):
        data = fixture()
        key = "Fund.alerts"
        verified = dict(event(key, "verified", "test"), note="Protection confirmed for " + key)
        data["history"] = [verified, event(key, "reopened"), event(key, "reported")]
        self.assertEqual(rows(data)[key]["state"], "unverified")
        data["history"].append(dict(verified))
        self.assertEqual(rows(data)[key]["state"], "verified")

    def test_withdrawal_and_narrowed_pause(self):
        data = fixture()
        data["confirmed"] = False
        data["subjects"]["T"]["consent"] = "withdrawn"
        with TemporaryDirectory() as tmp:
            target = Path(tmp) / "pause"
            with self.assertRaises(ValueError):
                r.checkpoint(data, target, "2026-05-05", intake=True)
            self.assertFalse(target.exists())
            del data["subjects"]["T"]
            data["totals"]["teen"] = 0
            data["answers"] = {k: v for k, v in data["answers"].items() if not k.startswith("T.")}
            data["history"].append(event("home.scope", "reopened"))
            r.checkpoint(data, target, "2026-05-05", intake=True)
            self.assertNotIn("T.", (target / "case.json").read_text())
            self.assertIn(",intake,", (target / "Progress.csv").read_text())
            data["confirmed"] = True
            with self.assertRaises(ValueError):
                r.plan(data)
            data["history"].append(dict(event("home.scope", "reported"), note="Scope reconfirmed"))
            self.assertEqual(rows(data)["home.scope"]["state"], "reported")

    def test_scope_contradictions_and_no_attempt(self):
        for key, note in [("home.scope", "Guardian authority ended last month"),
                          ("home.scope", "Parent no longer has authority over Teen"),
                          ("T.equifax", "I haven't checked yet")]:
            data = fixture()
            data["answers"][key][1] = note
            with self.assertRaises(ValueError):
                r.plan(data)

    def test_result_cannot_be_a_skip_or_receipt(self):
        for state, source in [("reported", "owner"), ("verified", "test")]:
            data = fixture()
            data["history"] = [dict(event("A.email", state, source), note="I haven't checked yet.")]
            with self.assertRaises(ValueError):
                r.plan(data)
        for note in ("Provider received the request", "Not enabled"):
            data = fixture()
            data["history"] = [dict(event("A.email", "verified", "provider"), note=note)]
            self.assertEqual(rows(data)["A.email"]["state"], "unverified")

    def test_planning_only_cannot_take_assignments(self):
        data = fixture()
        data["subjects"]["T"]["owner"] = "B"
        with self.assertRaises(ValueError):
            r.plan(data)
        data = fixture()
        data["work"]["A.email"] = {"owner": "b"}
        with self.assertRaises(ValueError):
            r.plan(data)

    def test_unresolved_old_report_reopens_until_checked(self):
        data = fixture()
        data["history"] = [dict(event("T.equifax", "reported"), attempt="unresolved", evidence="unresolved")]
        self.assertEqual(rows(data)["T.equifax"]["state"], "unverified")
        data["history"].append(event("T.equifax", "verified", "provider"))
        self.assertEqual(rows(data)["T.equifax"]["state"], "verified")

    def test_legacy_receipt_and_skip_are_not_upgraded_to_success(self):
        import json
        from test_review import old_format
        data = fixture()
        data["history"] = [dict(event("A.email", "verified", "provider"), note="Provider received the request"),
                           dict(event("A.vault", "verified", "test"), note="I haven't checked yet.")]
        old_format(data, 3)
        with TemporaryDirectory() as tmp:
            output = Path(tmp) / "upgrade"
            r.upgrade(data, output)
            new = json.loads((output / "case.json").read_bytes())
        self.assertTrue(all(s["consent"] == s["authority"] == "unresolved" for s in new["subjects"].values()))
        self.assertEqual([e["state"] for e in new["history"]], ["unverified", "reopened"])
        self.assertEqual([e["evidence"] for e in new["history"]], ["inconclusive", "unresolved"])

    def test_changed_scope_hides_old_dates_and_blocks_transfer(self):
        import subprocess
        import sys
        import sheet
        data = fixture()
        data["history"] = [event("home.scope", "reopened")]
        data["confirmed"] = False
        data["work"]["Fund.alerts"] = {"review": "2026-05-03"}
        with TemporaryDirectory() as tmp:
            folder = Path(tmp) / "pause"
            r.checkpoint(data, folder, "2026-05-05", intake=True)
            view = subprocess.run([sys.executable, "-B", str(r.__file__), "resume", str(folder),
                                   "--as-of", "2026-05-06"], text=True, capture_output=True)
            self.assertEqual(view.returncode, 2)
            self.assertNotIn("Fund.alerts", view.stdout)
            self.assertIn("Reconfirm", view.stdout)
        data["work"].clear()
        data["visits"] = [{"date": "2026-05-05", "through": 1}]
        with self.assertRaises(ValueError):
            sheet.tables(data)
