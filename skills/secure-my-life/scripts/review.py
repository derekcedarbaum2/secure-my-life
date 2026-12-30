#!/usr/bin/env python3
"""Optional offline interview checker and plan renderer. No system changes or network."""
import argparse
import csv
import datetime as dt
import json
import unicodedata
from graphlib import TopologicalSorter, CycleError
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


def normalize(note):
    text = unicodedata.normalize("NFKC", note).casefold().replace("’", "'")
    return " ".join(re.findall(r"[\w]+", text.replace("'", "")))


NONANSWERS = {normalize(s) for s in EMPTY} | {
    "i do not know", "im not sure", "i am not sure", "not sure yet", "not known",
    "unclear", "not checked", "not checked yet", "no idea", "skip this", "pass",
    "dont know", "havent checked", "i havent checked", "no answer", "not answered",
    "im not sure yet", "i am not sure yet", "i dont know yet", "dont know yet",
    "i do not know yet", "im unsure", "i am unsure", "skip for now", "skip it", "skip please"
}


BUREAUS = {"equifax", "experian", "transunion"}
REQUEST_STATES = {"submitted", "delivered", "waiting"}
CLOSED = {"reported": "Reported", "verified": "Verified", "na": "Excluded", "declined": "Declined"}
ID_PATTERN = r"[A-Za-z][A-Za-z0-9_-]{0,23}\.[A-Za-z][A-Za-z0-9_-]{0,23}"


def confirmed_freeze(event):
    """Require the exact subject and product, or a narrow legacy confirmation."""
    key = event["id"]
    if event["note"].strip() == "Freeze active for " + key:
        return True
    # Earlier records used short natural-language attestations. Match the entire
    # sentence so a different bureau, subject, negation or caveat cannot slip in.
    subject, bureau = key.split(".")
    mentioned = BUREAUS.intersection(normalize(event["note"]).split())
    if mentioned - {bureau}:
        return False
    provider = r"(?:bureau|(?:(?:the|matching|official|simulated|fictional) )?provider|" + re.escape(bureau) + r")"
    finding = r"(?:active freeze|(?:the )?freeze (?:is )?(?:active|in place|placed))"
    person = r"(?: for (?:this person|" + re.escape(normalize(subject)) + r")(?: on this exact file)?)?"
    statement = rf"(?:{provider} (?:confirmed|confirms) )?{finding}{person}(?: no further action required)?"
    return bool(re.fullmatch(statement, normalize(event["note"])))


def effective_event(event):
    """Keep ambiguous verification open. The original history remains intact."""
    if event["state"] != "verified":
        return event
    note = normalize(event["note"])
    if event["id"].split(".")[1] in BUREAUS:
        need(event["source"] == "provider", "A freeze requires a matching bureau confirmation.")
        if not confirmed_freeze(event):
            return dict(event, state="unverified")
    elif re.search(r"\b(receipt|acknowledg\w*|submission only|delivery only|pending|failed|"
                   r"unsuccessful|timed out|not verified|couldnt confirm|no confirmation|did not work|didnt work|not working|not successful|did not pass|didnt pass|not confirmed)\b", note):
        return dict(event, state="unverified")
    return event


def prerequisites(text):
    """Bare IDs form a complete list. In prose only [subject.topic] is special."""
    if re.fullmatch(rf"{ID_PATTERN}(?:\s*,\s*{ID_PATTERN})*", text.strip()):
        return [k.strip() for k in text.split(",")]
    deps = re.findall(rf"\[({ID_PATTERN})\]", text)
    need(text.count("[") == text.count("]") == len(deps),
         "Use bracketed prerequisite IDs inside text, for example [A.email].")
    return deps


def sort_plan(rows, defaults, changes, observations):
    """Check dependencies, reopen affected rows, then promote needed prerequisites."""
    index = {row["id"]: row for row in rows}
    graph = {}
    for key, row in index.items():
        deps = prerequisites(row["requires"])
        need(all(d in index for d in deps), "Unknown prerequisite. Check the subject and topic IDs.")
        need(all(index[d]["priority"] not in {"Declined", "Excluded"} for d in deps),
             "Resolve declined or excluded prerequisites before planning dependent work.")
        graph[key] = deps
    try:
        ordered = list(TopologicalSorter(graph).static_order())
    except CycleError:
        raise ValueError("Circular prerequisites. Resolve the dependency loop before planning.") from None
    for key in ordered:
        row = index[key]
        # Reconfirming a prerequisite cannot revive another item's old proof.
        affected = [d for d in graph[key] if index[d]["priority"] in PRIORITIES or
                    (d in changes and changes[d] > observations[key])]
        if affected and row["state"] in {"verified", "reported"}:
            row.update(priority=defaults[key], state="reopened",
                       action="Check prerequisites, then verify this result again. See " + ", ".join(affected) + ".")
            updates = [changes[d] for d in affected if d in changes]
            if updates:
                changes[key] = max(updates + [observations[key]])
    for key in reversed(ordered):
        if index[key]["priority"] in PRIORITIES:
            for dep in graph[key]:
                if index[dep]["priority"] in PRIORITIES:
                    index[dep]["priority"] = min(index[dep]["priority"], index[key]["priority"])
    # Stable sorting preserves the topological order of work in each tier.
    tiers = PRIORITIES + ["Reported", "Verified", "Declined", "Excluded"]
    return sorted((index[k] for k in ordered), key=lambda row: tiers.index(row["priority"]))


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
        note = normalize(answer[1])
        need(len(note) >= 3 and note not in NONANSWERS, "Give a concrete answer or leave this question open.")
        if qid == "home.scope":
            need(answer[0] == "reported" and not re.search(
                r"\b(?:(?:authority|consent|permission) (?:is |was |remains )?"
                r"(?:withdrawn|revoked|unresolved|unclear|unknown|pending)|"
                r"(?:withdrew|revoked|rescinded|withheld) (?:their |my |the )?(?:authority|consent|permission))\b",
                note), "Confirm scope and authority or narrow the inventory.")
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
        latest[key] = effective_event(event)
    if "home.scope" in latest:
        scope = latest["home.scope"]
        need(scope["state"] == "reported" and scope["source"] == "owner"
             and normalize(scope["note"]) == "scope reconfirmed",
             "Scope changed. Review authority and record a fresh owner confirmation.")
    return qs, missing, latest


def plan(data):
    qs, missing, latest = review(data)
    need(not missing, "Intake incomplete. Run pending and resolve every open topic.")
    rows, defaults = [], {}
    outstanding, uncertain = set(), set()
    changes, observations = {}, {}
    intake = (dt.date.fromisoformat(data["date"]), -1)
    for i, event in enumerate(data["history"]):
        key = event["id"]
        stage = effective_event(event)["state"]
        stamp = (dt.date.fromisoformat(event["date"]), i)
        observations[key] = max(intake, stamp)
        if stage in REQUEST_STATES:
            outstanding.add(key)
        if stage == "failed":
            uncertain.add(key)
        if stage == "verified":
            outstanding.discard(key)
            uncertain.discard(key)
        if stage not in {"verified", "reported"} or key in changes:
            changes[key] = stamp
    for key, (topic, rank, action) in qs.items():
        sub = data["subjects"].get(key.split(".")[0])
        state, note = data["answers"][key]
        evidence = data["date"] + " · intake · " + note
        if observations.setdefault(key, intake) > intake:
            ev = latest[key]
            state = ev["state"]
            evidence = ev["date"] + " · " + ev["source"] + " · " + ev["note"]
        if (key in outstanding or key in uncertain) and state == "reported":
            state = "unverified"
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
        defaults[key] = rank
        if state in CLOSED:
            rank = CLOSED[state]
            action = "Revisit if circumstances change."
        row = dict(id=key, priority=rank, subject=sub["label"] if sub else "Household",
                   owner=owner, topic=topic, state=state, evidence=evidence,
                   action=action, proof="Record dated evidence for this exact check.",
                   requires="Check authority and prerequisites", effort="Estimate with owner",
                   review="When circumstances change")
        if rank in PRIORITIES:
            row.update({k: v for k, v in custom.items() if k != "priority"})
        else:
            row.update({k: custom[k] for k in ("requires", "review") if k in custom})
        # A transition in the ledger supersedes cached instructions, even on resume.
        if key in outstanding and rank in PRIORITIES:
            row["action"] = "Check the existing request with the provider. Do not send a duplicate."
        elif key in uncertain and rank in PRIORITIES:
            row["action"] = "Check the outcome of the previous attempt before retrying. Do not repeat it automatically."
        elif state == "unverified":
            check = action if key not in data["extra"] else "Review evidence for this exact item before acting."
            row["action"] = "Confirm the current status first. " + check
        rows.append(row)
    return sort_plan(rows, defaults, changes, observations)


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
        "History": ("id date state source note".split(), [effective_event(e) for e in data["history"]]),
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
