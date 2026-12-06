#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""SessionStart hook: puts the resume point in Claude's context.

Plain stdout of a SessionStart hook is added to Claude's context.
"""

from __future__ import annotations

import os
import re
import subprocess
from pathlib import Path

RESUME = re.compile(r"<!-- RESUME:START -->(.*?)<!-- RESUME:END -->", re.DOTALL)


def git(root: Path, *args: str) -> str:
    result = subprocess.run(
        ["git", "-C", str(root), *args], capture_output=True, text=True, timeout=10, check=False
    )
    return result.stdout.strip()


def main() -> None:
    root = Path(os.environ.get("CLAUDE_PROJECT_DIR") or os.getcwd()).resolve()
    print("## Session context (from .claude/hooks/session_start.py)")
    print(f"Branch: {git(root, 'rev-parse', '--abbrev-ref', 'HEAD') or 'unknown'}")
    log = git(root, "log", "--oneline", "-5")
    if log:
        print("Last commits:\n" + log)
    status = git(root, "status", "--short")
    print("Uncommitted changes:\n" + status if status else "Working tree clean.")
    try:
        roadmap = (root / "ROADMAP.md").read_text(encoding="utf-8")
    except OSError:
        roadmap = ""
    match = RESUME.search(roadmap)
    if match:
        print("Resume block (ROADMAP.md):" + match.group(1).rstrip())
    print(
        "Reminder: follow CLAUDE.md. Check that the resume block matches the repository; "
        "if it does not, say so and fix docs/internal/STATE.md first."
    )


if __name__ == "__main__":
    main()
