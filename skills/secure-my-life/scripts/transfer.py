#!/usr/bin/env python3
"""Move one trusted, unencrypted checkpoint offline without recording a visit."""
import hashlib
import json
import re
import sys

import review
from review import need


FORMAT = "secure-my-life/1"


def read_json(path):
    need(not path.is_symlink() and path.is_file(), "Choose a regular private file.")
    return json.loads(path.read_text(encoding="utf-8"), object_pairs_hook=review.unique)


def fingerprint(data):
    need(data["version"] == 4 and not review.scope_pending(data),
         "Use a version 4 checkpoint with current scope.")
    return hashlib.sha256(review.serialized(data)).hexdigest()


def ticket(folder, output=None):
    folder = review.private_path(folder)
    data = read_json(folder / "case.json")
    review.checked_pair(data, folder)
    digest = fingerprint(data)
    if output is not None:
        output = review.private_path(output)
        need(output.parent != folder, "Keep the original pair intact.")
        envelope = dict(format=FORMAT, sha256=digest, case=data)
        review.write_files(output, {"Continue.json": review.serialized(envelope)})
    return (f"Resume my Secure My Life review from save {digest[:12]}. "
            "Check privacy and scope first. No changes authorized.")


def unpack(path, output, expected):
    need(re.fullmatch("[0-9a-f]{12}", expected), "Use the save number from the separate ticket.")
    envelope = read_json(review.private_path(path))
    need(isinstance(envelope, dict) and envelope.keys() == {"format", "sha256", "case"}
         and envelope["format"] == FORMAT, "Check the transfer format.")
    data = envelope["case"]
    csv_bytes = review.checkpoint_csv(data)
    digest = fingerprint(data)
    need(envelope["sha256"] == digest and expected == digest[:12], "Check the file and ticket.")
    review.save_copy(review.private_path(output), data, csv_bytes)


def main(args):
    if len(args) == 2 and args[0] == "ticket":
        print(ticket(args[1]))
    elif len(args) == 3 and args[0] == "pack":
        print(ticket(args[1], args[2]))
        print("Continue.json contains the full unencrypted review. Keep it private.", file=sys.stderr)
    elif len(args) == 5 and args[0] == "unpack" and args[3] == "--expect":
        unpack(args[1], args[2], args[4])
        print("Restored the checkpoint pair without adding a visit. Check privacy and scope before resuming.")
    else:
        sys.exit("Use ticket CHECKPOINT, pack CHECKPOINT NEW_FOLDER "
                 "or unpack CONTINUE_JSON_FILE NEW_CHECKPOINT --expect SAVE_NUMBER.")


if __name__ == "__main__":
    try:
        main(sys.argv[1:])
    except (OSError, ValueError, LookupError, TypeError, AttributeError, RuntimeError, OverflowError):
        sys.exit("Cannot transfer. Check private paths, the version 4 save, current scope and matching ticket.")
