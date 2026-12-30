#!/usr/bin/env python3
"""Exchange a checked local checkpoint and nine formula-free tables. No network."""
import hashlib
from itertools import groupby
import json
import sys

import review
from review import need


LEGACY_HEADERS = {
    "Review": ["version", "date", "confirmed", "scope", "next question"],
    "Totals": ["kind", "count"],
    "Inventory": "id kind label owner access state".split(),
    "Extra": ["id", "question", "priority", "suggested check"],
    "Answers": ["id", "state", "note"],
    "Work": "id priority owner action proof requires effort review".split(),
    "History": "id date state source note".split(),
    "Plan": review.FIELDS,
    "Visits": ["date", "through"],
}
HEADERS = {
    **LEGACY_HEADERS,
    "Inventory": [*LEGACY_HEADERS["Inventory"], "authority", "consent"],
    "Answers": [*LEGACY_HEADERS["Answers"], "attempt", "evidence"],
    "History": [*LEGACY_HEADERS["History"], "attempt", "evidence"],
}
OBJECT_TABS = (("Inventory", "subjects"), ("Work", "work"))
LIST_TABS = (("Extra", "extra"), ("Answers", "answers"))
INTEGER_COLUMNS = {"Review": 0, "Totals": 1, "Visits": 1}
ORDER_DIGITS = "0123456789a"  # A v4 checkpoint with a handoff has eleven root keys.


def headers_for(version):
    """Use the saved schema, never infer it from trailing blanks."""
    need(type(version) in (int, str) and str(version) in ("1", "2", "3", "4"),
         "Check the original review version.")
    return HEADERS if int(version) == 4 else LEGACY_HEADERS


def objects(data):
    """Rows carry map order. Only the order *within* fixed-column objects is lost."""
    yield data
    yield from data["subjects"].values()
    yield from data["work"].values()
    yield from data["history"]
    yield from data["visits"]
    if "handoff" in data:
        yield data["handoff"]


def receipt(data):
    # Use one digit per sorted key index, preserving the original ten-key codes.
    def order(obj):
        keys = sorted(obj)
        need(len(keys) <= len(ORDER_DIGITS), "Unexpected record version.")
        return "".join(ORDER_DIGITS[keys.index(k)] for k in obj)

    runs = [f"{len(list(group))}x{code}" for code, group in groupby(map(order, objects(data)))]
    digest = hashlib.sha256(review.serialized(data)).hexdigest()
    return "case.json SHA-256 " + digest + " · order " + ",".join(runs)


def checked_cells(tabs):
    """Accept omitted trailing blanks and empty grid space, never ignore extra data."""
    need(isinstance(tabs, dict) and tabs.keys() == HEADERS.keys(), "Check all nine tab names.")
    grid = tabs["Review"]
    need(isinstance(grid, list) and len(grid) >= 2 and isinstance(grid[1], list) and grid[1],
         "Missing review version.")
    headers = headers_for(grid[1][0])
    result = {}
    for name, fields in headers.items():
        need(isinstance(tabs[name], list), "Expected rows.")
        rows = result[name] = []
        for row in tabs[name]:
            need(isinstance(row, list), "Expected a row of text cells.")
            row = row.copy()
            # Native spreadsheet imports may keep version, counts and offsets numeric.
            column = INTEGER_COLUMNS.get(name)
            if column is not None and len(row) > column and type(row[column]) is int:
                row[column] = str(row[column])
            need(all(isinstance(v, str) for v in row), "Use literal text cells.")
            need(not any(row[len(fields):]), "Unexpected columns.")
            for i, value in enumerate(row):
                if name == "Totals" and i == 1 and value == "-1":
                    continue
                need(not value.lstrip().startswith(("=", "+", "-", "@")), "Remove formulas.")
            rows.append(row[:len(fields)] + [""] * max(0, len(fields) - len(row)))
        while rows and not any(rows[-1]):
            rows.pop()
        need(rows and rows[0] == fields and all(any(row) for row in rows), "Check headers and gaps.")
    return result


def tables(data):
    """Derive the tracker and the corresponding CSV from exactly the same visit."""
    _, missing, _ = review.review(data)
    need(not review.scope_pending(data), "Reconcile the authorized scope before a spreadsheet transfer.")
    need(data.get("visits") and data["visits"][-1]["through"] == len(data["history"]),
         "Use a full checkpoint.")
    stamp = data["visits"][-1]["date"]
    if missing:
        need(not data["confirmed"] and not data["work"],
             "Keep past work in the previous checkpoint until intake is complete.")
        review.check_date(data, stamp)
        plan = []
        csv_bytes = review.intake_receipt(data)
    else:
        plan = review.progress(data, stamp)
        csv_bytes = review.csv_copy(plan, data)

    headers = headers_for(data["version"])
    tabs = {name: [fields.copy()] for name, fields in headers.items()}
    scope = data["answers"].get("home.scope", ["", ""])[1]
    # Keep the handoff readable. The receipt starts on a separate row.
    if missing:
        prompt = missing[0]
    else:
        active = sorted((r for r in plan if r["queue"] in review.ACTIVE), key=review.check_order)
        overdue = sum(r["timing"] == "Overdue" for r in plan)
        step = active[0]["id"] + " · " + active[0]["action"] if active else "Check for new replies."
        prompt = f"{stamp} · {overdue} overdue · {step}"
    tabs["Review"].append([str(data["version"]), data["date"], str(data["confirmed"]).lower(),
                           scope, prompt[:600]])
    if "handoff" in data:
        handoff = data["handoff"]
        if handoff["next"] is not None:
            tabs["Review"].append(["", "", "", "Resume", handoff["next"]])
        for date, subject, summary in handoff["inbox"]:
            tabs["Review"].append(["", "", "", f"Inbox {date} {subject}", summary])
    note = receipt(data)
    for start in range(0, len(note), 600):
        tabs["Review"].append(["", "", "", "", note[start:start + 600]])
    tabs["Totals"].extend([kind, str(n)] for kind, n in data["totals"].items())
    for tab, key in OBJECT_TABS:
        for ident, item in data[key].items():
            tabs[tab].append([ident] + [item.get(k, "") for k in headers[tab][1:]])
    for tab, key in LIST_TABS:
        tabs[tab].extend([ident, *values] for ident, values in data[key].items())
    for tab, items in (("History", data["history"]), ("Plan", plan), ("Visits", data["visits"])):
        for item in items:
            if tab == "Plan":
                # Show why earlier verification can coexist with a blocked or due check.
                status = item["queue"] + " · " + item["timing"]
                if item["blocked_by"]:
                    status += " · " + item["blocked_by"]
                item = dict(item, action=status + " · " + item["action"])
            tabs[tab].append([str(item[k]) for k in headers[tab]])
    return checked_cells(tabs), csv_bytes


def read_json(path):
    need(path.is_file() and not path.is_symlink(), "Choose a regular local file.")
    return json.loads(path.read_text(encoding="utf-8"), object_pairs_hook=review.unique)


def encode(folder):
    folder = review.private_path(folder)
    need({p.name for p in folder.iterdir()} == {"case.json", "Progress.csv"},
         "Choose one saved pair.")
    source, progress = folder / "case.json", folder / "Progress.csv"
    data = read_json(source)
    tabs, expected = tables(data)
    need(progress.is_file() and not progress.is_symlink()
         and source.read_bytes() == review.serialized(data) and progress.read_bytes() == expected,
         "Check the saved pair.")
    return tabs


def encode_native(folder):
    """Respect spreadsheet number validation without parsing dates, labels or flags."""
    tabs = encode(folder)
    for name, column in INTEGER_COLUMNS.items():
        for row in tabs[name][1:]:
            if row[column] != "":
                row[column] = int(row[column])
    return tabs


def restore_order(data, note):
    records = objects(data)
    for run in note.rsplit(" · order ", 1)[-1].split(","):
        count, code = run.split("x")
        for _ in range(int(count)):
            obj = next(records, None)
            # A present but empty handoff has no visible rows. Only the root
            # permutation distinguishes it from an older ten-field v4 record.
            if obj is data and data["version"] == 4 and len(code) == 11:
                data.setdefault("handoff", {"next": None, "inbox": []})
            need(obj is not None and len(code) == len(obj)
                 and "".join(sorted(code)) == ORDER_DIGITS[:len(obj)],
                 "Invalid field order.")
            items = sorted(obj.items())
            obj.clear()
            obj.update(items[ORDER_DIGITS.index(n)] for n in code)
    need(next(records, None) is None, "Incomplete field order.")


def restore_review(data, rows):
    """Read optional labeled rows before the unlabeled receipt in column E."""
    handoff = {"next": None, "inbox": []}
    for index, row in enumerate(rows):
        label, value = row[3:]
        if not label:
            if index:
                data["handoff"] = handoff
            restore_order(data, "".join(r[4] for r in rows[index:]))
            return
        need(data["version"] == 4 and not any(row[:3]) and value, "Invalid handoff row.")
        if label == "Resume":
            need(index == 0, "Check the resume question.")
            handoff["next"] = value
        else:
            kind, date, subject = label.split(" ")
            need(kind == "Inbox", "Check the inbox label.")
            handoff["inbox"].append([date, subject, value])
    raise ValueError("Missing review receipt.")


def decode(folder, output):
    folder, output = review.private_path(folder), review.private_path(output)
    tabs = checked_cells(read_json(folder / "tabs.json"))
    rows = {name: grid[1:] for name, grid in tabs.items()}
    need(rows["Review"], "Missing saved review.")
    version, date, confirmed, _, _ = rows["Review"][0]
    headers = headers_for(version)
    data = dict(version=int(version), date=date, confirmed=confirmed == "true")
    data["totals"] = review.unique((kind, int(n)) for kind, n in rows["Totals"])
    for tab, key in OBJECT_TABS:
        data[key] = review.unique(
            (ident, {k: v for k, v in zip(headers[tab][1:], values) if v})
            for ident, *values in rows[tab])
    for tab, key in LIST_TABS:
        data[key] = review.unique((ident, values) for ident, *values in rows[tab])
    data["history"] = [dict(zip(headers["History"], row)) for row in rows["History"]]
    data["visits"] = [dict(date=stamp, through=int(n)) for stamp, n in rows["Visits"]]
    restore_review(data, rows["Review"][1:])
    # Recompute the entire snapshot, including the checksum, scope, question
    # and derived plan. Never trust or import a manually edited plan as evidence.
    expected, csv_bytes = tables(data)
    need(tabs == expected, "Reconcile changes to the saved tables.")
    review.save_copy(output, data, csv_bytes)


def main(args):
    if len(args) == 2 and args[0] in ("encode", "encode-native"):
        convert = encode_native if args[0] == "encode-native" else encode
        print(json.dumps(convert(args[1]), ensure_ascii=True))
    elif len(args) == 3 and args[0] == "decode":
        decode(args[1], args[2])
        print("Saved a new checkpoint without adding a visit.")
    else:
        sys.exit("Use encode-native CHECKPOINT, encode CHECKPOINT or decode FOLDER_WITH_TABS_JSON NEW_CHECKPOINT.")


if __name__ == "__main__":
    try:
        main(sys.argv[1:])
    except (OSError, ValueError, LookupError, TypeError, AttributeError, RuntimeError, OverflowError):
        sys.exit("Cannot convert. Check private paths, the complete saved pair or all nine raw tables.")
