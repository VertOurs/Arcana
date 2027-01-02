#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-or-later
"""Stop hook: Claude may not end its turn while scripts/check.sh is red.

* Skips when scripts/check.sh does not exist yet (start of milestone 0).
* Skips when nothing changed since the last green run (same HEAD and same diff).
* Blocks at most MAX_BLOCKS times in a row per session, so a broken check can
  never trap the session in an endless loop. After that, Claude may stop and
  must report the red check in the resume block of ROADMAP.md.
"""

from __future__ import annotations

import hashlib
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

MAX_BLOCKS = 3
TIMEOUT_SECONDS = 540
TAIL_LINES = 60


def run(root: Path, *args: str) -> str:
    result = subprocess.run(args, cwd=root, capture_output=True, text=True, timeout=30, check=False)
    return result.stdout


def fingerprint(root: Path) -> str:
    digest = hashlib.sha256()
    for args in (("git", "rev-parse", "HEAD"), ("git", "status", "--porcelain"), ("git", "diff", "HEAD")):
        digest.update(run(root, *args).encode())
    return digest.hexdigest()


def state_file(root: Path, name: str) -> Path:
    key = hashlib.sha256(str(root).encode()).hexdigest()[:16]
    return Path(tempfile.gettempdir()) / f"arcana-guard-{key}-{name}"


def read(path: Path) -> str:
    try:
        return path.read_text(encoding="utf-8").strip()
    except OSError:
        return ""


def main() -> int:
    root = Path(os.environ.get("CLAUDE_PROJECT_DIR") or os.getcwd()).resolve()
    check = root / "scripts" / "check.sh"
    if not check.is_file():
        return 0
    try:
        payload = json.load(sys.stdin)
    except json.JSONDecodeError:
        payload = {}
    session = str(payload.get("session_id") or "default") if isinstance(payload, dict) else "default"

    green_file = state_file(root, "green")
    blocks_file = state_file(root, f"blocks-{session}")
    current = fingerprint(root)
    if read(green_file) == current:
        return 0

    try:
        result = subprocess.run(
            ["bash", str(check)],
            cwd=root,
            capture_output=True,
            text=True,
            timeout=TIMEOUT_SECONDS,
            check=False,
        )
        passed, output = result.returncode == 0, result.stdout + result.stderr
    except subprocess.TimeoutExpired:
        passed, output = False, f"scripts/check.sh took more than {TIMEOUT_SECONDS} s."

    if passed:
        green_file.write_text(current, encoding="utf-8")
        blocks_file.unlink(missing_ok=True)
        return 0

    blocks = int(read(blocks_file) or 0) + 1
    if blocks > MAX_BLOCKS:
        blocks_file.unlink(missing_ok=True)
        print(
            "[stop-check] scripts/check.sh is still red after several attempts. "
            "Record it as a blocker in the resume block of ROADMAP.md.",
            file=sys.stderr,
        )
        return 0
    blocks_file.write_text(str(blocks), encoding="utf-8")
    tail = "\n".join(output.strip().splitlines()[-TAIL_LINES:])
    print(
        f"[stop-check] scripts/check.sh is red (attempt {blocks}/{MAX_BLOCKS}). "
        f"Do not stop with a red check: fix it, or if you cannot, record the blocker in "
        f"the resume block of ROADMAP.md.\n--- last lines ---\n{tail}",
        file=sys.stderr,
    )
    return 2


if __name__ == "__main__":
    sys.exit(main())
