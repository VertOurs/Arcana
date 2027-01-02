# SPDX-License-Identifier: GPL-2.0-or-later
"""scripts/rpm-lifecycle.sh says what it did not try, with a fake git and without a container."""

from __future__ import annotations

import os
import shutil
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
# The version of the older commit. The archives are not opened: no container runs.
GIT = """#!/bin/sh
[ "$1" != show ] || echo "__version__ = \\"$OLD_VERSION\\""
"""


@pytest.mark.parametrize(
    ("old", "steps", "ran", "last"),
    [
        ("1.0.0", ["update", "remove"], ["build", "update", "remove"], "All steps passed."),
        ("2.0.0", ["update", "remove"], ["build", "remove"], "The other steps passed."),
        ("2.0.0", ["remove"], ["build", "remove"], "All steps passed."),
    ],
)
def test_the_same_version_is_not_an_update(
    tmp_path: Path, old: str, steps: list[str], ran: list[str], last: str
) -> None:
    for name in ("scripts/rpm-lifecycle.sh", "packaging/ci/image.txt"):
        tmp_path.joinpath(name).parent.mkdir(parents=True)
        shutil.copy(ROOT / name, tmp_path / name)
    package = tmp_path / "src" / "arcana" / "__init__.py"
    package.parent.mkdir(parents=True)
    package.write_text('__version__ = "2.0.0"\n', encoding="utf-8")
    git = tmp_path / "bin" / "git"
    git.parent.mkdir()
    git.write_text(GIT, encoding="utf-8")
    git.chmod(0o755)
    environment = os.environ | {
        "CONTAINER_ENGINE": "true",
        "OLD_VERSION": old,
        "PATH": f"{git.parent}:{os.environ['PATH']}",
    }
    said = subprocess.run(
        ["bash", str(tmp_path / "scripts" / "rpm-lifecycle.sh"), *steps],
        env=environment,
        capture_output=True,
        text=True,
        check=True,
    ).stdout.splitlines()
    assert [line.split()[1] for line in said if line.startswith("== ")] == ran
    assert said[-1] == last
    skipped = [line for line in said if line.startswith("update: NOT TRIED, origin/main already has the")]
    # At the start, and at the end, where it is read.
    assert len(skipped) == (2 if last.startswith("The other") else 0)
