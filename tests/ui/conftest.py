# SPDX-License-Identifier: GPL-2.0-or-later
"""Fixtures shared by the tests of the interface."""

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
from typing import IO, Any, Protocol

import pytest
from PySide6.QtCore import QLibraryInfo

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
FOCUS = """
workspace.activeWindow = workspace.stackingOrder.find(window => String(window.resourceClass) === "%s");
"""


@pytest.fixture
def require() -> Callable[[bool, str], None]:
    """Skip a test that this system cannot run. In the CI job of Mageia, nothing may be missing."""

    def check(present: bool, reason: str) -> None:
        if present:
            return
        if os.environ.get("ARCANA_REQUIRE_KIRIGAMI"):
            pytest.fail(reason)
        pytest.skip(reason)

    return check


@pytest.fixture
def qml_module() -> Callable[[str], bool]:
    """Tell whether a QML module, "org.kde.kirigami" for example, is installed for this Qt."""
    imports = Path(QLibraryInfo.path(QLibraryInfo.LibraryPath.QmlImportsPath))
    return lambda name: imports.joinpath(*name.split("."), "qmldir").is_file()


@pytest.fixture
def kirigami(require: Callable[[bool, str], None], qml_module: Callable[[str], bool]) -> None:
    require(qml_module("org.kde.kirigami"), "window test: Kirigami is not installed for this Qt")


def _luminance(color: str) -> float:
    """How bright a colour is, from 0 to 1, by the formula of WCAG 2.2."""
    parts = [int(color[place : place + 2], 16) / 255 for place in (1, 3, 5)]
    red, green, blue = (
        part / 12.92 if part <= 0.04045 else ((part + 0.055) / 1.055) ** 2.4 for part in parts
    )
    return 0.2126 * red + 0.7152 * green + 0.0722 * blue


@pytest.fixture
def luminance() -> Callable[[str], float]:
    return _luminance


@pytest.fixture
def contrast() -> Callable[[str, str], float]:
    """The contrast of two colours, from 1 to 21, by the formula of WCAG 2.2."""

    def measure(color: str, behind: str) -> float:
        dark, light = sorted((_luminance(color), _luminance(behind)))
        return (light + 0.05) / (dark + 0.05)

    return measure


def wait_until[T](what: str, ask: Callable[[], T | None]) -> T:
    """Ask again until the answer is true, and return it."""
    deadline = time.monotonic() + PATIENCE
    while not (answer := ask()):
        assert time.monotonic() < deadline, f"after {PATIENCE} seconds, still waiting for: {what}"
        time.sleep(0.1)
    return answer


@pytest.fixture(name="wait_until")
def wait_until_fixture() -> Callable[..., Any]:
    return wait_until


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
        # The files of this system, and nothing else that runs than what a test adds.
        self.root = folder / "root"
        self.root.mkdir()
        self.root.joinpath("usr").symlink_to("/usr")
        self.environment["ARCANA_TEST_ROOT"] = str(self.root)
        self.commands = folder / "commands"
        self.commands.mkdir()
        self.environment["PATH"] = f"{self.commands}:{os.environ['PATH']}"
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
            # As the real Plasma. No X server runs here: nothing reads the file.
            "XAUTHORITY": str(folder / "xauthority"),
            "XDG_CURRENT_DESKTOP": "KDE",
            "XDG_SESSION_TYPE": "wayland",
        }

    wait_until = staticmethod(wait_until)

    def run_network_manager(self) -> None:
        """Let NetworkManager look as if it was running. The catalog looks for this folder."""
        self.root.joinpath("sys/fs/cgroup/system.slice/NetworkManager.service").mkdir(parents=True)

    def add_command(self, name: str, script: str = "exit 0") -> None:
        """Install a fake command, which does nothing without a script."""
        command = self.commands / name
        command.write_text(f"#!/bin/sh\n{script}\n", encoding="utf-8")
        command.chmod(0o755)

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

        windows = [Window(**values) for values in json.loads(self.wait_until("the answer of KWin", answer))]
        # KWin sometimes lists one with neither name nor title: there is nothing to see in it.
        return [window for window in windows if window.name or window.caption]

    def active(self) -> str:
        """The name of the active window."""
        return next((window.name for window in self.windows() if window.active), "")

    def close_active(self) -> None:
        """Close the front window, as Alt+F4 does."""
        self.run_script("workspace.activeWindow.closeWindow();")

    def focus(self, name: str) -> None:
        """Bring the window of a program to the front, as a click on it does."""
        self.run_script(FOCUS % name)

    def close(self, name: str, is_over: Callable[[], bool]) -> None:
        """Close the windows of a program as their close button does, until the program is over.

        One time is not always enough: BleachBit opens its preferences over its window at its first start.
        """

        def close_and_look() -> bool:
            self.run_script(CLOSE % name)
            return is_over()

        self.wait_until(f"the end of {name}", close_and_look)


class HasArcana(Protocol):
    """What Arcana needs of a desktop: a folder for its messages, and the variables of the session."""

    folder: Path
    environment: dict[str, str]


class Arcana:
    """Arcana in the desktop. Each step is a line for window_probe.py, which answers with its state."""

    def __init__(self, desktop: HasArcana, locale_dir: Path, language: str) -> None:
        self.errors = desktop.folder / "arcana.log"
        with self.errors.open("w") as errors:
            self.process = subprocess.Popen(
                [sys.executable, str(PROBE), str(locale_dir), language, str(MAIN_QML), "stdin"],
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
        desktop.wait_until("the start of KWin", desktop.is_ready)
        yield desktop
    finally:
        desktop.stop()


@pytest.fixture
def run_arcana(locale_dir: Path) -> Iterator[Callable[..., Arcana]]:
    """A function that starts Arcana in a desktop, in English without another language."""
    started: list[Arcana] = []

    def start(desktop: HasArcana, language: str = "en") -> Arcana:
        arcana = Arcana(desktop, locale_dir, language)
        started.append(arcana)
        return arcana

    try:
        yield start
    finally:
        for arcana in started:
            arcana.process.kill()
            arcana.process.communicate()


@pytest.fixture
def start_arcana(desktop: Desktop, run_arcana: Callable[..., Arcana]) -> Callable[[str], Arcana]:
    """A function that starts Arcana in a language, and waits for its window."""

    def start(language: str) -> Arcana:
        arcana = run_arcana(desktop, language)
        desktop.wait_until("the window of Arcana", lambda: desktop.active() == APPLICATION_ID)
        return arcana

    return start
