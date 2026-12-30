"""Tool comparisons must be visible, scoped and advisory across a save."""
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from test_review import event, fixture, rows, r
import sheet


class ToolChoices(unittest.TestCase):
    def setUp(self):
        self.case = fixture()
        self.options = {
            "A.vaultFit": "Comparison · Keep the accessible manager. A family plan adds unwanted sharing.",
            "A.factorFit": "Comparison · Keep separate codes and a spare key. The bank requires its app.",
        }
        for key, option in self.options.items():
            self.case["extra"][key] = ["What already works?", "P2", "Assess current fit."]
            self.case["answers"][key] = ["reported", "Current setup works on both devices.", *r.NO_CHECK]
            self.case["work"][key] = {"action": option, "review": "On device change"}

    def printed(self):
        output = StringIO()
        with redirect_stdout(output):
            r.print_plan(self.case)
        return output.getvalue()

    def test_both_comparisons_in_plan_csv_and_workbook(self):
        text = self.printed()
        with TemporaryDirectory() as root:
            pair = Path(root) / "save"
            r.checkpoint(self.case, pair, "2026-05-08")
            csv = (pair / "Progress.csv").read_text(encoding="utf-8-sig")
            plan = sheet.encode(pair)["Plan"]
            for key, option in self.options.items():
                self.assertEqual(text.count(option), 1)
                self.assertIn(option, csv)
                self.assertTrue(any(option in cell for row in plan if row[0] == key for cell in row))
                self.assertEqual(rows(self.case)[key]["priority"], "Reported")
            self.assertIn("no actions authorized", text)
            self.assertEqual(rows(self.case)["A.email"]["priority"], "P1")

    def test_unknown_recovery_route_blocks_plan(self):
        self.case["extra"]["A.phoneLoss"] = ["Can you recover without the phone?", "P1", "Test safely."]
        with self.assertRaises(ValueError):
            self.printed()
        self.case["answers"]["A.phoneLoss"] = ["unverified", "Read support instructions but found no answer.", *r.INCONCLUSIVE]
        self.assertEqual(rows(self.case)["A.phoneLoss"]["state"], "unverified")
        self.assertIn(self.options["A.vaultFit"], self.printed())

    def test_no_cached_comparison_after_a_change(self):
        for state in ("reopened", "declined", "reported", "blocked"):
            with self.subTest(state=state):
                self.case["history"] = [event("A.factorFit", state)]
                self.assertNotIn(self.options["A.factorFit"], self.printed())
                self.assertIn(self.options["A.vaultFit"], self.printed())

    def test_only_newest_personal_choice_survives_reassessment(self):
        for n in (2, 10, 9):
            key = "A.vaultFit" + str(n)
            self.case["extra"][key] = ["What changed?", "P2", "Compare again."]
            self.case["answers"][key] = ["reported", "Switched platforms.", *r.NO_CHECK]
            self.case["work"][key] = {"action": "Comparison · Revision " + str(n)}
        text = self.printed()
        self.assertEqual(text.count("Comparison · Revision "), 1)
        self.assertIn("Comparison · Revision 10", text)
        self.assertNotIn(self.options["A.vaultFit"], text)
        self.assertIn(self.options["A.factorFit"], text)
        self.case["history"] = [event("A.vaultFit10", "blocked")]
        self.assertNotIn("Comparison · Revision", self.printed())
        self.assertNotIn(self.options["A.vaultFit"], self.printed())

    def test_never_reinstate_an_old_action_or_another_subjects_choice(self):
        self.case["work"]["A.vaultFit"]["action"] = "Retire old device."
        self.case["work"]["T.vault"] = {"action": "Comparison · Unrelated topic."}
        self.case["extra"]["Phone.vaultFit"] = ["What platform?", "P2", "Check platform."]
        self.case["answers"]["Phone.vaultFit"] = ["reported", "Personal phone.", *r.NO_CHECK]
        self.case["work"]["Phone.vaultFit"] = {"action": "Comparison · Wrong subject."}
        text = self.printed()
        for forbidden in ("Retire old device.", "Unrelated topic.", "Wrong subject."):
            self.assertNotIn(forbidden, text)
        self.assertIn(self.options["A.factorFit"], text)
