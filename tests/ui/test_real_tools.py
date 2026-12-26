# SPDX-License-Identifier: GPL-2.0-or-later
"""Arcana and real tools of Plasma, in a KWin without a screen: open, recognise, close.

Only tools that open without a password. SystemdGenie is left out: without systemd, as in the
container of the CI, it crashes (signal 11).

Nothing here waits for a fixed time: each step waits for what must happen.
"""

from __future__ import annotations

import json
import subprocess
import sys
from collections.abc import Iterator
from pathlib import Path
from typing import IO, TYPE_CHECKING, Any

import pytest

from arcana.core.catalog import load_catalog
from arcana.ui.application import APPLICATION_ID, MAIN_QML

if TYPE_CHECKING:
    from tests.ui.conftest import Desktop

CATALOG = load_catalog()
# Each entry that opens System Settings, and the title of its page.
PAGES = {
    "network-connections": "Wi-Fi & Networking",
    "proxy": "Proxy",
    "display": "Display Configuration",
    "night-light": "Night Light",
    "keyboard": "Keyboard",
    "mouse": "Mouse",
    "desktop-effects": "Desktop Effects",
    "date-time": "Date & Time",
    "users": "Users",
    "language": "Region & Language",
    "fonts": "Font Management",
    "login-screen": "Login Screen (SDDM)",
    "printers": "Printers",
    "power": "Power Management",
}
PROBE = Path(__file__).with_name("window_probe.py")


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
def arcana(desktop: Desktop, locale_dir: Path, tmp_path: Path) -> Iterator[Arcana]:
    # Otherwise "Network connections" opens the tool of Mageia, which needs a real system.
    desktop.run_network_manager()
    arcana = Arcana(desktop, locale_dir, tmp_path)
    try:
        desktop.wait_until("the window of Arcana", lambda: desktop.active() == APPLICATION_ID)
        yield arcana
    finally:
        arcana.process.kill()
        arcana.process.communicate()


def open_tool(desktop: Desktop, arcana: Arcana, words: str, entry: str, window: str) -> None:
    """Open an entry as a user does: type words of its name, press Enter, and see its window in front."""
    assert arcana.press(f"type:{words}")["entries"][0] == entry
    state = arcana.press("Return")
    assert state["message"] == ""
    assert state["watching"]
    desktop.wait_until(f"the window of {entry}", lambda: desktop.active() == window)


@pytest.mark.parametrize(("entry", "title"), PAGES.items())
def test_opens_the_right_page_of_system_settings(
    desktop: Desktop, arcana: Arcana, entry: str, title: str
) -> None:
    opens_and_takes_over_when_it_closes(desktop, arcana, entry, "kdesystemsettings", title)


def test_opens_a_neutral_tool(desktop: Desktop, arcana: Arcana) -> None:
    opens_and_takes_over_when_it_closes(desktop, arcana, "free-space", "org.bleachbit.BleachBit", "")


def test_every_page_of_system_settings_is_tried() -> None:
    pages = [
        entry.id
        for entry in CATALOG.entries
        for tool in entry.alternatives
        if tool.command[0] == "systemsettings"
    ]
    assert pages == list(PAGES)


def opens_and_takes_over_when_it_closes(
    desktop: Desktop, arcana: Arcana, entry: str, window: str, title: str
) -> None:
    words = next(found.name for found in CATALOG.entries if found.id == entry)
    open_tool(desktop, arcana, words, entry, window)
    # The right page of System Settings, and not its first one.
    desktop.wait_until(f"the title {title}", lambda: any(title in seen.caption for seen in desktop.windows()))
    desktop.close(window, lambda: not arcana.press("look")["watching"])
    # Arcana has seen the end of the tool, and has nothing to say about it.
    assert arcana.press("look")["message"] == ""
    desktop.wait_until("Arcana in front again", lambda: desktop.active() == APPLICATION_ID)
    # Arcana still works.
    assert arcana.press("Escape")["search"] == ""
    # On Wayland, Mesa complains about the missing graphics card: only what comes from QML counts.
    errors = arcana.errors.read_text(encoding="utf-8")
    assert "qml" not in errors.lower(), errors


def test_shows_what_was_installed_in_another_window(desktop: Desktop, arcana: Arcana) -> None:
    """Emporium already open: the command of Arcana ends at once, and nothing tells when it installs."""
    open_tool(desktop, arcana, "date and time", "date-time", "kdesystemsettings")
    # With the mouse, and the other window still in front.
    state = arcana.press("click:Software")
    assert "Not installed" in str(state["tools"][0])
    desktop.add_command("drakrpm")
    assert "Not installed" in str(arcana.press("look")["tools"][0])
    desktop.focus(APPLICATION_ID)
    desktop.wait_until("the new list", lambda: "Not installed" not in str(arcana.press("look")["tools"][0]))
    desktop.close("kdesystemsettings", lambda: not arcana.press("look")["watching"])


def test_a_tool_stays_open_when_arcana_closes(desktop: Desktop, arcana: Arcana) -> None:
    window = "kdesystemsettings"
    open_tool(desktop, arcana, "date and time", "date-time", window)
    (tool,) = [found for found in desktop.windows() if found.name == window]
    desktop.close(APPLICATION_ID, lambda: arcana.process.poll() is not None)
    assert arcana.process.returncode == 0
    assert [(found.name, found.pid) for found in desktop.windows()] == [(window, tool.pid)]
    # It still answers: it closes when it is asked to.
    desktop.close(window, lambda: desktop.windows() == [])
