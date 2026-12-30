"""Synthetic, offline regression tests. Never connect to household services."""
import csv
import json
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import unittest
from zipfile import ZipFile
from xml.etree import ElementTree as ET
import hashlib

ROOT = Path(__file__).resolve().parents[1]
SKILL = ROOT / "skills" / "secure-my-life"
sys.path.insert(0, str(SKILL / "scripts"))
import review as r


def subject(kind, label, owner="A", state="CA", access="authorized"):
    scope = "limited" if access == "plan-only" else "confirmed"
    return dict(kind=kind, label=label, state=state, owner=owner, access=access, authority=scope, consent=scope)


def fixture():
    case = r.blank()
    case.update(date="2026-05-01", subjects={
        "A": subject("adult", "Adult A", access="self"),
        "T": subject("teen", "Teen T", access="guardian"),
        "B": subject("assisted", "Adult B", state="OR", access="plan-only"),
        "Phone": subject("mobile", "Android"),
        "TV": subject("tv", "Smart TV"),
        "Work": subject("computer", "Managed computer", access="managed"),
        "Biz": subject("business", "Online shop"),
        "Fund": subject("investment", "Retirement")
    })
    case["totals"] = {k: sum(s["kind"] == k for s in case["subjects"].values()) for k in r.KINDS}
    case["answers"] = {k: ["reported", "Synthetic fixture response", *r.NO_CHECK] for k in r.questions(case)}
    case["answers"]["A.ssa"] = ["reported", "Owner reports SSA dashboard access for A.ssa", *r.NO_CHECK]
    case["answers"]["T.equifax"] = ["unverified", "Delivery recorded without confirmation", *r.INCONCLUSIVE]
    case["answers"]["A.email"] = ["gap", "Only recovery phone is the primary phone", *r.NO_CHECK]
    case["confirmed"] = True
    return case


def event(key, status, source="owner", date="2026-05-03"):
    attempt, evidence = r.CHECKED if status == "verified" else r.NO_CHECK
    return dict(id=key, date=date, state=status, source=source, attempt=attempt, evidence=evidence,
                note="Bureau confirmed active freeze." if source == "provider" and status == "verified" else "Synthetic reply")


def old_format(case, version):
    case["version"] = version
    for sub in case["subjects"].values():
        del sub["authority"], sub["consent"]
    for entry in case["history"]:
        del entry["attempt"], entry["evidence"]
    case["answers"] = {k: case["answers"][k][:2] for k in r.questions(case)}
    return case


def reconcile_fixture(case):
    """Only for the fictional fixture, whose one inconclusive check we know."""
    for sub in case["subjects"].values():
        scope = "limited" if sub["access"] == "plan-only" else "confirmed"
        sub.update(authority=scope, consent=scope)
    for key, answer in case["answers"].items():
        if answer[2:] == list(r.UNRESOLVED):
            answer[2:] = r.INCONCLUSIVE if key == "T.equifax" else r.NO_CHECK


def rows(case):
    return {row["id"]: row for row in r.plan(case)}


class Review(unittest.TestCase):
    def setUp(self):
        self.case = fixture()

    def test_routes(self):
        questions = r.questions(self.case)
        self.assertIn("T.school", questions)
        self.assertNotIn("T.estate", questions)
        self.assertIn("T.drop", questions)
        self.assertEqual([k for k in questions if k.startswith("B.")], ["B.support"])
        self.assertIn("TV.viewing", questions)
        self.assertIn("TV.iot", questions)
        self.assertNotIn("TV.patch", questions)
        self.assertIn("Phone.patch", questions)
        self.assertIn("Biz.filings", questions)
        self.assertIn("Fund.investing", questions)
        self.assertNotIn("Fund.banking", questions)
        self.case["subjects"]["A"]["state"] = "TX"
        self.assertNotIn("A.drop", r.questions(self.case))
        with self.assertRaises(ValueError):
            r.plan(self.case)  # reconcile old jurisdiction before reusing the record

    def test_unanswered_blocks_every_topic(self):
        for key in list(self.case["answers"]):
            saved = self.case["answers"].pop(key)
            with self.subTest(key=key), self.assertRaises(ValueError):
                r.plan(self.case)
            self.case["answers"][key] = saved
        self.case["answers"]["home.scope"] = ["reported", "unknown", *r.NO_CHECK]
        with self.assertRaises(ValueError):
            r.plan(self.case)

    def test_inventory_and_confirmation(self):
        for k in r.KINDS:
            self.case["totals"][k] += 1
            with self.assertRaises(ValueError):
                r.plan(self.case)
            self.case["totals"][k] -= 1
        self.case["confirmed"] = False
        with self.assertRaises(ValueError):
            r.plan(self.case)

    def test_extra_needs_answer(self):
        self.case["extra"]["T.additional"] = ["Additional file?", "P2", "Ask provider."]
        with self.assertRaises(ValueError):
            r.plan(self.case)
        self.case["answers"]["T.additional"] = ["gap", "No request made", *r.NO_CHECK]
        self.assertEqual(rows(self.case)["T.additional"]["priority"], "P2")

    def test_evidence_scoped_and_reopened(self):
        self.case["history"].extend([event("T.equifax", "submitted"),
                                     event("T.equifax", "delivered"),
                                     event("A.equifax", "verified", "provider")])
        result = rows(self.case)
        self.assertEqual(result["A.equifax"]["priority"], "Verified")
        self.assertEqual(result["T.equifax"]["priority"], "P2")
        self.assertEqual(result["T.equifax"]["state"], "delivered")
        self.assertEqual(result["T.experian"]["state"], "reported")
        self.case["history"].append(event("A.equifax", "reopened", "provider"))
        self.assertEqual(rows(self.case)["A.equifax"]["priority"], "P2")
        self.assertEqual(len(self.case["history"]), 4)

    def test_fail_closed(self):
        for key, source in [("A.email", "owner"), ("T.equifax", "test"),
                            ("A.email", "agent"), ("Missing.id", "provider")]:
            self.case["history"] = [event(key, "verified", source)]
            with self.assertRaises(ValueError):
                r.plan(self.case)
        self.case["history"] = [event("A.email", "open"),
                                event("A.email", "verified", "test", "2026-05-02")]
        with self.assertRaises(ValueError):
            r.plan(self.case)

    def test_managed_and_planning(self):
        self.assertEqual(rows(self.case)["Work.patch"]["owner"], "administrator only")
        self.case["work"]["Work.patch"] = {"owner": "A"}
        with self.assertRaises(ValueError):
            r.plan(self.case)
        self.case["work"].clear()
        self.case["subjects"]["Phone"]["owner"] = "B"
        with self.assertRaises(ValueError):
            r.plan(self.case)

    def test_sort_and_close(self):
        self.assertEqual(r.plan(self.case)[0]["id"], "A.email")
        self.case["work"]["A.email"] = {"action": "Check recovery privately", "priority": "P2"}
        self.assertEqual(rows(self.case)["A.email"]["priority"], "P2")
        self.case["history"].append(event("A.email", "verified", "test"))
        self.assertNotIn("Check recovery privately", rows(self.case)["A.email"]["action"])

    def test_secret_hygiene_and_duplicates(self):
        for s in ["user" + "@" + "example.invalid", "private https://example.org/", "token=example",
                  "1" * 9, "hello\nworld"]:
            with self.assertRaises(ValueError):
                r.safe_text(s)
        with self.assertRaises(ValueError):
            json.loads('{"A":1,"A":2}', object_pairs_hook=r.unique)

    def test_new_resume_export(self):
        with tempfile.TemporaryDirectory() as tmp:
            case = Path(tmp) / "Hôme test"
            def run(operation, *args):
                return subprocess.run([sys.executable, "-B", str(SKILL / "scripts" / "review.py"),
                                       operation, str(case), *map(str, args)], cwd=tmp,
                                      capture_output=True, text=True)
            self.assertEqual(run("new").returncode, 0)
            self.assertEqual(run("pending").returncode, 2)
            self.assertEqual(run("plan").stdout, "")
            self.assertNotEqual(run("export", Path(tmp) / "empty").returncode, 0)
            self.assertFalse((Path(tmp) / "empty").exists())
            self.case["subjects"]["TV"]["label"] = "  =1+1"
            p = case / "case.json"
            payload = json.dumps(self.case)
            p.write_text(payload, encoding="utf-8")
            self.assertNotEqual(run("new").returncode, 0)
            self.assertEqual(run("pending").returncode, 0)
            self.assertIn("T.equifax", run("plan").stdout)
            out = Path(tmp) / "copies"
            self.assertEqual(run("export", out).returncode, 0)
            self.assertNotEqual(run("export", out).returncode, 0)
            self.assertEqual(p.read_text(encoding="utf-8"), payload)
            self.assertEqual(len(list(out.glob("*.csv"))), 4)
            with (out / "Plan.csv").open(encoding="utf-8-sig", newline="") as f:
                exported = list(csv.DictReader(f))
            self.assertEqual(len(exported), len(self.case["answers"]))
            self.assertIn("'  =1+1", {row["subject"] for row in exported})

    def test_private_paths(self):
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            (base / ".git").mkdir()
            for path in [base / "private", SKILL / "case", Path("relative"),
                         base.parent / "OneDrive" / "case"]:
                with self.assertRaises(ValueError):
                    r.private_path(str(path))

    def test_checked_but_unverified(self):
        key = "T.equifax"
        self.case["answers"][key] = ["unverified", "Checked letters privately, no confirmation", *r.INCONCLUSIVE]
        row = rows(self.case)[key]
        self.assertEqual((row["priority"], row["state"]), ("P2", "unverified"))
        self.assertIn("Confirm the current status", row["action"])
        self.case["answers"][key][1] = "skip"
        with self.assertRaises(ValueError):
            r.plan(self.case)

    def test_release_is_complete(self):
        sys.path.insert(0, str(ROOT))
        import package_skill
        with ZipFile(ROOT / "downloads" / "secure-my-life.zip") as release:
            expected = sorted("secure-my-life/" + p for p in package_skill.FILES)
            self.assertEqual(release.namelist(), expected)
            for path in expected:
                target = (SKILL.parent / path).resolve()
                self.assertIn(SKILL, target.parents)
                data = target.read_bytes()
                if target.suffix != ".xlsx":
                    data = data.replace(b"\r\n", b"\n")
                else:
                    self.assertEqual(hashlib.sha256(data).hexdigest(), package_skill.BLANK_TRACKER)
                self.assertEqual(release.read(path), data)
            with tempfile.TemporaryDirectory() as tmp:
                release.extractall(tmp)
                installed = Path(tmp) / "secure-my-life"
                case = Path(tmp) / "private"
                def run(cmd):
                    return subprocess.run([sys.executable, "-B", "scripts/review.py", cmd, str(case)],
                                          cwd=installed, capture_output=True)
                self.assertEqual(run("new").returncode, 0)
                self.assertEqual(run("pending").returncode, 2)
                self.assertEqual(run("plan").returncode, 1)

    def test_blank_tracker(self):
        with ZipFile(SKILL / "assets" / "tracker.xlsx") as book:
            tabs = ET.fromstring(book.read("xl/workbook.xml")).findall(".//{*}sheet")
            self.assertEqual([s.attrib["name"] for s in tabs],
                             "Review Totals Inventory Extra Answers Work History Plan Visits".split())
            for filename in book.namelist():
                self.assertTrue(filename.endswith((".xml", ".rels")))
                xml = ET.fromstring(book.read(filename))
                self.assertFalse(any(x.get("TargetMode") == "External" for x in xml.iter()))
                self.assertFalse(xml.findall(".//{*}f"))
            for i in range(1, 10):
                tree = ET.fromstring(book.read("xl/worksheets/sheet%d.xml" % i))
                self.assertIsNotNone(tree.find(".//{*}pane"))
                self.assertIsNotNone(tree.find(".//{*}dataValidation"))
                table = ET.fromstring(book.read("xl/tables/table%d.xml" % i))
                self.assertIsNotNone(table.find(".//{*}autoFilter"))
                if i in {7, 8}:
                    options = [set((e.text or "").strip('"').split(","))
                               for e in tree.findall(".//{*}formula1")]
                    self.assertTrue(any(set(r.STAGES) <= o for o in options))
                if i in {8, 9}:
                    self.assertEqual([c.get("name") for c in table.findall(".//{*}tableColumn")],
                                     r.FIELDS if i == 8 else ["date", "through"])
                if i > 2:
                    for row in tree.findall(".//{*}row")[1:]:
                        self.assertFalse("".join(row.itertext()).strip())

    def test_links_and_entrypoint(self):
        body = (SKILL / "SKILL.md").read_text(encoding="utf-8")
        self.assertTrue(body.startswith("---\nname: secure-my-life\ndescription: "))
        reached = set()
        def walk(p):
            if p in reached:
                return
            reached.add(p)
            self.assertTrue(p.is_file() and p.stat().st_size > 100, p)
            if p.suffix == ".md":
                for dest in re.findall(r"\]\(([^)]+)\)", p.read_text(encoding="utf-8")):
                    if dest.startswith("https://"):
                        continue
                    target = (p.parent / dest).resolve()
                    self.assertIn(SKILL, target.parents)
                    walk(target)
        walk(SKILL / "SKILL.md")
        expected = {p for p in SKILL.rglob("*") if p.suffix in {".md", ".py", ".xlsx"}}
        self.assertEqual(reached, expected)


if __name__ == "__main__":
    unittest.main()
