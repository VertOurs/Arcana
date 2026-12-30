# SPDX-License-Identifier: GPL-2.0-or-later
"""Which programs Arcana opens: the ones of the system, never the ones of the home of the user."""

from __future__ import annotations

import os
import time
from pathlib import Path

import pytest

from arcana.core.catalog import Alternative
from arcana.core.commands import find_command
from arcana.core.launcher import Launcher
from arcana.core.selection import is_installed

TOOL = Alternative("Fake Tool", ("fake-tool",), None, ())


@pytest.fixture
def home(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    """The home of the user, empty."""
    folder = tmp_path / "home"
    folder.mkdir()
    monkeypatch.setenv("HOME", str(folder))
    return folder


def add_command(folder: Path, script: str = "exit 0") -> str:
    folder.mkdir(parents=True, exist_ok=True)
    command = folder / "fake-tool"
    command.write_text(f"#!/bin/sh\n{script}\n", encoding="utf-8")
    command.chmod(0o755)
    return str(command)


def look_in(monkeypatch: pytest.MonkeyPatch, *folders: Path | str) -> None:
    monkeypatch.setenv("PATH", os.pathsep.join(map(str, folders)))


@pytest.mark.parametrize("folder", [".local/bin", "bin", "a/../bin", "."])
def test_a_command_of_the_home_is_not_a_tool(
    home: Path, monkeypatch: pytest.MonkeyPatch, folder: str
) -> None:
    add_command(home / folder)
    look_in(monkeypatch, f"{home}/{folder}")
    assert find_command("fake-tool") is None
    assert not is_installed(TOOL)
    with pytest.raises(FileNotFoundError) as error:
        Launcher().start(TOOL)
    # The reason that the window displays.
    assert error.value.strerror == "No such file or directory"


def test_starts_the_command_of_the_system_not_the_one_of_the_home(
    home: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    result = tmp_path / "started"
    script = f"echo \"$0\" > '{result}'"
    add_command(home / ".local" / "bin", script)
    # As /usr/local/bin and /usr/bin: the first one wins.
    local = add_command(tmp_path / "local", script)
    add_command(tmp_path / "bin", script)
    look_in(monkeypatch, home / ".local" / "bin", tmp_path / "local", tmp_path / "bin")
    assert find_command("fake-tool") == local
    assert is_installed(TOOL)
    launcher = Launcher()
    launcher.start(TOOL)
    deadline = time.monotonic() + 10
    while not (ended := launcher.ended()):
        assert time.monotonic() < deadline, "the fake tool did not end"
        time.sleep(0.01)
    # What ended is the tool of the catalog: the messages keep its name.
    assert ended == [(TOOL, 0)]
    assert result.read_text(encoding="utf-8") == f"{local}\n"


@pytest.mark.parametrize("path", ["", ".", ":", "bin", "./bin", "~/bin"])
def test_ignores_empty_and_relative_folders(
    home: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch, path: str
) -> None:
    for folder in (tmp_path, tmp_path / "bin", tmp_path / "~" / "bin"):
        add_command(folder)
    monkeypatch.chdir(tmp_path)
    look_in(monkeypatch, path)
    assert find_command("fake-tool") is None


def test_without_any_path(home: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("PATH")
    assert find_command("sh") is None


def test_a_link_does_not_hide_a_folder_of_the_home(
    home: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    add_command(home / "tools")
    (tmp_path / "link").symlink_to(home / "tools")
    look_in(monkeypatch, tmp_path / "link")
    assert find_command("fake-tool") is None
    # The other way round: the user chooses where a link of the home leads.
    add_command(tmp_path / "elsewhere")
    (home / "bin").symlink_to(tmp_path / "elsewhere")
    look_in(monkeypatch, home / "bin")
    assert find_command("fake-tool") is None


def test_a_home_with_almost_the_same_name_is_not_the_home(
    home: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    command = add_command(tmp_path / "home-of-the-tools")
    look_in(monkeypatch, tmp_path / "home-of-the-tools")
    assert find_command("fake-tool") == command
