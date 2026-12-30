#!/usr/bin/env python3
"""Optional offline interview checker and plan renderer. No system changes or network."""
import argparse
import csv
import datetime as dt
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PEOPLE = "adult assisted child teen".split()
ITEMS = "email domain service mobile computer network tv iot bank payment investment insurance property business".split()
KINDS = PEOPLE + ITEMS
STATES = set(("AL AK AZ AR CA CO CT DE FL GA HI ID IL IN IA KS KY LA ME MD MA MI MN MS MO "
              "MT NE NV NH NJ NM NY NC ND OH OK OR PA RI SC SD TN TX UT VT VA WA WV WI WY "
              "DC AS GU MP PR VI").split())
GROUPS = {"person": PEOPLE, "grown": PEOPLE[:2], "minor": PEOPLE[2:],
          "device": ["mobile", "computer"], "connected": ["tv", "iot"],
          "money": ["bank", "investment", "payment"]}
STAGES = "open prepared submitted delivered waiting reported verified failed deferred declined reopened".split()
SOURCES = "owner observation provider test agent".split()
PRIORITIES = ["P1", "P2", "P3"]
EMPTY = {"", "?", "skip", "skipped", "unknown", "unsure", "later", "tbd", "pending",
         "not sure", "unanswered", "i don't know", "n/a", "none yet", "idk"}
FIELDS = "id priority subject owner topic state evidence action proof requires effort review".split()


def need(ok, message):
    if not ok:
        raise ValueError(message)


def unique(pairs):
    obj = {}
    for key, value in pairs:
        need(key not in obj, "Duplicate JSON key. Reconcile both versions.")
        obj[key] = value
    return obj


def blank():
    return dict(version=1, date=dt.date.today().isoformat(), confirmed=False,
                totals=dict.fromkeys(KINDS, -1), subjects={}, extra={},
                answers={}, work={}, history=[])


def safe_text(value):
    need(isinstance(value, str) and len(value) <= 600 and value.strip().lower() not in EMPTY,
         "Use a concrete single-line answer or leave the question open.")
    need(value.isprintable() and not re.search(
        r"@|https?://|!\[|<[^>]+>|(?:\d[ .()-]*){9}|(?:^|\s)(?:password|ssn|pin|secret|token|code)\s*[:=]",
        value, re.I), "Remove possible private identifiers, links, control characters or secrets.")


def clean(value):
    if isinstance(value, str):
        safe_text(value)
    elif isinstance(value, dict):
        for k, v in value.items():
            safe_text(k)
            clean(v)
    elif isinstance(value, list):
        for v in value:
            clean(v)


def rules():
    book = ROOT / "references" / "questions.md"
    rows = []
    for line in book.read_text(encoding="utf-8").splitlines():
        if not line.startswith("|") or line.startswith(("| Applies", "|---")):
            continue
        group, key, question, priority, action = [s.strip() for s in line.strip("|").split("|")]
        need(group in {*KINDS, *GROUPS, "CA", "home"} and priority in PRIORITIES,
             "Bad catalog group or priority.")
        rows.append((group, key, question, priority, action))
    need(len(rows) >= 43, "Incomplete question catalog.")
    return rows


def slot_id(value):
    return isinstance(value, str) and re.fullmatch(r"[A-Za-z][A-Za-z0-9_-]{0,23}", value)


def inventory(data):
    need(isinstance(data, dict) and data.keys() == blank().keys() and data["version"] == 1,
         "Expected the version 1 interview fields.")
    for field in ["subjects", "answers", "work", "extra", "totals"]:
        need(isinstance(data[field], dict), "Expected an object for " + field)
    need(isinstance(data["history"], list), "Expected an event list.")
    need(type(data["confirmed"]) is bool, "Confirmation must be true or false.")
    dt.date.fromisoformat(data["date"])
    clean(data)
    subjects = data["subjects"]
    people = {k for k, v in subjects.items() if v["kind"] in PEOPLE}
    missing = []
    if not any(subjects[p]["access"] == "self" for p in people):
        missing.append("Identify the person requesting the review.")
    for key, sub in subjects.items():
        need(slot_id(key) and key.lower() != "home" and sub["kind"] in KINDS,
             "Use a distinct subject ID and supported kind.")
        need(sub.keys() == {"kind", "label", "owner", "access", "state"}, "Check subject fields.")
        safe_text(sub["label"])
        need(sub["access"] in ("self", "authorized", "guardian", "plan-only", "managed"),
             "Check access scope.")
        need(sub["state"] in STATES and sub["owner"] in people, "Check US state and responsible person.")
        if sub["access"] == "self":
            need(key == sub["owner"] or key not in people, "Check self ownership.")
        if key not in people:
            need(subjects[sub["owner"]]["access"] != "plan-only",
                 "Exclude private assets for an absent planning-only person.")
    need(set(data["totals"]) == set(KINDS), "Review all inventory categories.")
    for kind, n in data["totals"].items():
        need(type(n) is int and n >= -1, "Counts must be whole numbers.")
        if n != sum(v["kind"] == kind for v in subjects.values()):
            missing.append("Confirm count and reconcile inventory for " + kind)
    return missing


def questions(data):
    result = {}
    catalog = rules()
    for key, sub in {"home": {"kind": "home"}, **data["subjects"]}.items():
        kind = sub["kind"]
        if kind in PEOPLE and sub["access"] == "plan-only":
            result[key + ".support"] = ("What help can be offered without account access?",
                                        "P2", "Offer a separate private session if wanted.")
            continue
        groups = {kind} | {g for g, members in GROUPS.items() if kind in members}
        if kind in PEOPLE and sub["state"] == "CA":
            groups.add("CA")
        for group, topic, prompt, priority, action in catalog:
            if group in groups:
                qid = key + "." + topic
                need(qid not in result, "Question collision.")
                result[qid] = (prompt, priority, action)
    for qid, row in data["extra"].items():
        subject, key = qid.split(".")
        need(subject in {"home", *data["subjects"]} and slot_id(key) and qid not in result,
             "Give each follow-up a unique subject and topic.")
        need(isinstance(row, list) and len(row) == 3 and row[1] in PRIORITIES, "Check the extra question format.")
        for s in row:
            safe_text(s)
        result[qid] = tuple(row)
    return result


def review(data):
    missing = inventory(data)
    qs = questions(data)
    answers, work = data["answers"], data["work"]
    need(set(answers) <= qs.keys() and set(work) <= answers.keys(),
         "Scope changed. Reconcile stale IDs and preserve prior history privately.")
    latest = {}
    for qid, answer in answers.items():
        need(isinstance(answer, list) and len(answer) == 2 and answer[0] in
             ("reported", "gap", "na", "unverified"), "Check answer state and note.")
        safe_text(answer[1])
        need(len(answer[1].strip()) >= 4, "Give a reason or precise observation.")
        if qid in ("home.scope", "home.goals"):
            need(answer[0] != "na", "Household goals and authority must be established.")
        if answer[0] == "na":
            need(qid not in work, "Resolve work on an inapplicable topic.")
    for qid, (question, _, _) in qs.items():
        if qid not in answers:
            missing.append(qid + "  " + question)
    if not data["confirmed"]:
        missing.append("Confirm the complete inventory and all applicable answers with the owner.")
    for event in data["history"]:
        need(set(event) == {"id", "date", "state", "source", "note"}, "Check event fields.")
        key = event["id"]
        need(key in answers and answers[key][0] != "na", "Unmatched event. Resolve attribution first.")
        need(event["state"] in STAGES and event["source"] in SOURCES, "Check event type.")
        safe_text(event["note"])
        when = dt.date.fromisoformat(event["date"])
        if key in latest:
            need(when >= dt.date.fromisoformat(latest[key]["date"]), "Order events by recording date.")
        if event["state"] == "verified":
            need(event["source"] in {"observation", "provider", "test"},
                 "Owner reports and agent attempts cannot verify an outcome.")
            if key.split(".")[1] in {"equifax", "experian", "transunion"}:
                need(event["source"] == "provider", "A freeze requires a matching bureau confirmation.")
        latest[key] = event
    return qs, missing, latest


def plan(data):
    qs, missing, latest = review(data)
    need(not missing, "Intake incomplete. Run pending and resolve every open topic.")
    rows = []
    for key, (topic, rank, action) in qs.items():
        sub = data["subjects"].get(key.split(".")[0])
        state, note = data["answers"][key]
        evidence = data["date"] + " · intake · " + note
        if key in latest:
            ev = latest[key]
            state = ev["state"]
            evidence = ev["date"] + " · " + ev["source"] + " · " + ev["note"]
        custom = data["work"].get(key, {})
        need(isinstance(custom, dict) and set(custom) <= {"priority", "owner", "action", "proof", "requires", "effort", "review"},
             "Check work overrides.")
        for value in custom.values():
            safe_text(value)
        rank = custom.get("priority", rank)
        need(rank in PRIORITIES, "Use P1, P2 or P3.")
        owner = sub["owner"] if sub else "household"
        if sub and sub["access"] in {"plan-only", "managed"}:
            owner = "owner only" if sub["access"] == "plan-only" else "administrator only"
            need("owner" not in custom or custom["owner"] == owner, "Do not override restricted ownership.")
        if state in ("reported", "verified", "na", "declined"):
            rank = {"reported": "Reported", "verified": "Verified", "na": "Excluded",
                    "declined": "Declined"}[state]
            action = "Revisit if circumstances change."
        elif state in ("submitted", "delivered", "waiting"):
            action = "Check the existing request before any repeat submission."
        elif state == "unverified":
            action = "Confirm the current status first. " + action
        row = dict(id=key, priority=rank, subject=sub["label"] if sub else "Household",
                   owner=owner, topic=topic, state=state, evidence=evidence,
                   action=action, proof="Record dated evidence for this exact check.",
                   requires="Check authority and prerequisites", effort="Estimate with owner",
                   review="When circumstances change")
        if rank in PRIORITIES:
            row.update({k: v for k, v in custom.items() if k != "priority"})
        elif "review" in custom:
            row["review"] = custom["review"]
        rows.append(row)
    order = PRIORITIES + ["Reported", "Verified", "Declined", "Excluded"]
    return sorted(rows, key=lambda r: order.index(r["priority"]))


def print_plan(data):
    rows = plan(data)
    print("# Household review\n\nPrivate working draft · " + data["date"] + " · no actions authorized")
    current = None
    for row in rows:
        if row["priority"] != current:
            current = row["priority"]
            print("\n## " + current)
        print("\n- {id} · {subject} · {owner} · {state}\n  - {topic}\n  - {evidence}".format(**row))
        if current in PRIORITIES:
            print("  - {action}\n  - Proof · {proof}\n  - Needs · {requires} · {effort}".format(**row))
        print("  - Review · " + row["review"])


def private_path(name):
    path = Path(name).expanduser()
    need(path.is_absolute() and not path.is_symlink(), "Choose an absolute private path, without symlinks.")
    path = path.resolve()
    for folder in [path, *path.parents]:
        need(folder != ROOT and not (folder / ".git").exists() and not
             folder.name.lower().startswith(("dropbox", "onedrive", "googledrive", "google drive",
                                             "icloud", "mobile documents", "cloudstorage")),
             "Keep local records outside repositories, the skill and known sync folders.")
    return path


def cell(value):
    s = str(value)
    return "'" + s if s.lstrip().startswith(("=", "+", "-", "@")) else s


def export(data, folder):
    rows = plan(data)
    tables = {
        "Plan": (FIELDS, rows),
        "Inventory": ("id kind label owner access state".split(),
                      [dict(id=k, **v) for k, v in data["subjects"].items()]),
        "History": ("id date state source note".split(), data["history"]),
        "Answers": (["id", "state", "note"], [dict(id=k, state=v[0], note=v[1])
                    for k, v in data["answers"].items()])
    }
    folder.mkdir(mode=0o700)
    for sheet, (fields, records) in tables.items():
        with (folder / (sheet + ".csv")).open("x", encoding="utf-8-sig", newline="") as stream:
            writer = csv.writer(stream, quoting=csv.QUOTE_ALL)
            writer.writerow(fields)
            writer.writerows([cell(row[k]) for k in fields] for row in records)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("operation", choices=["new", "pending", "plan", "export"])
    parser.add_argument("folder", help="Absolute private case directory")
    parser.add_argument("output", nargs="?", help="New private directory for CSV copies")
    args = parser.parse_args()
    folder = private_path(args.folder)
    record = folder / "case.json"
    if args.operation == "new":
        folder.mkdir(mode=0o700)
        with record.open("x", encoding="utf-8") as f:
            json.dump(blank(), f, indent=2)
            f.write("\n")
        print("Created a blank case. Keep it private.")
        return
    need(not record.is_symlink() and record.is_file(), "Select the original local case.")
    data = json.loads(record.read_text(encoding="utf-8"), object_pairs_hook=unique)
    if args.operation == "pending":
        _, missing, _ = review(data)
        if missing:
            print("\n".join(missing))
            sys.exit(2)
        print("Required rows present. Verify the meaning of each answer before presenting a plan.")
    elif args.operation == "plan":
        print_plan(data)
    else:
        need(args.output, "Specify a new private export folder.")
        export(data, private_path(args.output))
        print("Wrote four CSV snapshots. Keep the original case as the source.")


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, KeyError, TypeError, AttributeError, IndexError) as error:
        print("Cannot proceed.", error if type(error) is ValueError and
              error.args and str(error).endswith(".") else "Check location, record format and dates.",
              file=sys.stderr)
        sys.exit(1)
