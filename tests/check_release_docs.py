"""Reject releases whose main documentation/installer still references old versions."""
from pathlib import Path
import re
from StremioPL.version import VERSION as modern
from legacy.StremioPL.version import VERSION as legacy

root = Path(__file__).resolve().parents[1]
repo = "https://github.com/trebor099/enigma2-stremio"
for path in ("README.md", "README.pl.md", "INSTALL.md", "INSTRUKCJA.md"):
    body = (root / path).read_text(encoding="utf-8")
    for tag in ("v" + modern, "legacy-v" + legacy):
        assert repo + "/releases/tag/" + tag in body, (path, tag)
    assert "https://raw.githubusercontent.com/trebor099/enigma2-stremio/main/install.sh" in body, path

tail = (root / "packaging/install-tail.sh").read_text()
assert re.search(r"^version=" + re.escape(modern) + r"$", tail, re.M)
assert re.search(r"^\s*2\) version=" + re.escape(legacy) + r";", tail, re.M)
assert (root / "install.sh").read_bytes() == (
    b"#!/bin/sh\n" + (root / "packaging/detect-python.sh").read_bytes()
    + (root / "packaging/install-tail.sh").read_bytes())
for folder, package in (
    ("release-assets", "StremioPL_" + modern + "_all.ipk"),
    ("release-assets/legacy", "StremioPL_" + legacy + "_py2_all.ipk"),
):
    directory = root / folder
    assert {p.name for p in directory.glob("*.ipk")} == {package}, folder
    assert (directory / "SHA256SUMS").read_text().split()[-1] == package, folder

print("Current Python 3 and Legacy releases, PL/EN docs, and installer match.")
