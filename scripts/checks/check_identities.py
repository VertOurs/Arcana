#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-or-later
"""Check that no commit shows a personal address, nor another name than VertOurs for the owner.

The history of a public repository stays public: a name or an address cannot be taken back.
Only noreply addresses are accepted. GitHub gives one to every account (Settings, Emails).
"""

from __future__ import annotations

import re
import subprocess
import sys
from collections.abc import Iterable

OWNER = "VertOurs"
OWNER_ADDRESS = re.compile(rf"(\d+\+)?{OWNER}@users\.noreply\.github\.com", re.IGNORECASE)
NOREPLY = re.compile(r"noreply@(github|anthropic)\.com|[^@\s]+@users\.noreply\.github\.com", re.IGNORECASE)


def find_problems(lines: Iterable[str]) -> list[str]:
    """Describe every wrong identity, one line each, without repeating the name or the address.

    Each line holds: short commit id, role (author or committer), name, address, separated by tabs.
    """
    problems = []
    for line in lines:
        commit, role, name, address = line.split("\t")
        if not NOREPLY.fullmatch(address):
            problems.append(f"{commit}: the {role} has an address that is not a noreply address")
        elif OWNER_ADDRESS.fullmatch(address) and name != OWNER:
            problems.append(f"{commit}: the {role} is {OWNER} under another name")
    return problems


def main() -> int:
    template = "%h%x09author%x09%an%x09%ae%n%h%x09committer%x09%cn%x09%ce"
    command = ["git", "log", f"--format={template}"]
    listing = subprocess.run(command, stdout=subprocess.PIPE, text=True, check=True).stdout
    problems = find_problems(filter(None, listing.splitlines()))
    for problem in problems:
        print(problem, file=sys.stderr)
    if problems:
        print("Set user.name and user.email in git, see CONTRIBUTING.md.", file=sys.stderr)
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
