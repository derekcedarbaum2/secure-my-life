"""Regression checks for returning after a gap. All examples are fictional."""
from contextlib import redirect_stdout
import copy
import csv
from io import StringIO
import json
from pathlib import Path
import tempfile
import unittest

from test_review import event, fixture, r


class ReturnVisit(unittest.TestCase):
    def setUp(self):
        self.data = fixture()
        self.key = "T.equifax"
        self.data["work"][self.key] = {"review": "2026-05-20", "effort": "10 min",
                                       "action": "Prepare the first packet"}
        self.data["history"] = [event(self.key, "submitted"), event(self.key, "delivered")]

    def rows(self, date="2026-05-21"):
        return {x["id"]: x for x in r.progress(self.data, date)}

    def show(self, date="2026-05-21", minutes=None):
        stream = StringIO()
        with redirect_stdout(stream):
            r.resume(self.data, date, minutes)
        return stream.getvalue()

    def test_waiting_to_today_to_overdue_without_edits(self):
        prior = copy.deepcopy(self.data)
        for current, queue, timing in (("19", "Waiting", "Upcoming"), ("20", "Follow up", "Today"),
                                       ("21", "Follow up", "Overdue")):
            row = self.rows("2026-05-" + current)[self.key]
            self.assertEqual((row["queue"], row["timing"]), (queue, timing))
            self.assertNotIn("first packet", row["action"])
        self.assertEqual(prior, self.data)

    def test_followup_then_reply_then_maintenance(self):
        history = self.data["history"]
        history.append(event(self.key, "followed-up", date="2026-05-21"))
        self.data["work"][self.key]["review"] = "2026-06-11"
        self.assertEqual(self.rows()[self.key]["queue"], "Waiting")
        history.append(event(self.key, "response", "provider", "2026-05-25"))
        self.assertEqual(self.rows("2026-05-26")[self.key]["queue"], "Follow up")
        history.append(event(self.key, "verified", "provider", "2026-05-26"))
        self.assertEqual(self.rows("2026-05-26")[self.key]["queue"], "Completed")
        self.assertEqual(self.rows("2026-06-11")[self.key]["queue"], "Maintenance")

    def test_undated_wait_needs_a_check_date(self):
        self.data["work"][self.key]["review"] = "Upon provider response"
        row = self.rows()[self.key]
        self.assertEqual((row["queue"], row["timing"]), ("Follow up", "Trigger"))
        self.assertIn("date", row["action"])

    def test_future_evidence_and_invalid_review(self):
        with self.assertRaises(ValueError):
            self.rows("2026-05-02")
        for date in ("2026-02-29", "2026-5-2", "05/04/26", "2026-07-05 today"):
            self.data["work"][self.key]["review"] = date
            with self.subTest(date=date), self.assertRaises(ValueError):
                self.rows()

    def test_question_and_acknowledgment_are_not_completion(self):
        for key, note in [(self.key, "Freeze active?"), ("A.privacy", "Delivery confirmed."),
                          ("A.privacy", "Request received."), ("A.privacy", "Not completed.")]:
            check = event(key, "verified", "provider")
            check["note"] = note
            self.data["history"].append(check)
            self.assertNotEqual(self.rows()[key]["queue"], "Completed")

    def test_revoked_authority_stops_resumption(self):
        self.data["answers"]["home.scope"] = ["reported", "Authority has been revoked.", *r.NO_CHECK]
        with self.assertRaises(ValueError):
            self.show()

    def test_restricted_or_blocked_never_selected(self):
        self.data["history"].append(event(self.key, "blocked"))
        for key in ["Work.patch", "B.support"]:
            self.data["answers"][key] = ["gap", "Ask appropriate owner", *r.NO_CHECK]
        rows = self.rows()
        for key in ["Work.patch", "B.support", self.key]:
            self.assertEqual(rows[key]["queue"], "Blocked")
        self.assertEqual(rows[self.key]["timing"], "Overdue")
        self.assertNotIn("first packet", self.show())

    def test_unverified_dependency_has_an_action(self):
        self.data["work"]["A.email"] = {"requires": "A.vault"}
        rows = self.rows()
        self.assertEqual(rows["A.email"]["blocked_by"], "A.vault")
        self.assertEqual(rows["A.vault"]["queue"], "Follow up")
        self.assertIn("Verify", rows["A.vault"]["action"])

    def test_maintenance_blocks_only_dependents(self):
        self.data["work"]["A.email"] = {"requires": "A.vault"}
        self.data["work"]["A.vault"] = {"review": "2026-05-20"}
        self.data["history"].append(event("A.vault", "verified", "test"))
        self.assertEqual(self.rows("2026-05-19")["A.email"]["queue"], "Ready")
        rows = self.rows()
        self.assertEqual(rows["A.email"]["queue"], "Blocked")
        self.assertEqual(rows["A.vault"]["queue"], "Maintenance")
        self.assertEqual(rows[self.key]["queue"], "Follow up")

    def test_reopened_steps_keep_owner_proof_and_effort(self):
        work = dict(owner="Authorized helper", proof="Read back each control", effort="12 min")
        self.data["work"]["A.email"] = dict(work, requires="A.vault")
        self.data["history"] += [event("A.email", "verified", "test"),
                                 event("A.vault", "reopened"), event("A.vault", "verified", "test")]
        row = self.rows()["A.email"]
        self.assertEqual(row["state"], "reopened")
        for key in work:
            self.assertEqual(row[key], work[key])

    def test_directory_does_not_outrank_due_recovery(self):
        self.data["work"]["A.email"] = {"review": "2026-05-20"}
        self.data["history"].append(event("A.email", "verified", "test"))
        self.assertIn("A.email", self.show().split("Next for review")[1].split("\n\n")[0])

    def test_completed_alert_test_can_mention_delivery(self):
        check = event("A.email", "verified", "test")
        check["note"] = "Test alert delivered to the right destination and matched."
        self.data["history"].append(check)
        self.assertEqual(self.rows()["A.email"]["queue"], "Completed")

    def test_time_budget_keeps_due_items_visible(self):
        self.data["work"]["A.email"] = {"effort": "5 min", "review": "2026-05-25"}
        result = self.show(minutes=5)
        self.assertIn("T.equifax · 2026-05-20 · Overdue", result)
        self.assertIn("A.email", result.split("Next for review")[1].split("\n\n")[0])
        self.assertIn("smaller preparation step", self.show(minutes=3))


class Checkpoint(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.base = Path(temp.name)
        self.folder = self.base / "first"
        self.fresh = self.base / "fresh"
        self.data = fixture()
        self.data["history"] = [event("T.equifax", "submitted"), event("T.equifax", "waiting")]

    def read(self):
        return json.loads((self.folder / "case.json").read_bytes())

    def save(self):
        r.checkpoint(self.data, self.folder, "2026-05-21")
        return self.read()

    def test_checkpoint_restore_and_same_day_delta(self):
        expected = copy.deepcopy(self.data)
        saved = self.save()
        self.assertEqual(self.data, expected)
        self.assertEqual(saved["visits"], [{"date": "2026-05-21", "through": 2}])
        r.restore(saved, self.folder, self.fresh)
        self.assertEqual(saved, json.loads((self.fresh / "case.json").read_bytes()))
        saved["history"].append(event("T.equifax", "followed-up", date="2026-05-21"))
        stream = StringIO()
        with redirect_stdout(stream):
            r.resume(saved, "2026-05-21")
        self.assertEqual(stream.getvalue().count("- New ·"), 1)
        self.assertEqual(stream.getvalue().count("- Saved ·"), 2)

    def test_partial_intake_has_only_a_receipt(self):
        del self.data["answers"]["A.email"]
        self.data["confirmed"] = False
        with self.assertRaises(ValueError):
            self.save()
        self.assertFalse(self.folder.exists())
        r.checkpoint(self.data, self.folder, "2026-05-21", intake=True)
        text = (self.folder / "Progress.csv").read_text(encoding="utf-8-sig")
        self.assertEqual(len(text.splitlines()), 2)
        self.assertIn(",intake,", text)
        self.assertNotIn("equifax", text)
        saved = self.read()
        r.restore(saved, self.folder, self.fresh)
        self.assertTrue(r.review(saved)[1])
        with self.assertRaises(ValueError):
            r.progress(saved, "2026-06-01")

    def test_cannot_overwrite_working_or_previous_copy(self):
        saved = self.save()
        with self.assertRaises(FileExistsError):
            r.checkpoint(self.data, self.folder, "2026-06-01")
        with self.assertRaises(FileExistsError):
            r.restore(saved, self.folder, self.folder)
        self.assertEqual(saved, self.read())

    def test_changed_prior_history_or_intake_rejected(self):
        saved = self.save()
        for item in ("history", "answers"):
            changed = copy.deepcopy(saved)
            if item == "history":
                changed["history"][0]["state"] = "declined"
            else:
                changed["answers"]["T.equifax"][1] = "Altered older intake"
            (self.folder / "case.json").write_bytes(r.serialized(changed))
            with self.assertRaises(ValueError):
                r.restore(changed, self.folder, self.fresh)
            self.assertFalse(self.fresh.exists())

    def test_tampered_csv_and_extra_files_rejected(self):
        saved = self.save()
        other = self.folder / "extra.txt"
        other.write_text("Untrusted file", encoding="utf-8")
        with self.assertRaises(ValueError):
            r.restore(saved, self.folder, self.fresh)
        other.unlink()
        (self.folder / "Progress.csv").write_bytes(b"Changed")
        with self.assertRaises(ValueError):
            r.restore(saved, self.folder, self.fresh)
        self.assertFalse(self.fresh.exists())

    def test_checkpoint_plaintext_import(self):
        self.data["subjects"]["TV"]["label"] = "  +1+1"
        self.save()
        with (self.folder / "Progress.csv").open(encoding="utf-8-sig", newline="") as stream:
            rows = list(csv.DictReader(stream))
        self.assertEqual(len(rows), len(self.data["answers"]))
        self.assertIn("'  +1+1", {x["subject"] for x in rows})

    def test_cannot_backdate_new_reply_before_saved_visit(self):
        saved = self.save()
        saved["history"].append(event("T.equifax", "verified", "provider", "2026-05-16"))
        with self.assertRaises(ValueError):
            r.progress(saved, "2026-06-21")

    def test_partial_record_rejects_unrecognized_work_fields(self):
        self.data["confirmed"] = False
        self.data["work"]["A.email"] = {"attachment": "Unexpected data"}
        with self.assertRaises(ValueError):
            r.checkpoint(self.data, self.folder, "2026-05-21", intake=True)
        self.assertFalse(self.folder.exists())

    def test_older_view_and_invalid_offsets_rejected(self):
        saved = self.save()
        with self.assertRaises(ValueError):
            r.progress(saved, "2026-05-20")
        saved["visits"][0]["through"] += 1
        with self.assertRaises(ValueError):
            r.review(saved)


if __name__ == "__main__":
    unittest.main()
