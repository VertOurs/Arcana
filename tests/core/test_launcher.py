# SPDX-License-Identifier: GPL-2.0-or-later
"""Launch of fake tools, written by the fixture ``install``."""

from __future__ import annotations

import os
import signal
import subprocess
import sys
import time
from collections.abc import Callable
from pathlib import Path

import pytest

from arcana.core.catalog import Alternative
from arcana.core.launcher import Launcher

TOOL = Alternative("Fake Tool", ("fake-tool", "two words", "$HOME; exit 9"), None, ())
SLEEP = "exec /bin/sleep 30"


def wait_for_end(launcher: Launcher) -> list[tuple[Alternative, int]]:
    deadline = time.monotonic() + 10
    while not (ended := launcher.ended()):
        assert time.monotonic() < deadline, "the fake tool did not end"
        time.sleep(0.01)
    return ended


def wait_for_text(path: Path) -> str:
    deadline = time.monotonic() + 10
    while not (path.exists() and path.read_text(encoding="utf-8").endswith("\n")):
        assert time.monotonic() < deadline, f"{path} was not written"
        time.sleep(0.01)
    return path.read_text(encoding="utf-8")


def test_gives_the_exit_status_once(install: Callable[..., Path]) -> None:
    install("fake-tool", "exit 3")
    launcher = Launcher()
    launcher.start(TOOL)
    assert wait_for_end(launcher) == [(TOOL, 3)]
    assert not launcher.is_waiting
    assert launcher.ended() == []


def test_never_uses_a_shell(install: Callable[..., Path], tmp_path: Path) -> None:
    result = tmp_path / "arguments"
    install("fake-tool", f"printf '%s|' \"$@\" > '{result}'")
    launcher = Launcher()
    launcher.start(TOOL)
    assert wait_for_end(launcher) == [(TOOL, 0)]
    assert result.read_text(encoding="utf-8") == "two words|$HOME; exit 9|"


def test_does_not_wait_for_a_tool(install: Callable[..., Path], tmp_path: Path) -> None:
    pid_file = tmp_path / "pid"
    install("fake-tool", f"echo $$ > '{pid_file}'\n{SLEEP}")
    launcher = Launcher()
    launcher.start(TOOL)
    pid = int(wait_for_text(pid_file))
    assert launcher.ended() == []
    assert launcher.is_waiting
    os.kill(pid, signal.SIGTERM)
    assert wait_for_end(launcher) == [(TOOL, -signal.SIGTERM)]


def test_a_tool_goes_on_when_arcana_ends(install: Callable[..., Path], tmp_path: Path) -> None:
    pid_file = tmp_path / "pid"
    install("fake-tool", f"echo $$ > '{pid_file}'\n{SLEEP}")
    code = (
        "from arcana.core.catalog import Alternative\n"
        "from arcana.core.launcher import Launcher\n"
        "Launcher().start(Alternative('Fake Tool', ('fake-tool',), None, ()))\n"
    )
    # capture_output waits until nobody holds the output any more: a tool that kept it would block here.
    subprocess.run([sys.executable, "-c", code], capture_output=True, timeout=10, check=True)
    pid = int(wait_for_text(pid_file))
    try:
        assert os.getsid(pid) == pid
    finally:
        os.kill(pid, signal.SIGTERM)


def test_a_double_click_starts_one_tool(
    install: Callable[..., Path], tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    result = tmp_path / "starts"
    install("fake-tool", f"echo start >> '{result}'")
    install("other-tool", f"echo other >> '{result}'")
    now = 100.0
    monkeypatch.setattr("time.monotonic", lambda: now)
    launcher = Launcher()
    launcher.start(TOOL)
    now = 100.9
    launcher.start(TOOL)
    launcher.start(Alternative("Other", ("other-tool",), None, ()))
    launcher.start(TOOL)
    now = 102.0
    launcher.start(TOOL)
    monkeypatch.undo()
    ended: list[tuple[Alternative, int]] = []
    while launcher.is_waiting:
        ended += wait_for_end(launcher)
    assert sorted(result.read_text(encoding="utf-8").split()) == ["other", "start", "start", "start"]


def test_reports_a_missing_command(install: Callable[..., Path]) -> None:
    launcher = Launcher()
    with pytest.raises(FileNotFoundError):
        launcher.start(TOOL)
    assert not launcher.is_waiting


def test_reports_a_command_the_system_refuses(install: Callable[..., Path]) -> None:
    install("fake-tool", first_line="not a program")
    with pytest.raises(OSError, match="Exec format error"):
        Launcher().start(TOOL)
