"""Rehearse offline device changes using a reviewed ZIP and the output of six_months.py."""
import argparse
import csv
import json
from pathlib import Path
import re
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory

sys.dont_write_bytecode = True
from six_months import command, read_case, unpack, write_case


DAY = "2026-06-06"
REPLY = "Broker says transfers are covered. Still need confirmation of the type."
QUESTION = "Did the broker explicitly mention partial outbound transfers?"
NOTE = "Parent received an email from directory B. The listing may still be visible."
NEXT = "Is the original directory B listing still visible when signed out?"


def cli(skill, script, *args, status=0):
    # Both scripts import review.py from the extracted scripts directory.
    result = subprocess.run([sys.executable, "-E", "-s", "-B", "-X", "utf8", "scripts/" + script,
                             *map(str, args)], cwd=skill, capture_output=True, encoding="utf-8", timeout=30)
    assert result.returncode == status and "Traceback" not in result.stderr, (script, args[0], result.stderr)
    return result.stdout.strip()


def pair(folder):
    assert {p.name for p in folder.iterdir()} == {"case.json", "Progress.csv"}
    return {p.name: p.read_bytes() for p in folder.iterdir()}


def transfer(release, sender, saved, destination, stale=None):
    original = pair(saved)
    outgoing = sender.parent / "outgoing"
    phrase = cli(sender, "transfer.py", "pack", saved, outgoing)
    assert len(phrase.splitlines()) == 1 and phrase == cli(sender, "transfer.py", "ticket", saved)
    ticket = re.search(r"\bsave ([0-9a-f]{12})\b", phrase)
    assert ticket and {p.name for p in outgoing.iterdir()} == {"Continue.json"}
    expected = ticket.group(1)

    receiver = unpack(release, destination)
    packet = destination / "Continue.json"
    shutil.copyfile(outgoing / packet.name, packet)
    restored, working = destination / "pair", destination / "working"
    if stale is not None:
        assert stale != expected
        cli(receiver, "transfer.py", "unpack", packet, restored, "--expect", stale, status=1)
        assert not restored.exists(), "A stale ticket published a checkpoint"
    cli(receiver, "transfer.py", "unpack", packet, restored, "--expect", expected)
    assert pair(saved) == original == pair(restored), "Transfer changed a saved pair"
    command(receiver, "restore", restored, working)
    assert (working / "case.json").read_bytes() == original["case.json"], "Restore added or changed a visit"
    return receiver, working, expected


def save_notes(skill, working, handoff):
    case = read_case(working)
    case["handoff"] = handoff
    write_case(working, case)
    saved = skill.parent / "saved"
    command(skill, "checkpoint", working, saved, "--as-of", DAY)
    visit = dict(date=DAY, through=len(case["history"]))
    assert read_case(saved) == dict(case, visits=[*case["visits"], visit])
    with (saved / "Progress.csv").open(encoding="utf-8-sig", newline="") as stream:
        rows = {row["id"]: row for row in csv.DictReader(stream)}
    partial = rows["OldPlan.acatsPartial"]
    assert (partial["state"], partial["queue"], partial["timing"], partial["evidence_status"]) == (
        "response", "Follow up", "Overdue", "inconclusive")
    assert rows["OldPlan.acatsFull"]["queue"] == "Completed"
    return saved


def check_in(release, may, root):
    initial = read_case(may)
    phone = unpack(release, root / "phone")
    working = phone.parent / "working"
    command(phone, "restore", may, working)
    opening = command(phone, "resume", working, "--as-of", DAY)
    assert may.name in opening and "OldPlan.acatsPartial" in opening
    plan = command(phone, "plan", working)
    first = save_notes(phone, working, dict(next=QUESTION, inbox=[[DAY, "OldPlan", REPLY]]))

    desktop, working, ticket = transfer(release, phone, first, root / "desktop")
    resumed = command(desktop, "resume", working, "--as-of", DAY)
    assert QUESTION in resumed and any(REPLY in line and "unverified" in line for line in resumed.splitlines())
    assert command(desktop, "plan", working) == plan
    handoff = read_case(working)["handoff"]
    handoff["inbox"].append([DAY, "Parent", NOTE])
    handoff["next"] = NEXT
    second = save_notes(desktop, working, handoff)

    phone, working, _ = transfer(release, desktop, second, root / "new-phone", stale=ticket)
    resumed = command(phone, "resume", working, "--as-of", DAY)
    assert all(text in resumed for text in (REPLY, NOTE, NEXT)) and QUESTION not in resumed
    assert command(phone, "plan", working) == plan
    # Only the two explicit saves count. Neither unmatched reply is evidence.
    visit = dict(date=DAY, through=len(initial["history"]))
    assert read_case(working) == dict(initial, handoff=handoff, visits=[*initial["visits"], visit, visit])
    tabs = cli(phone, "sheet.py", "encode-native", phone.parent / "pair")
    assert {NEXT, NOTE, REPLY} <= {row[-1] for row in json.loads(tabs)["Review"]}
    (root / "tabs.json").write_text(tabs, encoding="utf-8")
    cli(phone, "sheet.py", "decode", root, root / "decoded")
    assert pair(root / "decoded") == pair(second)


def paused_intake(release, root):
    phone = unpack(release, root / "intake-phone")
    working, paused = phone.parent / "working", phone.parent / "paused"
    command(phone, "new", working)
    case = read_case(working)
    case["date"] = DAY
    case["answers"]["home.goals"] = ["reported", "Preserve access to family photos.", "not-checked", "none"]
    write_case(working, case)
    command(phone, "pause", working, paused, "--as-of", DAY)
    desktop, working, _ = transfer(release, phone, paused, root / "intake-desktop")
    assert read_case(working) == dict(case, visits=[dict(date=DAY, through=0)])
    assert "Intake incomplete" in command(desktop, "resume", working, "--as-of", DAY, status=2)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("release_zip", type=Path)
    parser.add_argument("six_months_results", type=Path)
    args = parser.parse_args()
    if not __debug__ or not args.release_zip.is_absolute() or not args.six_months_results.is_absolute():
        parser.error("Enable assertions and provide two absolute paths.")
    with TemporaryDirectory() as tmp:
        root = Path(tmp).resolve()
        check_in(args.release_zip, args.six_months_results / "2026-05-06", root)
        paused_intake(args.release_zip, root)
    print("Passed both device changes, stale ticket rejection, spreadsheet round trip and paused intake.")


if __name__ == "__main__":
    main()
