#!/usr/bin/env python3
"""Optional offline interview checker and plan renderer. No system changes or network."""
import argparse
import csv
import datetime as dt
import hashlib
import io
import json
import os
import shutil
import tempfile
import unicodedata
from functools import lru_cache
from graphlib import TopologicalSorter, CycleError
import re
import sys
from pathlib import Path

VERSION = 4
STAGING_PREFIX = ".sml-incomplete-"
LEGACY = (1, 2, 3)
NEW_TOPICS = set("ssa workPlans publicPortals employmentId mailWatch taxPin medicalAccess enrollment retired defenses".split())
ROOT = Path(__file__).resolve().parents[1]
PEOPLE = "adult assisted child teen".split()
ITEMS = "email domain service mobile computer network tv iot bank payment investment insurance property business".split()
KINDS = PEOPLE + ITEMS
STATES = set(("AL AK AZ AR CA CO CT DE FL GA HI ID IL IN IA KS KY LA ME MD MA MI MN MS MO "
              "MT NE NV NH NJ NM NY NC ND OH OK OR PA RI SC SD TN TX UT VT VA WA WV WI WY "
              "DC AS GU MP PR VI").split())
GROUPS = {"person": PEOPLE, "grown": PEOPLE[:2], "minor": PEOPLE[2:],
          "device": ["mobile", "computer"], "connected": ["tv", "iot"],
          "money": ["bank", "investment", "payment"],
          "otherAccount": ["email", "domain", "service", "insurance", "business"]}
GROUPS["account"] = GROUPS["money"] + GROUPS["otherAccount"]
STAGES = ("open prepared submitted delivered waiting followed-up response blocked reported "
          "verified failed deferred declined reopened unverified").split()
SCOPE_VALUES = {"confirmed", "unresolved", "withdrawn", "limited"}
CHECKED = ("checked", "obtained")
INCONCLUSIVE = ("checked", "inconclusive")
NO_CHECK = ("not-checked", "none")
UNRESOLVED = ("unresolved", "unresolved")
EXCLUDED = ("na", "na")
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
    return dict(version=VERSION, date=dt.date.today().isoformat(), confirmed=False,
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
    need(len(rows) >= 43 + len(NEW_TOPICS) and NEW_TOPICS <= {row[1] for row in rows}, "Incomplete question catalog.")
    return rows


def slot_id(value):
    return isinstance(value, str) and re.fullmatch(r"[A-Za-z][A-Za-z0-9_-]{0,23}", value)


@lru_cache(maxsize=1)
def account_checks():
    """The manual and offline interviews use the same per-protection catalog."""
    checks = {}
    book = ROOT / "references" / "account-checks.md"
    for line in book.read_text(encoding="utf-8").splitlines():
        if not line.startswith("|") or line.startswith(("| Applies", "|---")):
            continue
        group, key, question, priority, action, proof = (s.strip() for s in line.strip("|").split("|"))
        need(group in {"account", "otherAccount", "money", "investment", "grown"}
             and slot_id(key) and key not in checks and priority in PRIORITIES
             and question and action and proof, "Bad account check.")
        checks[key] = (group, question, priority, action, proof)
    need(len(checks) >= 31, "Incomplete account catalog.")
    return checks


def account_topic(data, key):
    """A custom ID on a legacy record must never acquire a new meaning."""
    if data["version"] >= 3 and key not in data["extra"]:
        return account_checks().get(key.split(".")[1])
    return None


def scope_issues(data):
    """Role describes the relationship. Authority and consent must both be current."""
    if data["version"] < 4:
        return []
    missing = []
    for key, sub in data["subjects"].items():
        for field in ("authority", "consent"):
            value = sub.get(field)
            need(isinstance(value, str) and value in SCOPE_VALUES, "Check authority and consent fields.")
            expected = "limited" if sub["access"] == "plan-only" else "confirmed"
            if value != expected:
                missing.append(f"Review {field} for {key} or narrow the inventory before continuing.")
    return missing


def scope_reconfirmed(event):
    return (event["state"] == "reported" and event["source"] == "owner"
            and normalize(event["note"]) == "scope reconfirmed"
            and event.get("attempt") != "unresolved")


def scope_pending(data):
    """After validation, suppress prior work and transfers until scope is current."""
    if data["version"] < 4:
        return False
    scope = data["answers"].get("home.scope")
    if scope_issues(data) or (data["subjects"] and not scope) or (scope and scope[2] == "unresolved"):
        return True
    last = next((e for e in reversed(data["history"]) if e["id"] == "home.scope"), None)
    return last is not None and not scope_reconfirmed(last)


def inventory(data):
    need(isinstance(data, dict) and data.keys() - {"visits", "handoff"} == blank().keys()
         and type(data["version"]) is int and data["version"] in (*LEGACY, VERSION),
         "Expected a supported interview version.")
    for field in ["subjects", "answers", "work", "extra", "totals"]:
        need(isinstance(data[field], dict), "Expected an object for " + field)
    need(isinstance(data["history"], list), "Expected an event list.")
    need(type(data["confirmed"]) is bool, "Confirmation must be true or false.")
    day(data["date"])
    clean(data)
    subjects = data["subjects"]
    need(len({normalize(key) for key in subjects}) == len(subjects),
         "Use distinct IDs even after case folding and normalization.")
    people = {k for k, v in subjects.items() if v["kind"] in PEOPLE}
    missing = scope_issues(data)
    subject_fields = {"kind", "label", "owner", "access", "state"}
    if data["version"] >= 4:
        subject_fields.update(("authority", "consent"))
    if not any(subjects[p]["access"] == "self" for p in people):
        missing.append("Identify the person requesting the review.")
    for key, sub in subjects.items():
        need(slot_id(key) and key.lower() != "home" and sub["kind"] in KINDS,
             "Use a distinct subject ID and supported kind.")
        need(sub.keys() == subject_fields, "Check subject fields.")
        safe_text(sub["label"])
        need(sub["access"] in ("self", "authorized", "guardian", "plan-only", "managed"),
             "Check access scope.")
        need(sub["state"] in STATES and sub["owner"] in people, "Check US state and responsible person.")
        if data["version"] >= 4 and sub["access"] == "plan-only":
            need(key in people, "Use planning-only scope for people and exclude their private assets.")
        if sub["access"] == "self":
            need(key == sub["owner"] or key not in people, "Check self ownership.")
        if key not in people or (data["version"] >= 4 and sub["access"] != "plan-only"):
            need(subjects[sub["owner"]]["access"] != "plan-only",
                 "A planning-only person cannot be responsible for another subject.")
    need(set(data["totals"]) == set(KINDS), "Review all inventory categories.")
    for kind, n in data["totals"].items():
        need(type(n) is int and n >= -1, "Counts must be whole numbers.")
        if n != sum(v["kind"] == kind for v in subjects.values()):
            missing.append("Confirm count and reconcile inventory for " + kind)
    return missing


def handoff_text(text):
    safe_text(text)
    need(not text.lstrip().startswith(("=", "+", "-", "@")) and len(text.strip()) >= 3,
         "Use a short, plain-text question or summary.")


def validate_handoff(data):
    """A bookmark and unmatched replies are context only, never answers or events."""
    if "handoff" not in data:
        return
    note = data["handoff"]
    need(data["version"] == 4 and isinstance(note, dict) and set(note) == {"next", "inbox"}
         and isinstance(note["inbox"], list), "Check the handoff format.")
    if note["next"] is not None:
        handoff_text(note["next"])
    seen = set()
    for row in note["inbox"]:
        need(isinstance(row, list) and len(row) == 3, "Check the inbox row.")
        stamp, alias, summary = row
        need(day(stamp) >= day(data["date"]), "Use the date the note was recorded.")
        need(isinstance(alias, str) and (alias == "home" or
             data["subjects"].get(alias, {}).get("access") in {"self", "authorized", "guardian", "managed"}),
             "Use an in-scope alias for the inbox.")
        handoff_text(summary)
        need(tuple(row) not in seen, "Keep only one copy of a pending reply.")
        seen.add(tuple(row))


def questions(data):
    result = {}
    catalog = rules()
    if data["version"] >= 3:
        catalog.extend((group, key, prompt, priority, action)
                       for key, (group, prompt, priority, action, _) in account_checks().items())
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
            if group in groups and (data["version"] >= 2 or topic not in NEW_TOPICS):
                qid = key + "." + topic
                need(qid not in result, "Question collision.")
                result[qid] = (prompt, priority, action)
    for qid, row in data["extra"].items():
        subject, key = qid.split(".")
        if data["version"] >= 4:
            need(data["subjects"].get(subject, {}).get("access") != "plan-only",
                 "Keep planning-only subjects limited to the support question.")
        need(subject in {"home", *data["subjects"]} and slot_id(key) and qid not in result,
             "Give each follow-up a unique subject and topic.")
        need(isinstance(row, list) and len(row) == 3 and row[1] in PRIORITIES, "Check the extra question format.")
        for s in row:
            safe_text(s)
        result[qid] = tuple(row)
    return result


def day(value):
    need(isinstance(value, str) and re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", value),
         "Use YYYY-MM-DD dates.")
    return dt.date.fromisoformat(value)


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

# These are contradiction checks only. Free text can never grant permission,
# supply a missing field or establish an attempt.
NO_ATTEMPT = re.compile(
    r"(?:(?:i|we) )?(?:havent|have not|didnt|did not|never) (?:actually )?"
    r"(?:check(?:ed)?|look(?:ed)?|verif(?:y|ied))(?: yet)?")
SCOPE_CONFLICT = re.compile(
    r"\b(?:no longer (?:authori[sz]ed|have|has|allowed|permitted|act for)|"
    r"not authori[sz]ed|out of scope|"
    r"(?:authority|permission|consent|guardianship)(?: for \w+)? "
    r"(?:(?:was|has|is) )?(?:ended|expired|revoked|withdrawn))\b")


BUREAUS = {"equifax", "experian", "transunion"}
REQUEST_STATES = {"submitted", "delivered", "waiting", "followed-up", "response"}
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
    # A named legacy confirmation must carry the exact alias, even after export.
    match = re.search(r"\bfor\s+([^\s.,!?]+)", event["note"], re.I)
    if match and match[1] != subject and not re.search(r"\bfor this person\b", event["note"], re.I):
        return False
    mentioned = BUREAUS.intersection(normalize(event["note"]).split())
    if mentioned - {bureau}:
        return False
    provider = r"(?:bureau|(?:(?:the|matching|official|simulated|fictional) )?provider|" + re.escape(bureau) + r")"
    finding = r"(?:active freeze|(?:the )?freeze (?:is )?(?:active|in place|placed))"
    person = r"(?: for (?:this person|" + re.escape(normalize(subject)) + r")(?: on this exact file)?)?"
    statement = rf"(?:{provider} (?:confirmed|confirms) )?{finding}{person}(?: no further action required)?"
    return bool(re.fullmatch(statement, normalize(event["note"])))


def personal_ssa(data, key):
    return (data["version"] >= 2 and key.endswith(".ssa") and key not in data["extra"]
            and data["subjects"][key.split(".")[0]]["kind"] in GROUPS["grown"])


def required_proof(data, key, date):
    """Bind confirmation to its exact owner, service and protection."""
    if data["version"] >= 3:
        subject, topic = key.split(".")
        if key in data["extra"]:
            kind = data["subjects"].get(subject, {}).get("kind")
            if kind in GROUPS["account"] or topic.startswith(("idMe", "loginGov", "irs", "ssa")):
                return "Protection confirmed for " + key
        elif topic != "enrollment" and account_topic(data, key):
            return "Protection confirmed for " + key
    if data["version"] < 2 or key in data["extra"]:
        return None
    prefix = {
        "ssa": "SSA dashboard access confirmed",
        "workPlans": "Workplace plan access checked",
        "medicalAccess": "Health access and claims checked",
        "enrollment": "Product access confirmed",
        "publicPortals": "Applicable agency access checked",
        "taxPin": date[:4] + " IP PIN retrieval confirmed",
        "mailWatch": "Mail access checked",
        "employmentId": "Employment identity checks completed",
    }.get(key.split(".")[1])
    return prefix + " for " + key if prefix else None


def effective_event(event, data=None):
    """Keep ambiguous verification open. The original history remains intact."""
    current = data is not None and data["version"] >= 4
    if current and event["state"] == "reported" and event.get("attempt") == "unresolved":
        return dict(event, state="unverified")
    if event["state"] != "verified":
        return event
    ambiguous = dict(event, state="unverified")
    if current:
        ambiguous.update(attempt="checked", evidence="inconclusive")
    if data is not None:
        expected = required_proof(data, event["id"], event["date"])
        if expected:
            return event if event["note"] == expected else ambiguous
    note = normalize(event["note"])
    question = "?" in unicodedata.normalize("NFKC", event["note"])
    if current and re.search(r"\b(?:received (?:the |our |my )?(?:request|packet|form|letter)|"
                             r"not enabled|not set up|not in place|not tested|not checked)\b", note):
        return ambiguous
    if event["id"].split(".")[1] in BUREAUS:
        need(event["source"] == "provider", "A freeze requires a matching bureau confirmation.")
        if question or not confirmed_freeze(event):
            return ambiguous
    elif question or re.fullmatch(r"(?:provider |carrier )?(?:delivery confirmed|confirmed delivery|"
                                  r"delivered|(?:request|packet|form|letter) (?:was )?delivered)", note):
        return ambiguous
    elif re.search(r"\b(receipt|acknowledg\w*|submission only|delivery only|request received|"
                   r"not yet|not active|not received|no reply|not completed|not approved|denied|pending|failed|"
                   r"unsuccessful|timed out|not verified|couldnt confirm|no confirmation|did not work|didnt work|not working|not successful|did not pass|didnt pass|not confirmed)\b", note):
        return ambiguous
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


def validate_check(state, attempt, evidence, *, historical=False):
    """Validate recorded facts. Never infer an attempt or success from prose."""
    pair = (attempt, evidence)
    if state == "na":
        need(pair == EXCLUDED, "An exclusion requires na for both check fields.")
    elif state == "verified":
        need(pair == CHECKED, "Verification requires a completed check and obtained evidence.")
    elif state == "unverified":
        need(pair in (INCONCLUSIVE, UNRESOLVED), "An unverified answer requires an inconclusive check.")
        need(not historical or pair == INCONCLUSIVE, "Record the actual inconclusive check.")
    elif state in {"reported", "gap"}:
        need(pair in (NO_CHECK, CHECKED, UNRESOLVED),
             "Use unverified for an inconclusive check. Leave skipped questions open.")
    else:
        need(historical and pair in (CHECKED, INCONCLUSIVE, NO_CHECK, UNRESOLVED),
             "Invalid combination of attempt and evidence.")
    return pair != UNRESOLVED


def review(data):
    missing = inventory(data)
    validate_handoff(data)
    qs = questions(data)
    answers, work = data["answers"], data["work"]
    need(set(answers) <= qs.keys() and set(work) <= answers.keys(),
         "Scope changed. Reconcile stale IDs and preserve prior history privately.")
    limited = {normalize(k) for k, sub in data["subjects"].items() if sub["access"] == "plan-only"}
    for custom in work.values():
        need(isinstance(custom, dict) and set(custom) <=
             {"priority", "owner", "action", "proof", "requires", "effort", "review"},
             "Check work overrides.")
        for value in custom.values():
            safe_text(value)
        if data["version"] >= 4 and "owner" in custom:
            need(normalize(custom["owner"]) not in limited, "Keep assignments within the approved scope.")
        need(custom.get("priority", "P1") in PRIORITIES, "Use P1, P2 or P3.")
    latest = {}
    for qid, answer in answers.items():
        need(isinstance(answer, list) and len(answer) == (4 if data["version"] >= 4 else 2) and answer[0] in
             ("reported", "gap", "na", "unverified"), "Check answer state and note.")
        if data["version"] >= 4 and not validate_check(answer[0], answer[2], answer[3]):
            missing.append(qid + "  Reconcile the prior answer and whether a check was attempted.")
        safe_text(answer[1])
        note = normalize(answer[1])
        if data["version"] >= 4 and answer[2] != "unresolved":
            need(not NO_ATTEMPT.fullmatch(note), "A skipped check is not an answer.")
            if qid == "home.scope":
                need(not SCOPE_CONFLICT.search(note), "Resolve conflicting authority before planning.")
        need(len(note) >= 3 and note not in NONANSWERS, "Give a concrete answer or leave this question open.")
        if qid == "home.scope":
            need(answer[0] == "reported" and not re.search(
                r"\b(?:(?:authority|consent|permission) (?:is |was |remains |has been |had been )?"
                r"(?:withdrawn|revoked|unresolved|unclear|unknown|pending|denied|expired|not granted)|"
                r"(?:no|without|lacks?) (?:current |valid )?(?:authority|consent|permission)|"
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
    event_fields = {"id", "date", "state", "source", "note"}
    if data["version"] >= 4:
        event_fields.update(("attempt", "evidence"))
    for event in data["history"]:
        need(set(event) == event_fields, "Check event fields.")
        key = event["id"]
        need(key in answers and answers[key][0] != "na", "Unmatched event. Resolve attribution first.")
        need(event["state"] in STAGES and event["source"] in SOURCES, "Check event type.")
        if data["version"] >= 4:
            validate_check(event["state"], event["attempt"], event["evidence"], historical=True)
        else:
            need(event["state"] != "unverified", "Unsupported legacy event type.")
        safe_text(event["note"])
        if (data["version"] >= 4 and event["state"] in {"verified", "reported", "unverified"}
                and event["attempt"] != "unresolved"):
            note = normalize(event["note"])
            need(len(note) >= 3 and note not in NONANSWERS and not NO_ATTEMPT.fullmatch(note),
                 "A skipped check cannot establish a result.")
        when = day(event["date"])
        if key in latest:
            need(when >= dt.date.fromisoformat(latest[key]["date"]), "Order events by recording date.")
        if event["state"] == "verified":
            need(event["source"] in {"observation", "provider", "test"},
                 "Owner reports and agent attempts cannot verify an outcome.")
        latest[key] = effective_event(event, data)
    if "home.scope" in latest:
        reconfirmed = scope_reconfirmed(latest["home.scope"])
        if not reconfirmed and data["version"] >= 4 and not data["confirmed"]:
            missing.insert(0, "Reconfirm the narrowed scope with the owner before continuing.")
        else:
            need(reconfirmed, "Scope changed. Review authority and record a fresh owner confirmation.")
    visits = data.get("visits", [])
    need(isinstance(visits, list), "Expected an ordered check-in list.")
    prev, offset = day(data["date"]), 0
    for number, visit in enumerate(visits):
        need(isinstance(visit, dict) and set(visit) == {"date", "through"},
             "Unexpected check-in fields.")
        stamp, end = day(visit["date"]), visit["through"]
        need(prev <= stamp and type(end) is int and offset <= end <= len(data["history"]),
             "Check-in history changed. Reconcile the earlier record.")
        need(all(day(e["date"]) <= stamp for e in data["history"][offset:end]),
             "A check-in cannot contain a later event.")
        if number:
            need(all(day(e["date"]) >= prev for e in data["history"][offset:end]),
                 "Use the recording date and describe earlier occurrences in the note.")
        prev, offset = stamp, end
    if visits:
        need(all(day(e["date"]) >= prev for e in data["history"][offset:]),
             "Use the recording date and describe earlier occurrences in the note.")
    return qs, missing, latest


COMPARISON = "Comparison · "
FIT_ID = re.compile(r"([A-Za-z][A-Za-z0-9_-]*\.(?:vaultFit|factorFit))([2-9]|[1-9][0-9]+)?")


def tool_comparison(data, key, state, latest):
    """Keep advisory text distinct from a claim of protection or a request to act."""
    if data["version"] < 4 or state != "reported" or key in latest or key not in data["extra"]:
        return ""
    match = FIT_ID.fullmatch(key)
    sub = data["subjects"].get(key.split(".")[0], {})
    if not match or sub.get("kind") not in PEOPLE or sub.get("access") in {"managed", "plan-only"}:
        return ""
    # A revised decision supersedes the old comparison, even when the new
    # decision is blocked. Never fall back to an outdated choice on resume.
    if any(new and new[1] == match[1] and int(new[2] or 1) > int(match[2] or 1)
           for new in map(FIT_ID.fullmatch, data["extra"])):
        return ""
    text = data["work"].get(key, {}).get("action", "")
    return text if text.startswith(COMPARISON) else ""


def plan(data):
    qs, missing, latest = review(data)
    need(not missing, "Intake incomplete. Run pending and resolve every open topic.")
    rows, defaults = [], {}
    outstanding, uncertain, reopened = set(), set(), set()
    changes, observations = {}, {}
    intake = (dt.date.fromisoformat(data["date"]), -1)
    for i, event in enumerate(data["history"]):
        key = event["id"]
        stage = effective_event(event, data)["state"]
        stamp = (dt.date.fromisoformat(event["date"]), i)
        observations[key] = max(intake, stamp)
        if stage in REQUEST_STATES:
            outstanding.add(key)
        if data["version"] >= 4 and stage == "reopened" and key != "home.scope":
            reopened.add(key)
        if stage in {"failed", "unverified"} and (data["version"] < 4 or key != "home.scope"):
            uncertain.add(key)
        if stage == "verified":
            outstanding.discard(key)
            uncertain.discard(key)
            reopened.discard(key)
        if stage not in {"verified", "reported"} or key in changes:
            changes[key] = stamp
    for key, (topic, rank, action) in qs.items():
        sub = data["subjects"].get(key.split(".")[0])
        state, note = data["answers"][key][:2]
        check = data["answers"][key][2:]
        evidence = data["date"] + " · intake · " + note
        if observations.setdefault(key, intake) > intake:
            ev = latest[key]
            state, note = ev["state"], ev["note"]
            check = (ev.get("attempt"), ev.get("evidence"))
            evidence = ev["date"] + " · " + ev["source"] + " · " + ev["note"]
        if personal_ssa(data, key) and state == "reported":
            if note != "Owner reports SSA dashboard access for " + key:
                state = "unverified"
        if (key in outstanding or key in uncertain or key in reopened) and state == "reported":
            state = "unverified"
        custom = data["work"].get(key, {})
        control = account_topic(data, key)
        rank = custom.get("priority", rank)
        owner = sub["owner"] if sub else "household"
        if personal_ssa(data, key):
            owner = key.split(".")[0]
            need(custom.get("owner", owner) == owner, "Only the adult can establish personal SSA access.")
        elif sub and sub["access"] in {"plan-only", "managed"}:
            owner = "owner only" if sub["access"] == "plan-only" else "administrator only"
            need("owner" not in custom or custom["owner"] == owner, "Do not override restricted ownership.")
        elif control and control[0] == "grown":
            owner = key.split(".")[0]
            need(custom.get("owner", owner) == owner, "Keep personal account checks with the adult.")
        defaults[key] = rank
        if state in CLOSED:
            rank = CLOSED[state]
            action = tool_comparison(data, key, state, latest) or "Revisit if circumstances change."
        row = dict(id=key, priority=rank, subject=sub["label"] if sub else "Household",
                   owner=owner, topic=topic, state=state, evidence=evidence,
                   action=action, proof=control[4] if control else "Record dated evidence for this exact check.",
                   requires="Check authority and prerequisites", effort="Estimate with owner",
                   review="When circumstances change")
        if data["version"] >= 4:
            row.update(authority=sub["authority"] if sub else "na", consent=sub["consent"] if sub else "na",
                       attempt=check[0], evidence_status=check[1])
        if rank in PRIORITIES:
            row.update({k: v for k, v in custom.items() if k != "priority"})
            if row["action"].startswith(COMPARISON):
                row["action"] = "Reassess the fit and recovery options with the owner."
        else:
            row.update({k: custom[k] for k in ("requires", "review", "effort", "owner", "proof") if k in custom})
        # A transition in the ledger supersedes cached instructions, even on resume.
        if key in outstanding and rank in PRIORITIES:
            row["action"] = "Check the existing request with the provider. Do not send a duplicate."
        elif key in uncertain and rank in PRIORITIES and state != "unverified":
            row["action"] = "Check the outcome of the previous attempt before retrying. Do not repeat it automatically."
        elif state == "unverified":
            check = action if key not in data["extra"] else "Review evidence for this exact item before acting."
            row["action"] = "Confirm the current status first. " + check
        if state == "blocked":
            row["action"] = "Review the blocker with the responsible person before proceeding."
        if state == "response":
            row["action"] = "Resolve the provider reply on the existing request. Do not send a duplicate."
        if key.endswith(".taxPin") and key not in data["extra"] and data["version"] >= 2:
            stamp = latest[key]["date"] if key in latest else data["date"]
            if state in {"verified", "reported"}:
                annual = dt.date(day(stamp).year + 1, 1, 1)
                check = row["review"].strip()
                if timing(check, annual) in {"Trigger", "Upcoming"}:
                    row["review"] = annual.isoformat()
        if personal_ssa(data, key):
            row["proof"] = "Personal SSA dashboard reached privately for " + owner + ". Check recovery separately."
        rows.append(row)
    return sort_plan(rows, defaults, changes, observations)


def print_plan(data):
    rows = plan(data)
    print("# Household review\n\nPrivate working draft · intake " + data["date"] + " · no actions authorized")
    current = None
    for row in rows:
        if row["priority"] != current:
            current = row["priority"]
            print("\n## " + current)
        print("\n- {id} · {subject} · {owner} · {state}\n  - {topic}\n  - {evidence}".format(**row))
        if current in PRIORITIES:
            print("  - {action}\n  - Proof · {proof}\n  - Needs · {requires} · {effort}".format(**row))
        elif current == "Reported" and row["action"].startswith(COMPARISON):
            print("  - " + row["action"])
        print("  - Review · " + row["review"])


def private_path(name):
    path = Path(name).expanduser()
    need(path.is_absolute() and not path.is_symlink(), "Choose an absolute private path, without symlinks.")
    path = path.resolve()
    for folder in [path, *path.parents]:
        need(not folder.name.startswith(STAGING_PREFIX), "Ignore interrupted saves. Use a verified checkpoint.")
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
    scope = ["authority", "consent"] if data["version"] >= 4 else []
    check = ["attempt", "evidence"] if data["version"] >= 4 else []
    answer_fields = ["id", "state", "note"] + check
    tables = {
        "Plan": (FIELDS, rows),
        "Inventory": ("id kind label owner access state".split() + scope,
                      [dict(id=k, **v) for k, v in data["subjects"].items()]),
        "History": ("id date state source note".split() + check, [effective_event(e, data) for e in data["history"]]),
        "Answers": (answer_fields, [dict(zip(answer_fields, [k, *v]))
                    for k, v in data["answers"].items()])
    }
    folder.mkdir(mode=0o700)
    for sheet, (fields, records) in tables.items():
        with (folder / (sheet + ".csv")).open("x", encoding="utf-8-sig", newline="") as stream:
            writer = csv.writer(stream, quoting=csv.QUOTE_ALL)
            writer.writerow(fields)
            writer.writerows([cell(row[k]) for k in fields] for row in records)


PROGRESS = ("as_of id queue timing review priority subject owner state blocked_by "
            "action effort proof evidence requires topic record_sha256").split()
DUE = {"Today", "Overdue"}
ACTIVE = ("Follow up", "Ready", "Maintenance")
QUEUES = (*ACTIVE, "Waiting", "Blocked", "Completed", "Reported", "Declined", "Excluded")


def timing(review_on, today):
    text = review_on.strip()
    if re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", text):
        target = day(text)
        return "Overdue" if target < today else "Today" if target == today else "Upcoming"
    need(not re.match(r"^\d{1,4}[-/.]\d", text),
         "Use an exact YYYY-MM-DD check date or a named trigger.")
    return "Trigger"


def check_date(data, as_of):
    today = day(as_of)
    visits = data.get("visits", [])
    need(day(data["date"]) <= today and (not visits or day(visits[-1]["date"]) <= today)
         and all(day(event["date"]) <= today for event in data["history"])
         and all(day(row[0]) <= today for row in data.get("handoff", {}).get("inbox", [])),
         "Check the local date. The record contains later evidence or a later visit.")
    return today


def progress(data, as_of):
    """Compute current queues from evidence and the owner's local date, without editing the record."""
    rows = plan(data)
    today = check_date(data, as_of)
    index = {row["id"]: row for row in rows}
    catalog = questions(data)
    required = {key for r in rows if r["priority"] not in {"Excluded", "Declined"}
                for key in prerequisites(r["requires"])}
    for row in rows:
        row.update(as_of=as_of, blocked_by="", timing=timing(row["review"], today))
        row["review"] = row["review"].strip()

    # A due maintenance check no longer clears an active dependency.
    current = {r["id"] for r in rows if r["state"] == "verified" and r["timing"] not in DUE}
    while True:
        stale = {k for k in current if set(prerequisites(index[k]["requires"])) - current}
        if not stale:
            break
        current -= stale

    for row in rows:
        key, state, due = row["id"], row["state"], row["timing"] in DUE
        sub = data["subjects"].get(key.split(".")[0], {})
        missing = [k for k in prerequisites(row["requires"]) if k not in current]
        if row["priority"] in {"Declined", "Excluded"}:
            row.update(queue=row["priority"], timing="Inactive")
            continue
        needs_check = state == "reported" and key in required
        needs_date = (state == "verified" and account_topic(data, key)
                      and "review" not in data["work"].get(key, {}))
        if state in {"verified", "reported"} and not (due or missing or needs_check or needs_date):
            row["queue"] = "Completed" if state == "verified" else "Reported"
            continue
        reason = []
        if sub.get("access") in {"managed", "plan-only"}:
            reason.append(row["owner"])
        if missing:
            reason.extend(missing)
        if state == "blocked" or (state == "deferred" and not due):
            reason.append(row["evidence"])
        if reason:
            row.update(queue="Blocked", blocked_by=" · ".join(reason),
                       action="Resolve the blocker with the responsible person. No automatic retry.")
        elif needs_date:
            row.update(queue="Follow up", action="Agree on a review date or trigger for this protection.")
        elif needs_check:
            row.update(queue="Follow up", action="Verify this reported prerequisite. " + row["topic"])
        elif state in {"verified", "reported"}:
            row.update(queue="Maintenance", action="Recheck the prior result. " + row["topic"])
        elif state in REQUEST_STATES and state != "response":
            if row["timing"] == "Upcoming":
                row.update(queue="Waiting", action="Await the existing reply. Do not submit again.")
            else:
                row["queue"] = "Follow up"
                if row["timing"] == "Trigger":
                    row["action"] = "Check the response window and agree on a check date. Do not resubmit."
        elif state in {"response", "failed", "deferred", "unverified"}:
            row["queue"] = "Follow up"
            if state == "deferred":
                row["action"] = "Check whether the hold can be lifted before any further work."
        else:
            row["queue"] = "Ready"
        if row["queue"] in ACTIVE and row["priority"] not in PRIORITIES:
            row["priority"] = data["work"].get(key, {}).get("priority", catalog[key][1])
    return rows


def check_order(r):
    timing_rank = {"Overdue": 0, "Today": 1, "Trigger": 2, "Upcoming": 3}
    return (r["priority"], timing_rank.get(r["timing"], 4),
            r["review"] if r["timing"] != "Trigger" else "")


def fits(effort, minutes):
    if minutes is None:
        return True
    match = re.fullmatch(r"([1-9][0-9]*)\s*(?:min|mins|minute|minutes)", effort.strip(), re.I)
    return bool(match and int(match[1]) <= minutes)


def subject_view(data, rows, subject):
    """Show one alias after intake, keeping the full ledger and its dependencies intact."""
    selected = [r for r in rows if r["id"].startswith(subject + ".")]
    elsewhere = [r for r in rows if not r["id"].startswith(subject + ".") and r["timing"] in DUE]
    print("\n## Selected subject ·", subject, "· partial view")
    if elsewhere:
        print("Due or overdue outside this view ·", len(elsewhere), "· review the full check-in.")
    last_verified = {}
    for event in data["history"]:
        if effective_event(event, data)["state"] == "verified":
            last_verified[event["id"]] = event["date"]

    def focus_order(row):
        if row["timing"] in DUE:
            group = 0
        elif row["queue"] in (*ACTIVE, "Blocked", "Waiting"):
            group = 1
        elif row["queue"] == "Completed":
            group = 2
        elif row["queue"] == "Reported":
            group = 3
        else:
            group = 4
        return (group, check_order(row))

    for row in sorted(selected, key=focus_order):
        key, queue = row["id"], row["queue"]
        if queue in ("Excluded", "Declined"):
            print("- {id} · {queue} · {evidence}".format(**row))
            continue
        if queue == "Reported" and key not in last_verified:
            print("- {id} · {owner} · Reported · {evidence} · Review · {review}".format(**row))
            continue
        print("- {id} · {owner} · {queue} · {state} · {timing} · {review}".format(**row))
        if key in last_verified:
            print("  - Last verified ·", last_verified[key])
        if row["state"] != "verified" or not account_topic(data, key):
            print("  - Evidence · {evidence}".format(**row))
        if row["blocked_by"]:
            print("  - Needs ·", row["blocked_by"])
        if queue in (*ACTIVE, "Waiting", "Blocked"):
            print("  - {action}\n  - Proof · {proof}".format(**row))
        elif queue == "Completed" and account_topic(data, key):
            print("  - Checked · {proof}".format(**row))


def show_handoff(data, subject=None):
    if "handoff" not in data or scope_pending(data):
        return
    note = data["handoff"]
    if subject is None and note["next"]:
        print("Saved question ·", note["next"])
    for stamp, alias, summary in note["inbox"]:
        if subject is None or alias == subject:
            print("Unmatched reply · unverified ·", stamp, "·", alias, "·", summary)


def brief_resume(data, as_of, missing):
    """A phone-sized starting point. Keep private notes out of the preview."""
    if scope_pending(data):
        print("Reconfirm current scope before resuming. No changes authorized.")
        return
    check_date(data, as_of)
    note = data.get("handoff", {})
    visits = data.get("visits", [])
    label = "Last save " + visits[-1]["date"] if visits else "Working copy"
    print(label, "· no changes authorized")
    print("Unmatched replies ·", len(note.get("inbox", [])))
    if missing:
        print("Interview in progress ·", note.get("next") or missing[0])
        return
    rows = progress(data, as_of)
    print("Due or overdue ·", sum(row["timing"] in DUE for row in rows),
          "· Waiting ·", sum(row["queue"] == "Waiting" for row in rows),
          "· Blocked ·", sum(row["queue"] == "Blocked" for row in rows))
    print("Saved question ·", note.get("next") or "What changed since the last visit?")


def resume(data, as_of, minutes=None, subject=None):
    rows = progress(data, as_of)
    if subject is not None:
        need(subject in data["subjects"] or subject == "home", "Use an exact inventory alias or home.")
    visits, events = data.get("visits", []), data["history"]
    print("# Check-in · " + as_of + " · no actions authorized")
    show_handoff(data, subject)
    if subject is not None:
        if visits:
            print("\nLast save · " + visits[-1]["date"])
        return subject_view(data, rows, subject)
    offset = 0
    if visits:
        last = visits[-1]
        offset = last["through"]
        start = visits[-2]["through"] if len(visits) > 1 else 0
        print("\nLast save · " + last["date"])
        for event in events[start:offset]:
            print("- Saved · {id} · {state} · {note}".format(**effective_event(event, data)))
    for event in events[offset:]:
        print("- New · {date} · {id} · {state} · {note}".format(**effective_event(event, data)))
    ordered = sorted(rows, key=check_order)
    due = [r for r in ordered if r["timing"] in DUE]
    print("\n## Due or overdue ·", len(due))
    for row in due:
        print("- {id} · {review} · {timing} · {queue} · {owner}".format(**row))
    eligible = [r for r in ordered if r["queue"] in ACTIVE]
    candidate = next((r for r in eligible if fits(r["effort"], minutes)), None)
    print("\n## Next for review")
    if candidate:
        print("- {id} · {owner} · {action} · {effort}".format(**candidate))
    elif eligible:
        print("No known estimate fits. Ask about a smaller preparation step for", eligible[0]["id"])
    else:
        print("No unblocked work to suggest. Check for new replies, changes or blockers.")
    upcoming = [r["review"] for r in rows if r["timing"] == "Upcoming"]
    if upcoming:
        date = min(upcoming)
        print("\nNext dated check ·", date, "·", ", ".join(r["id"] for r in rows if r["review"] == date))
    for group in QUEUES:
        items = [r for r in ordered if r["queue"] == group]
        print("\n##", group, "·", len(items))
        for row in items:
            print("- {id} · {subject} · {owner} · {state} · {review}".format(**row))
            if row["blocked_by"]:
                print("  - Needs ·", row["blocked_by"])


def serialized(data):
    return (json.dumps(data, indent=2, ensure_ascii=False, allow_nan=False) + "\n").encode("utf-8")


def csv_copy(rows, data):
    fingerprint = hashlib.sha256(serialized(data)).hexdigest()
    stream = io.StringIO(newline="")
    writer = csv.writer(stream, quoting=csv.QUOTE_ALL)
    fields = PROGRESS[:-1]
    if data["version"] >= 4:
        fields += ["authority", "consent", "attempt", "evidence_status"]
    writer.writerow(fields + [PROGRESS[-1]])
    writer.writerows([cell(row[k]) for k in fields] + [fingerprint] for row in rows)
    return stream.getvalue().encode("utf-8-sig")


def save_copy(folder, data, csv_bytes=None):
    files = {"case.json": serialized(data)}
    if csv_bytes is not None:
        files["Progress.csv"] = csv_bytes
    write_files(folder, files)


def write_files(folder, files):
    if folder.exists() or folder.is_symlink():
        raise FileExistsError("Choose a new private output directory.")
    need(set(files) in ({"case.json"}, {"case.json", "Progress.csv"}, {"Continue.json"}),
         "Use a supported private output format.")
    # Only expose a new revision once all of its files have passed readback.
    stage = Path(tempfile.mkdtemp(dir=folder.parent, prefix=STAGING_PREFIX))
    try:
        for name, body in files.items():
            target = stage / name
            with target.open("xb") as f:
                if os.name == "posix":
                    os.fchmod(f.fileno(), 0o600)
                f.write(body)
                f.flush()
                os.fsync(f.fileno())
            need(target.read_bytes() == body, "Readback failed. Discard this incomplete copy.")
        if folder.exists() or folder.is_symlink():
            raise FileExistsError("Choose a new private output directory.")
        stage.rename(folder)
    except BaseException:
        shutil.rmtree(stage, ignore_errors=True)
        raise


def intake_receipt(saved):
    stamp = saved["visits"][-1]["date"]
    checksum = hashlib.sha256(serialized(saved)).hexdigest()
    return ("as_of,phase,record_sha256\r\n" + stamp + ",intake," + checksum + "\r\n").encode("utf-8-sig")


def checkpoint(data, output, as_of, intake=False):
    if intake:
        _, missing, _ = review(data)
        need(not any("withdrawn" in (s.get("authority"), s.get("consent"))
                     for s in data["subjects"].values()),
             "Remove withdrawn subjects and their private information before saving a new copy.")
        need(missing and not data["confirmed"], "Pause is only for unconfirmed intake.")
        check_date(data, as_of)
    else:
        rows = progress(data, as_of)
    visits = [*data.get("visits", []), dict(date=as_of, through=len(data["history"]))]
    saved = dict(data, visits=visits)
    save_copy(output, saved, intake_receipt(saved) if intake else csv_copy(rows, saved))


def checkpoint_csv(data):
    """Validate a saved visit and reproduce its view without creating a visit."""
    _, missing, _ = review(data)
    need(data.get("visits"), "Use a completed save.")
    last = data["visits"][-1]
    need(last["through"] == len(data["history"]), "The record contains unsaved events.")
    if "handoff" in data:
        check_date(data, last["date"])
    if missing:
        need(not data["confirmed"], "Resolve conflicting intake confirmation.")
        return intake_receipt(data)
    return csv_copy(progress(data, last["date"]), data)


def checked_pair(data, folder):
    need({f.name for f in folder.iterdir()} == {"case.json", "Progress.csv"},
         "Stage only case.json and Progress.csv from one revision.")
    source, csv_file = folder / "case.json", folder / "Progress.csv"
    need(all(f.is_file() and not f.is_symlink() for f in (source, csv_file)),
         "Use a complete checkpoint with two regular files.")
    expected = checkpoint_csv(data)
    need(source.read_bytes() == serialized(data),
         "Record encoding or contents changed. Use the unchanged checkpoint pair.")
    need(csv_file.read_bytes() == expected,
         "CSV differs from the record. Reconcile edits and revision before restoring.")


def restore(data, folder, output):
    checked_pair(data, folder)
    save_copy(output, data)


def upgrade(data, output):
    """Leave the original source intact. New topics require fresh answers."""
    need(isinstance(data, dict) and data.get("version") in LEGACY, "Upgrade a version 1, 2 or 3 working record.")
    review(data)
    current = dict(data, version=VERSION, confirmed=False)
    current["subjects"] = {}
    for key, sub in data["subjects"].items():
        current["subjects"][key] = dict(sub, authority="unresolved", consent="unresolved")
    current["answers"] = {}
    for key, answer in data["answers"].items():
        # A pre-v4 free-text answer never proves that a check took place.
        check = EXCLUDED if answer[0] == "na" else UNRESOLVED
        current["answers"][key] = [*answer, *check]
    current["history"] = []
    for event in data["history"]:
        # Preserve the recorded outcome only if both readers accept the evidence.
        check = UNRESOLVED
        if event["state"] == "verified":
            note = normalize(event["note"])
            if len(note) < 3 or note in NONANSWERS or NO_ATTEMPT.fullmatch(note):
                # No evidence of any attempt. Preserve the note without giving credit.
                event = dict(event, state="reopened")
            elif all(effective_event(event, version)["state"] == "verified" for version in (data, current)):
                check = CHECKED
            else:
                event = dict(event, state="unverified")
                check = INCONCLUSIVE
        current["history"].append(dict(event, attempt=check[0], evidence=check[1]))
    # A custom question must never silently become a built-in answer.
    automatic = questions(dict(current, extra={}))
    need(not (automatic.keys() & data["extra"].keys()),
         "New topic conflicts with a custom ID. Reconcile its answer, work, history and dependencies first.")
    review(current)
    save_copy(output, current)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("operation", choices=["new", "pending", "plan", "export",
                                              "resume", "checkpoint", "pause", "restore", "upgrade"])
    parser.add_argument("folder", help="Absolute private case directory")
    parser.add_argument("output", nargs="?", help="New private output directory")
    parser.add_argument("--as-of", help="Local check-in date YYYY-MM-DD (defaults to today)")
    parser.add_argument("--minutes", type=int, help="Time available for one next step on resume")
    parser.add_argument("--subject", help="Show one alias and its evidence on resume")
    parser.add_argument("--brief", action="store_true", help="Show the stopping point without a full ledger.")
    args = parser.parse_args()
    need(not args.brief or (args.operation == "resume" and args.subject is None and args.minutes is None),
         "Use --brief with resume and no other view filters.")
    need(args.subject is None or (args.operation == "resume" and args.minutes is None),
         "Use --subject on resume without --minutes.")
    need(args.minutes is None or (args.operation == "resume" and args.minutes > 0),
         "Use positive whole minutes on resume only.")
    need(bool(args.output) == (args.operation in {"checkpoint", "pause", "restore", "export", "upgrade"}),
         "Check the number of folders for this command.")
    need(args.as_of is None or args.operation in {"checkpoint", "pause", "resume"},
         "Use --as-of only with checkpoint, pause or resume.")
    as_of = args.as_of or dt.date.today().isoformat()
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
    if args.operation == "upgrade":
        need({p.name for p in folder.iterdir()} == {"case.json"},
             "Upgrade a working copy. Restore a saved pair before upgrading.")
        upgrade(data, private_path(args.output))
        print(f"Saved a new version {VERSION} working copy. Run pending, answer the gaps and confirm again.")
        return
    if isinstance(data, dict) and data.get("version") in LEGACY and args.operation != "restore":
        review(data)
        print(f"Version {data['version']} record. Run upgrade into a new private folder before continuing.", file=sys.stderr)
        sys.exit(2 if args.operation in {"pending", "resume"} else 1)
    if args.operation == "pending":
        _, missing, _ = review(data)
        if missing:
            print("\n".join(scope_issues(data) or missing))
            sys.exit(2)
        print("Required rows present. Verify the meaning of each answer before presenting a plan.")
    elif args.operation == "resume":
        _, missing, _ = review(data)
        if args.brief:
            brief_resume(data, as_of, missing)
            sys.exit(2 if missing else 0)
        if missing:
            if "handoff" in data and not scope_pending(data):
                check_date(data, as_of)
                show_handoff(data, args.subject)
            if data.get("visits") and not scope_pending(data) and not args.subject:
                today = check_date(data, as_of)
                for key, item in data["work"].items():
                    stamp = item.get("review", "")
                    if timing(stamp, today) in DUE:
                        print("Prior review date to reconcile ·", key, stamp)
            print("Intake incomplete.", missing[0])
            sys.exit(2)
        resume(data, as_of, args.minutes, args.subject)
    elif args.operation in {"checkpoint", "pause"}:
        checkpoint(data, private_path(args.output), as_of, intake=args.operation == "pause")
        print("Saved a new local checkpoint. The source remains unchanged. No upload.")
    elif args.operation == "restore":
        restore(data, folder, private_path(args.output))
        print("Checked the CSV against the saved case and restored a new local working copy.")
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
