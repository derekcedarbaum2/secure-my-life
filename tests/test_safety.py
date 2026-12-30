"""Offline regressions for intake, evidence, authority and plan ordering."""
import unittest

from test_review import event, fixture, r, rows


class IntakeAndEvidence(unittest.TestCase):
    def setUp(self):
        self.case = fixture()

    def test_punctuated_nonanswers_block_planning(self):
        for note in ("I don’t know.", "Not sure yet.", "unknown!"):
            for state in ("reported", "unverified"):
                with self.subTest(note=note, state=state):
                    self.case["answers"]["T.equifax"] = [state, note, *(r.INCONCLUSIVE if state == "unverified" else r.NO_CHECK)]
                    with self.assertRaises(ValueError):
                        r.plan(self.case)

    def test_unresolved_authority_blocks_even_confirmed_intake(self):
        self.case["answers"]["home.scope"] = [
            "unverified", "Checked delegation records but authority remains unclear", *r.INCONCLUSIVE
        ]
        with self.assertRaises(ValueError):
            r.plan(self.case)

    def test_checked_but_inconclusive_evidence_stays_open(self):
        key = "T.equifax"
        note = "Checked the records and found a receipt but no freeze confirmation"
        self.case["answers"][key] = ["unverified", note, *r.INCONCLUSIVE]
        row = rows(self.case)[key]
        self.assertEqual((row["state"], row["priority"]), ("unverified", "P2"))
        self.assertIn(note, row["evidence"])

    def test_pending_requests_suppress_stale_work_instructions(self):
        key = "T.equifax"
        stale = "Mail another freeze request immediately"
        self.case["work"][key] = {"action": stale}
        for state in ("submitted", "delivered", "waiting"):
            with self.subTest(state=state):
                self.case["history"].append(event(key, state))
                row = rows(self.case)[key]
                self.assertEqual((row["state"], row["priority"]), (state, "P2"))
                self.assertNotIn(stale, row["action"])
                self.assertRegex(row["action"].lower(), r"check|confirm|follow up|track|status")

    def test_prior_confirmation_cannot_close_a_new_gap(self):
        key = "A.equifax"
        self.case["answers"][key] = ["gap", "Freeze removed since the prior confirmation", *r.NO_CHECK]
        confirmation = event(key, "verified", "provider")
        confirmation["note"] = "Bureau confirmed the freeze is active for this person"
        self.case["history"].append(confirmation)
        self.assertEqual(rows(self.case)[key]["priority"], "Verified")
        confirmation["date"] = "2026-04-30"  # Before the current intake.
        try:
            row = rows(self.case)[key]
        except ValueError:
            return  # Blocking until the conflict is reconciled is also safe.
        self.assertEqual((row["state"], row["priority"]), ("gap", "P2"))
        self.assertIn(self.case["answers"][key][1], row["evidence"])

    def test_provider_receipt_is_not_verification(self):
        key = "T.equifax"
        receipt = event(key, "delivered", "provider")
        receipt["note"] = "Delivery receipt only"
        self.case["history"].append(receipt)
        self.assertEqual(rows(self.case)[key]["state"], "delivered")
        receipt.update(state="verified", attempt="checked", evidence="obtained")
        for note in ("Delivery receipt only", "Freeze not active", "Provider acknowledged submission only"):
            receipt["note"] = note
            row = rows(self.case)[key]
            self.assertEqual((row["state"], row["priority"]), ("unverified", "P2"))

    def test_withdrawn_authority_requires_reconfirmation(self):
        self.case["history"].append(event("home.scope", "reopened"))
        self.case["history"][0]["note"] = "Authority withdrawn"
        with self.assertRaises(ValueError):
            r.plan(self.case)
        reconfirmed = event("home.scope", "reported")
        reconfirmed["note"] = "Scope reconfirmed"
        self.case["history"].append(reconfirmed)
        self.assertEqual(rows(self.case)["home.scope"]["state"], "reported")

    def test_request_guard_survives_timeout_and_resume(self):
        key = "T.equifax"
        self.case["work"][key] = {"action": "Mail a duplicate packet."}
        for stage in ("failed", "open", "deferred", "reopened", "reported"):
            with self.subTest(stage=stage):
                self.case["history"] = [event(key, "submitted"), event(key, stage)]
                self.case["history"][1]["note"] = "Portal timed out."
                self.assertIn("Check the existing request", rows(self.case)[key]["action"])

    def test_freeze_confirmation_must_match(self):
        key = "T.equifax"
        confirmation = event(key, "verified", "provider")
        self.case["history"] = [confirmation]
        for note in ("No provider confirmed active freeze.", "Wrong provider confirmed active freeze.",
                     "Freeze active for A.equifax", "Experian confirmed active freeze for T",
                     "We couldn’t confirm an active freeze.", "Freeze active for T.transunion",
                     "Bureau confirmed active freeze for A", "Request acknowledged"):
            with self.subTest(note=note):
                confirmation["note"] = note
                self.assertEqual(rows(self.case)[key]["state"], "unverified")
        for note in ("Freeze active for T.equifax", "The freeze is active, no further action required."):
            confirmation["note"] = note
            self.assertEqual(rows(self.case)[key]["state"], "verified")

    def test_negative_test_is_not_verification(self):
        failure = event("A.email", "verified", "test")
        self.case["history"].append(failure)
        for note in ("Recovery test failed.", "Recovery test did not work."):
            failure["note"] = note
            self.assertEqual(rows(self.case)["A.email"]["state"], "unverified")

    def test_owner_withdrew_consent(self):
        self.case["answers"]["home.scope"] = ["reported", "Owner withdrew consent.", *r.NO_CHECK]
        with self.assertRaises(ValueError):
            r.plan(self.case)

    def test_uncertain_submission_with_no_receipt(self):
        key = "T.equifax"
        failure = event(key, "failed")
        failure["note"] = "Portal timed out after sending request."
        self.case["history"] = [failure]
        self.case["work"][key] = {"action": "Send the packet again."}
        self.assertNotIn("Send the packet", rows(self.case)[key]["action"])

    def test_newer_claim_supersedes_older_verification(self):
        key = "A.email"
        self.case["answers"][key] = ["reported", "Owner changed the recovery device", *r.NO_CHECK]
        self.case["history"] = [event(key, "verified", "test", "2026-04-30")]
        row = rows(self.case)[key]
        self.assertEqual(row["state"], "reported")
        self.assertIn("changed the recovery device", row["evidence"])

    def test_restricted_open_work_cannot_be_reassigned(self):
        for key, owner in (("Work.patch", "administrator only"), ("B.support", "owner only")):
            with self.subTest(key=key):
                case = fixture()
                case["answers"][key] = ["gap", "Responsible party needs a separate review", *r.NO_CHECK]
                self.assertEqual(rows(case)[key]["owner"], owner)
                case["work"][key] = {"owner": "A"}
                with self.assertRaises(ValueError):
                    r.plan(case)


class Prerequisites(unittest.TestCase):
    def setUp(self):
        self.case = fixture()
        self.case["answers"]["A.vault"] = ["gap", "No backup sign-in method", *r.NO_CHECK]
        self.case["work"]["A.email"] = {"requires": "A.vault"}

    def test_prerequisite_precedes_dependent_in_same_tier(self):
        ids = [row["id"] for row in r.plan(self.case)]
        self.assertLess(ids.index("A.vault"), ids.index("A.email"))

    def test_lower_priority_prerequisite_is_promoted(self):
        self.case["work"]["A.vault"] = {"priority": "P3"}
        plan = r.plan(self.case)
        ids = [row["id"] for row in plan]
        self.assertLess(ids.index("A.vault"), ids.index("A.email"))
        for key in ("A.vault", "A.email"):
            self.assertEqual(plan[ids.index(key)]["priority"], "P1")

    def test_abbreviations_are_prose(self):
        self.case["work"]["A.email"]["requires"] = "U.S. provider, e.g. login approval"
        self.assertIn("A.email", rows(self.case))

    def test_bracketed_ids_and_reopened_chain(self):
        self.case["work"]["A.email"]["requires"] = "After [A.vault] and [Phone.lock]"
        self.case["work"]["A.vault"] = {"requires": "A.carrier", "priority": "P3"}
        self.case["history"] = [event("A.email", "verified", "test"),
                                event("A.vault", "verified", "test"), event("A.carrier", "reopened")]
        plan = rows(self.case)
        ids = list(plan)
        self.assertLess(ids.index("A.carrier"), ids.index("A.vault"))
        self.assertLess(ids.index("A.vault"), ids.index("A.email"))
        for key in ("A.carrier", "A.vault", "A.email"):
            self.assertEqual((plan[key]["state"], plan[key]["priority"]), ("reopened", "P1"))

    def test_prerequisite_repair_requires_fresh_dependent_check(self):
        self.case["history"] = [event("A.email", "verified", "test"),
                                event("A.vault", "reopened"), event("A.vault", "verified", "test")]
        self.assertEqual(rows(self.case)["A.email"]["state"], "reopened")
        self.case["history"].append(event("A.email", "verified", "test"))
        self.assertEqual(rows(self.case)["A.email"]["state"], "verified")

    def test_cycle_blocks_plan(self):
        self.case["work"]["A.vault"] = {"requires": "A.email"}
        with self.assertRaises(ValueError):
            r.plan(self.case)

    def test_missing_prerequisite_blocks_plan(self):
        self.case["work"]["A.email"]["requires"] = "A.missing"
        with self.assertRaises(ValueError):
            r.plan(self.case)


if __name__ == "__main__":
    unittest.main()
