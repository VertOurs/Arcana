# SPDX-License-Identifier: GPL-2.0-or-later
"""Fake tools: the tests never start a real one."""

from __future__ import annotations

from collections.abc import Callable
from pathlib import Path

import pytest

from arcana.core import selection


@pytest.fixture
def install(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Callable[..., Path]:
    """Empty the PATH and the system, then return a function that adds a fake command to the PATH."""
    directory = tmp_path / "bin"
    directory.mkdir()
    monkeypatch.setenv("PATH", str(directory))
    monkeypatch.setattr(selection, "ROOT", tmp_path / "root")

    def add(name: str, script: str = "exit 0", first_line: str = "#!/bin/sh") -> Path:
        command = directory / name
        command.write_text(f"{first_line}\n{script}\n", encoding="utf-8")
        command.chmod(0o755)
        return command

    return add


@pytest.fixture
def add_file(install: Callable[..., Path], tmp_path: Path) -> Callable[[str], Path]:
    """A function that adds a file to the empty system of ``install``, by the path of the catalog."""

    def add(path: str) -> Path:
        file = tmp_path / "root" / path.removeprefix("/").replace("*", "64")
        file.parent.mkdir(parents=True, exist_ok=True)
        file.touch()
        return file

    return add


@pytest.fixture
def settings(tmp_path: Path) -> Path:
    """Where the choices of the user are kept in a test: never in the real home."""
    return tmp_path / "config" / "arcana" / "settings.json"
