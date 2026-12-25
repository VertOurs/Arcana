# SPDX-License-Identifier: GPL-2.0-or-later
"""Fake tools: the tests never start a real one."""

from __future__ import annotations

from collections.abc import Callable
from pathlib import Path

import pytest


@pytest.fixture
def install(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Callable[..., Path]:
    """Empty the PATH, then return a function that adds a fake command to it."""
    directory = tmp_path / "bin"
    directory.mkdir()
    monkeypatch.setenv("PATH", str(directory))

    def add(name: str, script: str = "exit 0", first_line: str = "#!/bin/sh") -> Path:
        command = directory / name
        command.write_text(f"{first_line}\n{script}\n", encoding="utf-8")
        command.chmod(0o755)
        return command

    return add
