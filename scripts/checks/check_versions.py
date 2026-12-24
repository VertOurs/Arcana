#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-or-later
"""Check that every file that carries the version number agrees with src/arcana/__init__.py.

The changelog and the AppStream file may have no version yet (nothing released). As soon as they
have one, the newest must be the current one.
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

SOURCE = "src/arcana/__init__.py"
# File, pattern of the version, and whether the version must be there.
COPIES = (
    ("packaging/arcana.spec", r"^Version:\s*(\S+)", True),
    ("packaging/io.github.vertours.Arcana.metainfo.xml.in", r"<release\s[^>]*?version=\"([^\"]+)\"", False),
    ("CHANGELOG.md", r"^## \[(\d[^\]]*)\]", False),
)


def first_match(path: Path, pattern: str) -> str | None:
    match = re.search(pattern, path.read_text(encoding="utf-8"), re.MULTILINE)
    return match.group(1) if match else None


def find_problems(root: Path) -> list[str]:
    """Describe every disagreement, one line each."""
    version = first_match(root / SOURCE, r"^__version__ = \"([^\"]+)\"")
    if version is None:
        return [f"{SOURCE}: no __version__"]
    problems = []
    for name, pattern, required in COPIES:
        if not (root / name).is_file():
            problems.append(f"{name}: missing file")
            continue
        found = first_match(root / name, pattern)
        if found is None and required:
            problems.append(f"{name}: no version")
        elif found is not None and found != version:
            problems.append(f"{name}: version {found}, but {SOURCE} says {version}")
    # A version written by hand in pyproject.toml would be a second source.
    if first_match(root / "pyproject.toml", r"^version\s*=\s*\"([^\"]+)\""):
        problems.append(f"pyproject.toml: the version must stay dynamic, read from {SOURCE}")
    return problems


def main() -> int:
    problems = find_problems(Path.cwd())
    for problem in problems:
        print(problem, file=sys.stderr)
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
