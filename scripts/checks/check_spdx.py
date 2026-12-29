#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-or-later
"""Check that every source file declares its licence with an SPDX header (ADR 0002)."""

from __future__ import annotations

import re
import subprocess
import sys
from collections.abc import Iterable
from pathlib import Path

LICENCE = "GPL-2.0-or-later"
# The acceptance test and its tests come from Emporium, by the same author.
WITH_REUSED_CODE = f"{LICENCE} AND BSD-3-Clause"
REUSED_CODE = {
    "scripts/acceptance/vm-acceptance.sh",
    "scripts/acceptance/vm-acceptance-guest.sh",
    "tests/acceptance/fake-vboxmanage.sh",
    "tests/acceptance/test_vm_acceptance.py",
}
# AppStream asks for a permissive licence for its own files.
OTHER_LICENCES = {".metainfo.xml.in": "CC0-1.0"}
SOURCE_SUFFIXES = {
    *{".cfg", ".ini", ".toml", ".yaml", ".yml"},
    *{".js", ".py", ".qml", ".sh"},
    *{".in", ".po", ".pot", ".repo", ".spec"},
}
SOURCE_NAMES = {".coveragerc", "LINGUAS"}
SOURCE_DIRECTORIES = (".githooks/", "packaging/", "scripts/")
# The whole expression, up to the end of the line or of an XML comment.
HEADER = re.compile(r"SPDX-License-Identifier:[ \t]*(.*?)[ \t]*(?:-->|\*/)?$", re.MULTILINE)
HEADER_LINES = 5


def is_source(name: str) -> bool:
    path = Path(name)
    if name.startswith(".claude/") or path.suffix == ".md":
        return False
    return path.suffix in SOURCE_SUFFIXES or path.name in SOURCE_NAMES or name.startswith(SOURCE_DIRECTORIES)


def expected_licence(name: str) -> str:
    for ending, licence in OTHER_LICENCES.items():
        if name.endswith(ending):
            return licence
    return WITH_REUSED_CODE if name in REUSED_CODE else LICENCE


def find_problems(root: Path, names: Iterable[str]) -> list[str]:
    """Describe every source file without the right header, one line each."""
    problems = []
    for name in names:
        path = root / name
        if not is_source(name) or not path.is_file():
            continue
        head = "\n".join(path.read_text(encoding="utf-8").splitlines()[:HEADER_LINES])
        match = HEADER.search(head)
        found = match.group(1) if match else "no SPDX header"
        if found != expected_licence(name):
            problems.append(f"{name}: {found}, expected {expected_licence(name)}")
    return problems


def main() -> int:
    command = ["git", "ls-files", "-z", "--cached", "--others", "--exclude-standard"]
    listing = subprocess.run(command, stdout=subprocess.PIPE, text=True, check=True).stdout
    problems = find_problems(Path.cwd(), sorted(filter(None, listing.split("\0"))))
    for problem in problems:
        print(problem, file=sys.stderr)
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
