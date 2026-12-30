"""Offline account protection checks. All records and evidence are synthetic."""
import copy
from contextlib import redirect_stdout
from io import StringIO
import json
from pathlib import Path
import tempfile
import unittest

from test_review import old_format, reconcile_fixture, event, fixture, r, rows, subject
import sheet


def confirmed(key, date="2026-05-03"):
    return dict(event(key, "verified", "provider", date), note="Protection confirmed for " + key)


def add_subject(case, alias, kind, **kwargs):
    case["subjects"][alias] = subject(kind, alias, **kwargs)
    case["totals"][kind] += 1
    for key in r.questions(case):
        if key.startswith(alias + "."):
            case["answers"][key] = ["gap", "Protection missing on this fictional product", *r.NO_CHECK]


class AccountChecks(unittest.TestCase):
    def setUp(self):
        self.case = fixture()
        add_subject(self.case, "Bank", "bank")
        temp = tempfile.TemporaryDirectory()
        self.base = Path(temp.name).resolve()
        self.addCleanup(temp.cleanup)

    def progress(self, when="2026-05-20"):
        return {row["id"]: row for row in r.progress(self.case, when)}

    def test_scope_and_coverage(self):
        for kind in ("payment", "service", "domain", "email", "insurance"):
            add_subject(self.case, kind, kind)
        qs = r.questions(self.case)
        for alias in ("Bank", "Fund", "Biz", "payment", "service", "domain", "email", "insurance"):
            for topic in "enrollment authentication recovery telephone permissions movement alerts recheck".split():
                self.assertIn(alias + "." + topic, qs)
            for topic in "payees linkedBanks walletCards dataSharing".split():
                self.assertEqual(alias + "." + topic in qs, alias in ("Bank", "Fund", "payment"))
            for topic in "acatsFull acatsPartial acatsNotice".split():
                self.assertEqual(alias + "." + topic in qs, alias == "Fund")
        for topic in ("loginGov", "idMe", "irsAccess", "irsAuthority", "irsRequests", "ssaDeposit", "ssaOnline"):
            self.assertIn("A." + topic, qs)
            for other in ("T", "B", "Bank"):
                self.assertNotIn(other + "." + topic, qs)
        self.assertNotIn("Phone.telephone", qs)

    def test_proof_cannot_cross_products_owners_or_controls(self):
        add_subject(self.case, "Second", "investment")
        for key, wrong in [("Fund.acatsFull", "Fund.acatsPartial"), ("Fund.alerts", "Second.alerts"),
                           ("Bank.dataSharing", "Bank.permissions"), ("Bank.recovery", "Bank.authentication"),
                           ("A.loginGov", "A.idMe"), ("A.irsAuthority", "A.irsRequests"),
                           ("A.loginGovHistory", "B.loginGovHistory"), ("A.idMeSharing", "A.idMeHistory")]:
            with self.subTest(key=key):
                self.case["history"] = [dict(confirmed(wrong), id=key)]
                self.assertEqual(self.progress()[key]["state"], "unverified")
                self.case["history"] = [dict(confirmed(key), note="Provider confirmed receipt")]
                self.assertEqual(self.progress()[key]["queue"], "Follow up")
                self.case["history"] = [confirmed(key)]
                self.case["work"][key] = {"review": "2026-06-30"}
                self.assertEqual(self.progress()[key]["queue"], "Completed")
                self.case["history"] = [dict(confirmed(key), source="owner")]
                with self.assertRaises(ValueError):
                    r.plan(self.case)

    def test_joint_profiles_and_independent_schedules(self):
        add_subject(self.case, "CoOwner", "adult", access="self", owner="CoOwner")
        add_subject(self.case, "JointLogin", "service", owner="CoOwner")
        self.case["history"] = [confirmed("Bank.alerts"), confirmed("Bank.movement")]
        self.case["work"]["Bank.alerts"] = {"review": "2026-05-21"}
        self.case["work"]["Bank.movement"] = {"review": "2026-07-05"}
        result = self.progress("2026-05-22")
        self.assertEqual(result["Bank.alerts"]["queue"], "Maintenance")
        self.assertEqual(result["Bank.movement"]["queue"], "Completed")
        self.assertEqual(result["JointLogin.alerts"]["state"], "gap")
        self.assertEqual(result["JointLogin.alerts"]["owner"], "CoOwner")
        self.assertEqual(result["Bank.permissions"]["queue"], "Ready")
        self.assertEqual(result["Bank.recheck"]["queue"], "Ready")

    def test_agency_proof_independent_of_identity_provider(self):
        self.case["answers"]["A.ssa"] = ["gap", "Has a login only", *r.NO_CHECK]
        self.case["history"] = [confirmed("A.loginGov"), confirmed("A.idMe"),
                                dict(confirmed("A.idMe"), id="A.irsAccess"),
                                dict(confirmed("A.loginGov"), id="A.ssa")]
        result = rows(self.case)
        self.assertEqual(result["A.loginGov"]["state"], "verified")
        self.assertEqual(result["A.idMe"]["state"], "verified")
        self.assertEqual(result["A.ssa"]["state"], "unverified")
        self.assertEqual(result["A.irsAccess"]["state"], "unverified")
        self.assertEqual(result["A.loginGovRecovery"]["state"], "reported")
        self.assertEqual(result["A.idMeFactors"]["state"], "reported")

    def test_assisted_adult_owns_personal_login(self):
        add_subject(self.case, "Other", "assisted")
        self.assertEqual(rows(self.case)["Other.loginGov"]["owner"], "Other")
        self.case["work"]["Other.idMe"] = {"owner": "A"}
        with self.assertRaises(ValueError):
            r.plan(self.case)

    def test_due_date_does_not_vanish_after_a_receipt(self):
        key = "Fund.acatsPartial"
        self.case["work"][key] = {"review": "2026-05-15"}
        self.case["history"] = [event(key, "submitted"), dict(confirmed("Fund.acatsFull"), id=key),
                                event(key, "reported")]
        result = self.progress()[key]
        self.assertEqual((result["queue"], result["timing"]), ("Follow up", "Overdue"))
        self.assertIn("existing request", result["action"])
        self.case["history"].append(confirmed(key))
        self.assertEqual(self.progress()[key]["queue"], "Maintenance")

    def test_missing_review_gets_scheduling_followup(self):
        self.case["history"] = [confirmed("Bank.alerts")]
        row = self.progress()["Bank.alerts"]
        self.assertEqual((row["state"], row["queue"]), ("verified", "Follow up"))
        self.assertIn("date", row["action"])
        self.case["work"]["Bank.alerts"] = {"review": "After changing phones"}
        self.assertEqual(self.progress()["Bank.alerts"]["queue"], "Completed")

    def test_extra_grant_is_independent(self):
        key = "Bank.appB"
        self.case["extra"][key] = ["Which rights does the second app have?", "P2", "Check the grant."]
        with self.assertRaises(ValueError):
            r.plan(self.case)
        self.case["answers"][key] = ["unverified", "Checked bank settings but grant scope was missing", *r.INCONCLUSIVE]
        self.case["history"] = [dict(confirmed("Bank.dataSharing"), id=key)]
        self.assertEqual(rows(self.case)[key]["state"], "unverified")
        self.case["history"].append(confirmed(key))
        self.assertEqual(rows(self.case)[key]["state"], "verified")
        self.assertEqual(rows(self.case)["Bank.dataSharing"]["state"], "gap")

    def test_subject_view_preserves_dates_and_scopes(self):
        self.case["work"]["Bank.alerts"] = {"review": "2026-05-15"}
        self.case["work"]["Fund.acatsNotice"] = {"review": "2026-05-14"}
        self.case["history"] = [confirmed("Bank.alerts"), event("Bank.alerts", "failed", "test", "2026-05-13")]
        out = StringIO()
        with redirect_stdout(out):
            r.resume(self.case, "2026-05-20", subject="Bank")
        view = out.getvalue()
        self.assertIn("Last verified · 2026-05-03", view)
        self.assertIn("failed · Overdue · 2026-05-15", view)
        self.assertIn("outside this view · 1", view)
        self.assertNotIn("Fund.", view)
        with self.assertRaises(ValueError):
            r.resume(self.case, "2026-05-20", subject="bank")
        del self.case["answers"]["A.idMeHistory"]
        with self.assertRaises(ValueError):
            r.resume(self.case, "2026-05-20", subject="Bank")

    def test_v2_restore_and_upgrade_with_pending_work(self):
        old = self.case
        old["version"] = 2
        old["answers"] = {k: old["answers"][k] for k in r.questions(old)}
        old["history"] = [event("Fund.transfers", "submitted"), event("Bank.signIn", "verified", "test")]
        old["work"]["Fund.transfers"] = {"review": "2026-05-25"}
        old_format(old, 2)
        saved, restored, new = (self.base / name for name in ("v2", "working", "v4"))
        r.checkpoint(old, saved, "2026-05-11")
        before = json.loads((saved / "case.json").read_bytes())
        (self.base / "tabs.json").write_text(json.dumps(sheet.encode_native(saved)))
        sheet.decode(self.base, self.base / "pair")
        r.restore(before, self.base / "pair", restored)
        r.upgrade(json.loads((restored / "case.json").read_bytes()), new)
        current = json.loads((new / "case.json").read_bytes())
        self.assertEqual(current["version"], 4)
        self.assertFalse(current["confirmed"])
        self.assertEqual(old_format(copy.deepcopy(current), 2), dict(before, confirmed=False))
        reconcile_fixture(current)
        self.assertNotIn("Bank.authentication", current["answers"])
        self.assertIn("Bank.signIn", current["answers"])
        for key in r.questions(current):
            current["answers"].setdefault(key, ["gap", "Missing protection in simulation", *r.NO_CHECK])
        with self.assertRaises(ValueError):
            r.plan(current)
        current["confirmed"] = True
        self.case = current
        view = self.progress("2026-05-26")
        self.assertEqual(view["Fund.transfers"]["timing"], "Overdue")
        self.assertEqual(view["Bank.authentication"]["state"], "gap")
        self.assertEqual(view["Bank.signIn"]["state"], "verified")
        self.assertEqual(view["Fund.transfers"]["queue"], "Follow up")
        self.assertEqual(before, json.loads((saved / "case.json").read_bytes()))
        old["extra"]["Fund.acatsFull"] = ["Custom topic?", "P1", "Check this."]
        with self.assertRaisesRegex(ValueError, "custom ID"):
            r.upgrade(old, self.base / "conflict")
