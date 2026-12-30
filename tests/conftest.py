# SPDX-License-Identifier: GPL-2.0-or-later
"""Fixtures shared by the tests."""

from __future__ import annotations

import os
import re
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent


@pytest.fixture(scope="session", autouse=True)
def source_tree_first() -> None:
    """Let the programs started by the tests import arcana from src/, installed or not."""
    known = os.environ.get("PYTHONPATH")
    os.environ["PYTHONPATH"] = os.pathsep.join(filter(None, [str(ROOT / "src"), known]))


@pytest.fixture(scope="session")
def locale_dir(tmp_path_factory: pytest.TempPathFactory) -> Path:
    """The translations of the repository, compiled."""
    target = tmp_path_factory.mktemp("locale")
    command = [sys.executable, str(ROOT / "scripts" / "translations.py"), "compile", str(target)]
    subprocess.run(command, check=True)
    return target


@pytest.fixture(scope="session")
def picture_name() -> re.Pattern[str]:
    """The names that the host accepts for a picture of the acceptance test, read in its script."""
    script = (ROOT / "scripts" / "acceptance" / "vm-acceptance.sh").read_text(encoding="utf-8")
    (rule,) = re.findall(r"SHOT\)\n\s+if \[\[ \$argument =~ (\S+) \]\]; then", script)
    return re.compile(rule)


@pytest.fixture(autouse=True)
def settings(tmp_path_factory: pytest.TempPathFactory, monkeypatch: pytest.MonkeyPatch) -> Path:
    """The file of the choices of the user, in a folder of the test.

    For every test: none reads nor writes the settings of the person who runs them (~/.config/arcana).
    The folder does not exist yet, as for a new user.
    """
    folder = tmp_path_factory.mktemp("settings") / "config"
    monkeypatch.setenv("XDG_CONFIG_HOME", str(folder))
    return folder / "arcana" / "settings.json"
