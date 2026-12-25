# SPDX-License-Identifier: GPL-2.0-or-later
"""Arcana and real tools of Plasma, in a KWin without a screen: open, recognise, close.

Only tools that open without a password. SystemdGenie is left out: without systemd, as in the
container of the CI, it crashes (signal 11).

Nothing here waits for a fixed time: each step waits for what must happen.
"""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
import time
from collections.abc import Callable, Iterator
from dataclasses import dataclass
from pathlib import Path
from typing import IO, Any

import pytest

from arcana.ui.application import APPLICATION_ID, MAIN_QML

PROBE = Path(__file__).with_name("window_probe.py")
SOCKET = "arcana-test-0"
PATIENCE = 60

LIST = """
const windows = workspace.stackingOrder.map(window => ({
    name: String(window.resourceClass), caption: String(window.caption), active: window.active,
    pid: window.pid}));
print("%s" + JSON.stringify(windows));
"""
CLOSE = """
for (const window of workspace.stackingOrder.filter(window => String(window.resourceClass) === "%s")) {
    window.closeWindow();
}
"""


def wait_until[T](what: str, ask: Callable[[], T | None]) -> T:
    """Ask again until the answer is true, and return it."""
    deadline = time.monotonic() + PATIENCE
    while not (answer := ask()):
        assert time.monotonic() < deadline, f"after {PATIENCE} seconds, still waiting for: {what}"
        time.sleep(0.1)
    return answer


@dataclass(frozen=True)
class Window:
    name: str
    caption: str
    active: bool
    pid: int


class Desktop:
    """A KWin without a screen, with its own session bus, home and settings."""

    def __init__(self, folder: Path) -> None:
        self.folder = folder
        runtime = folder / "runtime"
        runtime.mkdir(mode=0o700)
        home = folder / "home"
        home.mkdir()
        kept = {name: value for name, value in os.environ.items() if not name.startswith(("XDG_", "QT_"))}
        self.environment = kept | {
            "HOME": str(home),
            "LANGUAGE": "en",
            "XDG_RUNTIME_DIR": str(runtime),
            "QT_FORCE_STDERR_LOGGING": "1",
            # What the scripts of KWin print.
            "QT_LOGGING_RULES": "js.debug=true",
        }
        self.scripts = 0
        self.log = folder / "kwin.log"
        self.bus = subprocess.Popen(
            ["dbus-daemon", "--session", "--nofork", "--print-address=1"],
            env=self.environment,
            stdout=subprocess.PIPE,
            stderr=subprocess.DEVNULL,
            text=True,
        )
        assert self.bus.stdout
        self.environment["DBUS_SESSION_BUS_ADDRESS"] = self.bus.stdout.readline().strip()
        size = ("--width", "1280", "--height", "800")
        with self.log.open("w") as log:
            self.kwin = subprocess.Popen(
                ["kwin_wayland", "--virtual", *size, "--socket", SOCKET, "--no-lockscreen"],
                env=self.environment,
                stdout=log,
                stderr=log,
            )
        self.environment |= {
            "QT_QPA_PLATFORM": "wayland",
            "QT_QPA_PLATFORMTHEME": "kde",
            "QT_QUICK_BACKEND": "software",
            "WAYLAND_DISPLAY": SOCKET,
            "XDG_CURRENT_DESKTOP": "KDE",
            "XDG_SESSION_TYPE": "wayland",
        }

    def is_ready(self) -> bool:
        assert self.kwin.poll() is None, self.log.read_text(encoding="utf-8")
        return self.call("/Scripting", "org.freedesktop.DBus.Peer.Ping") is not None

    def stop(self) -> None:
        for process in (self.kwin, self.bus):
            process.terminate()
            process.wait(timeout=PATIENCE)

    def call(self, path: str, method: str, *arguments: str) -> str | None:
        """Call KWin on the session bus. None when it does not answer."""
        target = ["--session", "--timeout", "10", "--dest", "org.kde.KWin", "--object-path", path]
        command = ["gdbus", "call", *target, "--method", method, *arguments]
        result = subprocess.run(command, env=self.environment, capture_output=True, text=True, check=False)
        return result.stdout.strip() if result.returncode == 0 else None

    def run_script(self, text: str) -> None:
        self.scripts += 1
        name = f"arcana-{self.scripts}"
        file = self.folder / f"{name}.js"
        file.write_text(text, encoding="utf-8")
        # The answer looks like "(0,)": the number of the script.
        loaded = self.call("/Scripting", "org.kde.kwin.Scripting.loadScript", str(file), name)
        assert loaded, "KWin did not load the script"
        path = f"/Scripting/Script{loaded.strip('(),')}"
        assert self.call(path, "org.kde.kwin.Script.run") is not None
        assert self.call("/Scripting", "org.kde.kwin.Scripting.unloadScript", name) is not None

    def windows(self) -> list[Window]:
        """The windows, the front one last."""
        mark = f"windows-{self.scripts}:"
        self.run_script(LIST % mark)

        def answer() -> str | None:
            log = self.log.read_text(encoding="utf-8", errors="replace")
            found = [line for line in log.splitlines(keepends=True) if mark in line and line.endswith("\n")]
            return found[0].partition(mark)[2] if found else None

        return [Window(**values) for values in json.loads(wait_until("the answer of KWin", answer))]

    def active(self) -> str:
        """The name of the active window."""
        return next((window.name for window in self.windows() if window.active), "")

    def close(self, name: str, is_over: Callable[[], bool]) -> None:
        """Close the windows of a program as their close button does, until the program is over.

        One time is not always enough: BleachBit opens its preferences over its window at its first start.
        """

        def close_and_look() -> bool:
            self.run_script(CLOSE % name)
            return is_over()

        wait_until(f"the end of {name}", close_and_look)


class Arcana:
    """Arcana in the desktop. Each step is a line for window_probe.py, which answers with its state."""

    def __init__(self, desktop: Desktop, locale_dir: Path, folder: Path) -> None:
        self.errors = folder / "arcana.log"
        with self.errors.open("w") as errors:
            self.process = subprocess.Popen(
                [sys.executable, str(PROBE), str(locale_dir), "en", str(MAIN_QML), "stdin"],
                env=desktop.environment,
                stdin=subprocess.PIPE,
                stdout=subprocess.PIPE,
                stderr=errors,
                text=True,
            )
        self.state()

    def state(self) -> dict[str, Any]:
        line = self.pipe(self.process.stdout).readline()
        assert line, f"Arcana ended: {self.errors.read_text(encoding='utf-8')}"
        state = json.loads(line)
        assert isinstance(state, dict)
        return state

    def press(self, step: str) -> dict[str, Any]:
        keyboard = self.pipe(self.process.stdin)
        keyboard.write(f"{step}\n")
        keyboard.flush()
        return self.state()

    @staticmethod
    def pipe(pipe: IO[str] | None) -> IO[str]:
        assert pipe
        return pipe


@pytest.fixture
def desktop(kirigami: None, require: Callable[[bool, str], None], tmp_path: Path) -> Iterator[Desktop]:
    for command in ("kwin_wayland", "dbus-daemon", "gdbus", "systemsettings", "bleachbit"):
        require(shutil.which(command) is not None, f"test with real tools: {command} is not installed")
    desktop = Desktop(tmp_path)
    try:
        wait_until("the start of KWin", desktop.is_ready)
        yield desktop
    finally:
        desktop.stop()


@pytest.fixture
def arcana(desktop: Desktop, locale_dir: Path, tmp_path: Path) -> Iterator[Arcana]:
    arcana = Arcana(desktop, locale_dir, tmp_path)
    try:
        wait_until("the window of Arcana", lambda: desktop.active() == APPLICATION_ID)
        yield arcana
    finally:
        arcana.process.kill()
        arcana.process.communicate()


def open_tool(desktop: Desktop, arcana: Arcana, words: str, entry: str, window: str) -> None:
    """Open an entry as a user does: type words of its name, press Enter, and see its window in front."""
    assert arcana.press(f"type:{words}")["entries"] == [entry]
    state = arcana.press("Return")
    assert state["message"] == ""
    assert state["watching"]
    wait_until(f"the window of {entry}", lambda: desktop.active() == window)


@pytest.mark.parametrize(
    ("words", "entry", "window"),
    [
        ("date and time", "date-time", "kdesystemsettings"),
        ("network connections", "network-connections", "kdesystemsettings"),
        ("free up space", "free-space", "org.bleachbit.BleachBit"),
    ],
)
def test_opens_a_tool_and_takes_over_when_it_closes(
    desktop: Desktop, arcana: Arcana, words: str, entry: str, window: str
) -> None:
    open_tool(desktop, arcana, words, entry, window)
    desktop.close(window, lambda: not arcana.press("look")["watching"])
    # Arcana has seen the end of the tool, and has nothing to say about it.
    assert arcana.press("look")["message"] == ""
    wait_until("Arcana in front again", lambda: desktop.active() == APPLICATION_ID)
    # Arcana still works.
    assert arcana.press("Escape")["search"] == ""
    # On Wayland, Mesa complains about the missing graphics card: only what comes from QML counts.
    errors = arcana.errors.read_text(encoding="utf-8")
    assert "qml" not in errors.lower(), errors


def test_a_tool_stays_open_when_arcana_closes(desktop: Desktop, arcana: Arcana) -> None:
    window = "kdesystemsettings"
    open_tool(desktop, arcana, "date and time", "date-time", window)
    (tool,) = [found for found in desktop.windows() if found.name == window]
    desktop.close(APPLICATION_ID, lambda: arcana.process.poll() is not None)
    assert arcana.process.returncode == 0
    assert [(found.name, found.pid) for found in desktop.windows()] == [(window, tool.pid)]
    # It still answers: it closes when it is asked to.
    desktop.close(window, lambda: desktop.windows() == [])
