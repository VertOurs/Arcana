# SPDX-License-Identifier: GPL-2.0-or-later
"""Fixtures shared by the tests."""

from __future__ import annotations

import os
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
