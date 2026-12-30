"""Build the installable archive from a fixed allowlist. Run from a reviewed checkout."""
import hashlib
import os
from pathlib import Path
from tempfile import NamedTemporaryFile
from zipfile import ZipFile, ZipInfo, ZIP_DEFLATED

ROOT = Path(__file__).resolve().parent
SKILL = ROOT / "skills" / "secure-my-life"
OUTPUT = ROOT / "downloads" / "secure-my-life.zip"
GUIDES = ("accounts batches check-ins continuity credit devices finance first-access github home-network incidents interview "
          "patching privacy property-business questions records recovery sheets").split()
FILES = ["SKILL.md", "scripts/review.py", "scripts/sheet.py", "assets/request-templates.md", "assets/tracker.xlsx"]
BLANK_TRACKER = "b09afc44c386b660db04bb077d0330730c6fbf4e960d9a273c06a06540aea9db"
FILES += ["references/" + name + ".md" for name in GUIDES]


def build():
    if any(folder.is_symlink() for folder in (SKILL.parent, SKILL, OUTPUT.parent)):
        raise ValueError("Unexpected symlink in release path")
    OUTPUT.parent.mkdir(exist_ok=True)
    material = {}
    for rel in FILES:
        p = SKILL / rel
        if p.is_symlink() or p.parent.is_symlink() or not p.is_file():
            raise ValueError("Expected a regular release file")
        data = p.read_bytes()
        if rel == "assets/tracker.xlsx":
            if hashlib.sha256(data).hexdigest() != BLANK_TRACKER:
                raise ValueError("Unreviewed tracker. Use only the reviewed blank template.")
            material[SKILL.name + "/" + rel] = data
            continue
        if len(data) < 100 or b"\0" in data:
            raise ValueError("Incomplete or binary source file")
        material[SKILL.name + "/" + rel] = data.decode("utf-8").replace("\r\n", "\n").encode("utf-8")
    with NamedTemporaryFile(dir=OUTPUT.parent, delete=False) as stream:
        tmp = Path(stream.name)
    try:
        with ZipFile(tmp, "w") as z:
            for path, data in sorted(material.items()):
                entry = ZipInfo(path)
                entry.create_system = 3
                entry.external_attr = 0o100644 << 16
                z.writestr(entry, data, compress_type=ZIP_DEFLATED, compresslevel=9)
        with ZipFile(tmp) as z:
            if z.testzip() or z.namelist() != sorted(material) or any(
                    z.read(path) != data for path, data in material.items()):
                raise ValueError("Archive verification failed")
        os.replace(tmp, OUTPUT)
    finally:
        tmp.unlink(missing_ok=True)


if __name__ == "__main__":
    build()
    print("Verified", len(FILES), "files in", OUTPUT.relative_to(ROOT))
