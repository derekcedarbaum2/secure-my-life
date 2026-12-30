"""Offline Git transport rehearsal. Supply two or more consecutive fictional checkpoint directories."""
import argparse
import csv
import hashlib
import io
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile


CASE, SHEET = "progress/case.json", "progress/Progress.csv"
FILES = (CASE, SHEET)


def check(ok, message):
    if not ok:
        raise ValueError(message)


def ids(data):
    answers = json.loads(data[CASE].decode("utf-8-sig"))["answers"]
    check(isinstance(answers, dict) and answers, "missing answers")
    reader = csv.DictReader(io.StringIO(data[SHEET].decode("utf-8-sig"), newline=""))
    keys = [h for h in reader.fieldnames or [] if h.strip().lower() == "id"]
    check(len(keys) == 1, "expected a single CSV id column")
    rows = [r[keys[0]] for r in reader]
    check(all(key.strip() for key in answers) and len(rows) == len(answers)
          and set(rows) == set(answers), "CSV ids must match answers exactly, once each")
    return sorted(answers)


def read_pair(base):
    pair = {}
    for name in FILES:
        path = base / Path(name).name
        check(path.is_file() and not path.is_symlink(), "expected two regular checkpoint files")
        pair[name] = path.read_bytes()
    ids(pair)
    return pair


def hashes(pair):
    return {Path(k).name: hashlib.sha256(v).hexdigest() for k, v in pair.items()}


def compare(actual, expected):
    check(ids(actual) == ids(expected), "ID mismatch")
    check(hashes(actual) == hashes(expected), "SHA-256 mismatch")
    check(actual == expected, "byte mismatch")


def trial(root, checkpoints):
    check(len(checkpoints) >= 2, "supply at least two checkpoints")
    first, second, *rest = checkpoints
    check(first != second, "supply distinct checkpoints")
    executable = shutil.which("git")
    check(executable, "git is required")
    home, empty = root / "home", root / "empty"
    home.mkdir()
    empty.mkdir()
    env = {
        "PATH": os.path.dirname(executable) + os.pathsep + os.defpath,
        "HOME": str(home), "XDG_CONFIG_HOME": str(home), "TMPDIR": str(root),
        "LC_ALL": "C", "GIT_TERMINAL_PROMPT": "0", "GIT_ALLOW_PROTOCOL": "file",
        "GIT_CONFIG_NOSYSTEM": "1", "GIT_ATTR_NOSYSTEM": "1",
        "GIT_CONFIG_SYSTEM": os.devnull, "GIT_CONFIG_GLOBAL": os.devnull,
        "GIT_TEMPLATE_DIR": str(empty), "GIT_CEILING_DIRECTORIES": str(root),
        "GIT_AUTHOR_NAME": "Example", "GIT_COMMITTER_NAME": "Example",
        "GIT_AUTHOR_EMAIL": "anonymous@example.invalid",
        "GIT_COMMITTER_EMAIL": "anonymous@example.invalid",
    }

    def git(folder, *args, stale=False):
        cmd = [executable, "-c", "core.hooksPath=" + os.devnull, "-c", "core.autocrlf=false",
               "-c", "commit.gpgSign=false", "-c", "credential.helper=", *args]
        p = subprocess.run(cmd, cwd=folder, env=env, capture_output=True, timeout=30)
        if stale:
            check(p.returncode == 1 and b"[rejected]" in p.stdout and
                  (b"fetch first" in p.stdout or b"non-fast-forward" in p.stdout),
                  "expected a stale, non-fast-forward rejection")
        elif p.returncode:
            raise RuntimeError(f"git {args[0]} failed: {p.stderr.decode(errors='replace')}")
        return p.stdout

    def commit(folder, data, message):
        (folder / "progress").mkdir(exist_ok=True)
        for path, blob in data.items():
            (folder / path).write_bytes(blob)
        git(folder, "add", "--", *FILES)
        check(set(git(folder, "ls-files").decode().splitlines()) == set(FILES),
              "unexpected file in index")
        git(folder, "commit", "-m", message)
        return git(folder, "rev-parse", "HEAD").decode().strip()

    def verify(folder, revision, data):
        paths = git(folder, "ls-tree", "--name-only", "-r", revision).decode().splitlines()
        check(set(paths) == set(FILES), "unexpected tracked paths")
        compare({n: git(folder, "cat-file", "blob", revision + ":" + n) for n in FILES}, data)

    def verify_checkout(folder, target, data):
        check(git(folder, "rev-parse", "HEAD").decode().strip() == target, "incorrect HEAD")
        check(not git(folder, "status", "--porcelain"), "checkout is dirty")
        compare(read_pair(folder / "progress"), data)

    remote, a, b = root / "simulation.git", root / "device-a", root / "device-b"
    git(root, "init", "--bare", "-b", "main", str(remote))
    git(root, "init", "-b", "main", str(a))
    git(a, "remote", "add", "origin", str(remote))
    start = commit(a, first, "First fictional checkpoint")
    git(a, "push", "-u", "origin", "main")
    git(root, "clone", "--no-local", "--no-tags", "--single-branch", "-b", "main",
        str(remote), str(b))
    verify_checkout(b, start, first)

    # Formatting-only edit on the stale device keeps the original fictional answers intact.
    stale_data = {**first, CASE: first[CASE] + b"\n"}
    if stale_data == second:
        stale_data[CASE] += b"\n"
    stale = commit(b, stale_data, "Re-save the original fictional checkpoint")
    end = commit(a, second, "Second fictional checkpoint")
    git(a, "push", "origin", "main")
    git(b, "push", "--porcelain", "origin", "main", stale=True)
    check(git(remote, "rev-parse", "main").decode().strip() == end, "remote changed")
    verify_checkout(b, stale, stale_data)

    # Preserve the divergent work locally and restore main cleanly, without force or reset.
    git(b, "fetch", "--no-tags", "origin")
    check(git(b, "merge-base", "main", "origin/main").decode().strip() == start,
          "commits did not diverge at first checkpoint")
    git(b, "branch", "-m", "saved-stale")
    git(b, "branch", "--unset-upstream")
    git(b, "switch", "-c", "main", "--track", "origin/main")
    verify(b, "saved-stale", stale_data)
    for device in (a, b):
        verify_checkout(device, end, second)
    revisions = [start, end]
    for i, pair in enumerate(rest):
        sender, receiver = (b, a) if i % 2 == 0 else (a, b)
        current = commit(sender, pair, "Update fictional checkpoint")
        git(sender, "push", "origin", "main")
        git(receiver, "fetch", "--no-tags", "origin")
        git(receiver, "merge", "--ff-only", "origin/main")
        for device in (a, b):
            verify_checkout(device, current, pair)
        revisions.append(current)

    check(git(remote, "for-each-ref", "--format=%(refname)").splitlines() == [b"refs/heads/main"],
          "unexpected remote refs")
    check(git(remote, "rev-list", "--reverse", "--all").decode().splitlines() == revisions,
          "unexpected remote history")
    for revision, pair in zip(revisions, checkpoints):
        verify(remote, revision, pair)
    check(not git(remote, "fsck", "--full", "--no-reflogs", "--unreachable").strip(),
          "remote has unexpected objects")
    return {
        "scope": "temporary local Git only", "remote_commits": len(revisions), "paths_each_commit": FILES,
        "id_counts": [len(ids(pair)) for pair in checkpoints], "ids_match_csv_once_each": True,
        "fresh_clone_identical": True, "divergent_push_rejected": True,
        "stale_work_preserved_locally": True, "resynced_identical": True,
        "sha256": [hashes(pair) for pair in checkpoints],
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("checkpoints", type=Path, nargs="+")
    args = parser.parse_args()
    with tempfile.TemporaryDirectory(prefix="git-checkpoint-") as directory:
        evidence = trial(Path(directory).resolve(), [read_pair(p) for p in args.checkpoints])
    print(json.dumps(evidence))
