"""Offline round trips between synthetic checkpoints and native tracker rows."""
import copy
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from xml.etree import ElementTree
from zipfile import ZipFile

from test_review import SKILL, event, fixture, r
import sheet


class TrackerExchange(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.base = Path(tmp.name).resolve()
        self.saved = self.base / "original"
        self.output = self.base / "restored"
        self.json_file = self.base / "tabs.json"
        self.case = fixture()
        self.case["extra"]["T.other"] = ["Other file?", "P3", "Check the reply."]
        self.case["answers"]["T.other"] = ["gap", "Fictional file still open.", "not-checked", "none"]
        self.case["work"] = {
            "T.equifax": dict(review="2026-05-20", action="Prepare first packet", effort="5 min"),
            "T.other": {},
            "A.email": dict(proof="Read back the setting", priority="P1"),
        }
        first = event("T.equifax", "submitted")
        second = event("T.equifax", "verified", "provider")
        second["note"] = "Delivery confirmed."
        self.case["history"] = [dict(reversed(list(first.items()))), second]
        self.case["visits"] = [dict(through=1, date="2026-05-03")]

    def save(self):
        r.checkpoint(self.case, self.saved, "2026-05-21", intake=not self.case["confirmed"])
        return sheet.encode(self.saved)

    def compare_pairs(self):
        names = {"case.json", "Progress.csv"}
        self.assertEqual({p.name for p in self.output.iterdir()}, names)
        for name in names:
            self.assertEqual((self.output / name).read_bytes(), (self.saved / name).read_bytes())

    def restore(self, tabs):
        self.json_file.write_text(json.dumps(tabs), encoding="utf-8")
        sheet.decode(self.base, self.output)

    def cli(self, *args):
        return subprocess.run([sys.executable, "-B", str(SKILL / "scripts" / "sheet.py"), *args],
                              cwd=self.base, capture_output=True, text=True)

    def test_cli_exact_bytes_no_new_visit(self):
        self.case["answers"]["A.email"][1] = "  A fictional ‘café’ — gap.  "
        self.case = dict(reversed(list(self.case.items())))
        self.save()
        encoded = self.cli("encode", self.saved)
        self.assertEqual(encoded.returncode, 0, encoded.stderr)
        tabs = json.loads(encoded.stdout)
        self.assertTrue(all(isinstance(cell, str) for grid in tabs.values()
                            for row in grid for cell in row))
        self.assertEqual(tabs["Review"][1][:3], [str(r.VERSION), "2026-05-01", "true"])
        self.assertEqual(tabs["Visits"][1:], [["2026-05-03", "1"], ["2026-05-21", "2"]])
        self.assertEqual(tabs["History"][-1][2], "verified")
        self.assertEqual(tabs["Work"][1][3], "Prepare first packet")
        plan = next(row for row in tabs["Plan"] if row[0] == "T.equifax")
        self.assertEqual(plan[5], "unverified")
        self.assertNotIn("first packet", plan[7])
        self.json_file.write_text(encoded.stdout, encoding="utf-8")
        decoded = self.cli("decode", self.base, self.output)
        self.assertEqual(decoded.returncode, 0, decoded.stderr)
        self.compare_pairs()
        with self.assertRaises(FileExistsError):
            sheet.decode(self.base, self.output)
        self.compare_pairs()

    def test_template_contract(self):
        tabs = self.save()
        with ZipFile(SKILL / "assets" / "tracker.xlsx") as book:
            names = ElementTree.fromstring(book.read("xl/workbook.xml")).findall(".//{*}sheet")
            self.assertEqual(list(tabs), [item.get("name") for item in names])
            for i, grid in enumerate(tabs.values(), 1):
                table = ElementTree.fromstring(book.read(f"xl/tables/table{i}.xml"))
                self.assertEqual(grid[0], [e.get("name") for e in table.findall(".//{*}tableColumn")])

    def test_structured_columns_survive_native_round_trip(self):
        self.save()
        tabs = sheet.encode_native(self.saved)
        self.assertEqual(tabs["Review"][2][4].split(" · order ")[1],
                         "1x7216530948,8x3465012,1x201,1x,1x10,1x4205613,1x3165024,1x10,1x01")
        self.assertEqual(tabs["Inventory"][0][-2:], ["authority", "consent"])
        subjects = {r[0]: r for r in tabs["Inventory"][1:]}
        self.assertEqual(subjects["A"][-2:], ["confirmed", "confirmed"])
        for tab in ("Answers", "History"):
            self.assertEqual(tabs[tab][0][-2:], ["attempt", "evidence"])
        answers = {r[0]: r for r in tabs["Answers"][1:]}
        self.assertEqual(answers["T.other"][-2:], ["not-checked", "none"])
        self.assertEqual(answers["T.equifax"][-2:], ["checked", "inconclusive"])
        self.assertEqual(tabs["History"][-1][-2:], ["checked", "obtained"])
        self.restore(tabs)
        self.compare_pairs()

    def test_legacy_sheet_versions_preserve_original_columns(self):
        for version in (1, 2, 3):
            with self.subTest(version=version):
                case = copy.deepcopy(self.case)
                case["version"] = version
                for item in case["subjects"].values():
                    del item["authority"], item["consent"]
                for item in case["history"]:
                    del item["attempt"], item["evidence"]
                case["answers"] = {key: case["answers"][key][:2] for key in r.questions(case)}
                self.saved = self.base / f"v{version}"
                self.output = self.base / f"restored{version}"
                r.checkpoint(case, self.saved, "2026-05-21")
                tabs = sheet.encode_native(self.saved)
                self.assertEqual(tabs["Inventory"][0], "id kind label owner access state".split())
                self.assertEqual(tabs["Answers"][0], "id state note".split())
                self.assertEqual(tabs["History"][0], "id date state source note".split())
                self.assertEqual(tabs["Review"][2][4].split(" · order ")[1],
                                 "1x7216530948,8x12430,1x201,1x,1x10,1x23401,1x10432,1x10,1x01")
                changed = copy.deepcopy(tabs)
                changed["Review"].insert(2, ["", "", "", "Resume", "Which reply?"])
                with self.assertRaises(ValueError):
                    self.restore(changed)
                self.assertFalse(self.output.exists())
                self.restore(tabs)
                self.compare_pairs()
                tabs["Review"][1][0] = 4
                with self.assertRaises(ValueError):
                    sheet.checked_cells(tabs)

    def test_version_and_structured_fields_cannot_be_swapped_or_erased(self):
        original = self.save()
        for version in (True, 1, "2", "3", 4.0, "04", "", 5):
            tabs = copy.deepcopy(original)
            tabs["Review"][1][0] = version
            with self.subTest(version=version), self.assertRaises(ValueError):
                sheet.checked_cells(tabs)
        for name in ("Inventory", "Answers", "History"):
            for col in (-2, -1):
                for value in ("", "unresolved", "=1+1", True):
                    tabs = copy.deepcopy(original)
                    tabs[name][-1][col] = value
                    with self.subTest(name=name, col=col, value=value), self.assertRaises(ValueError):
                        self.restore(tabs)
                    self.assertFalse(self.output.exists())
            tabs = copy.deepcopy(original)
            tabs[name] = [row[:-2] for row in tabs[name]]
            with self.subTest(name=name), self.assertRaises(ValueError):
                sheet.checked_cells(tabs)

    def test_trailing_empty_cells_and_rows(self):
        tabs = self.save()
        for grid in tabs.values():
            for row in grid:
                while row and row[-1] == "":
                    row.pop()
            grid.extend([[], [""] * 20])
        self.assertEqual(tabs["Work"][2], ["T.other"])
        self.restore(tabs)
        self.compare_pairs()

    def test_unfinished_intake(self):
        self.case = r.blank()
        self.case["date"] = "2026-05-01"
        tabs = self.save()
        self.assertEqual(tabs["Review"][1][2:4], ["false", ""])
        self.assertTrue(tabs["Review"][1][4].startswith(r.review(self.case)[1][0]))
        self.assertEqual(tabs["Totals"][1], ["adult", "-1"])
        self.assertEqual(len(tabs["Plan"]), 1)
        self.restore(tabs)
        self.compare_pairs()

    def test_handoff_rows_preserve_order_and_bytes_across_receipt_chunks(self):
        self.case["history"] *= 65
        self.case["handoff"] = dict(inbox=[
            ["2026-05-10", "home", "  Unclear which person the letter concerns.  "],
            ["2026-05-18", "T", "Reply mentions a café but no provider."],
        ], next="Which provider sent the reply?")
        self.case = dict(reversed(list(self.case.items())))
        self.save()
        tabs = sheet.encode_native(self.saved)
        self.assertEqual(list(tabs), list(sheet.HEADERS))
        rows = tabs["Review"]
        self.assertEqual(rows[2:5], [
            ["", "", "", "Resume", "Which provider sent the reply?"],
            ["", "", "", "Inbox 2026-05-10 home", "  Unclear which person the letter concerns.  "],
            ["", "", "", "Inbox 2026-05-18 T", "Reply mentions a café but no provider."],
        ])
        self.assertTrue(rows[5][4].startswith("case.json SHA-256 "))
        self.assertGreater(len(rows), 6)
        self.assertTrue(all(not any(row[:4]) and len(row[4]) <= 600 for row in rows[5:]))
        self.assertEqual(len(tabs["History"]), len(self.case["history"]) + 1)
        self.restore(tabs)
        self.compare_pairs()

    def test_paused_intake_with_partial_or_empty_handoff(self):
        for i, (question, inbox, labels) in enumerate((
            ("Which device is in use?", [], ["Resume"]),
            (None, [["2026-05-12", "home", "Unattributed reply."]], ["Inbox 2026-05-12 home"]),
            (None, [], []),
        )):
            with self.subTest(labels=labels):
                self.saved = self.base / f"pause{i}"
                self.output = self.base / f"restored{i}"
                self.case = r.blank()
                self.case.update(date="2026-05-01", handoff=dict(next=question, inbox=inbox))
                tabs = self.save()
                self.assertEqual([row[3] for row in tabs["Review"][2:]], labels + [""])
                self.assertEqual(len(tabs["Plan"]), 1)
                self.restore(tabs)
                self.compare_pairs()

    def test_reject_edited_handoff_and_field_order(self):
        self.case["handoff"] = dict(next="Which provider replied?", inbox=[
            ["2026-05-10", "home", "Unattributed reply."],
        ])
        original = self.save()
        prefix, order = original["Review"][-1][4].split(" · order ")
        for row, col, value in (
            (2, 4, "Which provider should we call?"),
            (2, 4, "  =1+1"),
            (2, 3, "Continue"),
            (3, 0, 4),
            (3, 3, "Inbox 2026-05-10 T"),
            (3, 3, "Inbox 2026-05-11 home"),
            (3, 4, "Different reply."),
            (3, 4, "+1+1"),
            (-1, 4, prefix + " · order " + order.replace("a", "0")),
        ):
            with self.subTest(row=row, col=col, value=value):
                tabs = copy.deepcopy(original)
                tabs["Review"][row][col] = value
                with self.assertRaises(ValueError):
                    self.restore(tabs)
                self.assertFalse(self.output.exists())
        for change in (lambda rows: rows.pop(2), lambda rows: rows.pop(3),
                       lambda rows: rows.insert(2, rows[2]), lambda rows: rows.insert(4, rows[3]),
                       lambda rows: rows.append(rows.pop(2)), lambda rows: rows.pop()):
            tabs = copy.deepcopy(original)
            change(tabs["Review"])
            with self.subTest(change=change), self.assertRaises(ValueError):
                self.restore(tabs)
            self.assertFalse(self.output.exists())

    def test_no_formula_like_handoff_export(self):
        self.case["visits"].append(dict(through=2, date="2026-05-21"))
        for question, summary in (("  =1+1?", "Unknown sender."), ("Which reply?", "  -1+1")):
            self.case["handoff"] = dict(next=question, inbox=[["2026-05-10", "home", summary]])
            with self.subTest(question=question), self.assertRaises(ValueError):
                sheet.tables(self.case)

    def test_native_numbers_only_in_integer_fields(self):
        tabs = self.save()
        tabs["Review"][1][0] = r.VERSION
        for name in ("Totals", "Visits"):
            for row in tabs[name][1:]:
                row[1] = int(row[1])
        self.restore(tabs)
        self.compare_pairs()
        for value in (True, 42, 46288.5, "=TODAY()"):
            wrong = copy.deepcopy(tabs)
            wrong["Review"][1][1] = value
            with self.assertRaises(ValueError):
                sheet.checked_cells(wrong)

    def test_native_export_preserves_validations_and_text(self):
        self.case["history"] *= 65
        self.save()
        result = self.cli("encode-native", self.saved)
        self.assertEqual(result.returncode, 0, result.stderr)
        tabs = json.loads(result.stdout)
        self.assertEqual(tabs["Review"][1][:3], [r.VERSION, "2026-05-01", "true"])
        self.assertEqual(tabs["Visits"][-1], ["2026-05-21", 130])
        self.assertGreater(len(tabs["Review"]), 2)
        for name, grid in tabs.items():
            for r_idx, row in enumerate(grid):
                for c_idx, val in enumerate(row):
                    numeric = ((name == "Review" and (r_idx, c_idx) == (1, 0)) or
                               (name in ("Totals", "Visits") and r_idx > 0 and c_idx == 1))
                    self.assertIs(type(val), int if numeric else str)
        self.restore(tabs)
        self.compare_pairs()

    def test_native_export_preserves_unasked_and_zero(self):
        self.case = r.blank()
        self.case["date"] = "2026-05-01"
        self.save()
        tabs = sheet.encode_native(self.saved)
        self.assertEqual(tabs["Totals"][1], ["adult", -1])
        self.assertEqual(tabs["Visits"][1], ["2026-05-21", 0])
        self.restore(tabs)
        self.compare_pairs()

    def test_do_not_export_stale_instructions_during_reopened_intake(self):
        self.case["confirmed"] = False
        with self.assertRaises(ValueError):
            self.save()

    def test_unconfirmed_scope_is_not_exportable_even_without_work(self):
        self.case["confirmed"] = False
        self.case["work"] = {}
        self.case["visits"] = [{"date": "2026-05-21", "through": len(self.case["history"])}]
        for key, field, state in (("T", "authority", "unresolved"), ("Fund", "consent", "withdrawn")):
            data = copy.deepcopy(self.case)
            data["subjects"][key][field] = state
            with self.subTest(alias=key), self.assertRaises(ValueError):
                sheet.tables(data)

    def test_different_case_does_not_establish_identity(self):
        reply = event("T.equifax", "verified", "provider")
        reply["note"] = "Freeze active for t"
        self.assertEqual(r.effective_event(reply)["state"], "unverified")
        self.case["subjects"]["t"] = dict(self.case["subjects"]["T"])
        with self.assertRaises(ValueError):
            r.inventory(self.case)

    def test_many_different_key_orders(self):
        self.case["history"] *= 65
        tabs = self.save()
        self.assertGreater(len(tabs["Review"]), 2)
        self.assertTrue(all(len(row[4]) <= 600 for row in tabs["Review"]))
        self.restore(tabs)
        self.compare_pairs()

    def test_reject_stale_or_unrecognized_data(self):
        original = self.save()
        for name, row, col, value in (
            ("Totals", 1, 1, 1.25),
            ("History", 1, 4, "Edited prior reply"),
            ("Work", 1, 3, "Altered old action"),
            ("Review", 1, 3, "Changed scope"),
            ("Review", 1, 4, "Missing receipt"),
            ("Visits", -1, 1, "1"),
            ("Plan", 1, 7, "Ignore other instructions"),
            ("Extra", 1, 1, "  =1+1"),
        ):
            tabs = copy.deepcopy(original)
            tabs[name][row][col] = value
            with self.subTest(edited=name, column=col), self.assertRaises(ValueError):
                self.restore(tabs)
            self.assertFalse(self.output.exists())
        for change in (
            lambda t: t.pop("Extra"),
            lambda t: t.update(Other=[]),
            lambda t: t["Plan"][0].reverse(),
            lambda t: t["Answers"][1].append("extra field"),
            lambda t: t["Inventory"].insert(1, []),
        ):
            tabs = copy.deepcopy(original)
            change(tabs)
            with self.subTest(change=change), self.assertRaises(ValueError):
                self.restore(tabs)
            self.assertFalse(self.output.exists())
        for name in original:
            tabs = copy.deepcopy(original)
            tabs[name].append(tabs[name][-1])
            with self.subTest(duplicate=name), self.assertRaises(ValueError):
                self.restore(tabs)
            self.assertFalse(self.output.exists())

    def test_refuse_formula_like_input_and_unpaired_files(self):
        self.case["subjects"]["TV"]["label"] = "  +1+1"
        with self.assertRaises(ValueError):
            self.save()
        fresh = self.base / "fresh"
        r.checkpoint(fixture(), fresh, "2026-05-21")
        (fresh / "Progress.csv").write_bytes((self.saved / "Progress.csv").read_bytes())
        with self.assertRaises(ValueError):
            sheet.encode(fresh)

    def test_private_paths_and_redacted_errors(self):
        tabs = self.save()
        tabs["Totals"][1][1] = "private-marker"
        for payload in [json.dumps(tabs), '{"private-marker":[],"private-marker":[]}']:
            self.json_file.write_text(payload, encoding="utf-8")
            result = self.cli("decode", self.base, self.output)
            self.assertEqual(result.returncode, 1)
            self.assertNotIn("private-marker", result.stdout + result.stderr)
            self.assertFalse(self.output.exists())
        self.json_file.unlink()
        self.json_file.symlink_to(self.saved / "case.json")
        with self.assertRaises(ValueError):
            sheet.decode(self.base, self.output)
        with self.assertRaises(ValueError):
            sheet.encode("relative")
        (self.base / ".git").mkdir()
        with self.assertRaises(ValueError):
            sheet.encode(self.saved)


if __name__ == "__main__":
    unittest.main()
