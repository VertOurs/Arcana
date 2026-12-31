# SPDX-License-Identifier: GPL-2.0-or-later
"""Arcana and real tools of Plasma, in a KWin without a screen: open, recognise, close.

Only tools that open without a password. SystemdGenie is left out: without systemd, as in the
container of the CI, it crashes (signal 11).

Nothing here waits for a fixed time: each step waits for what must happen.
"""

from __future__ import annotations

from collections.abc import Callable
from typing import TYPE_CHECKING

import pytest

from arcana.core.catalog import load_catalog
from arcana.core.selection import exists
from arcana.ui.application import APPLICATION_ID

if TYPE_CHECKING:
    from tests.ui.conftest import Arcana, Desktop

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


@pytest.fixture
def arcana(desktop: Desktop, start_arcana: Callable[[str], Arcana]) -> Arcana:
    # Otherwise "Network connections" opens the tool of Mageia, which needs a real system.
    desktop.run_network_manager()
    return start_arcana("en")


def advice(entry_id: str) -> str:
    """What Arcana says beside the tool: only for the printers, whose service is off in a container."""
    (entry,) = [entry for entry in CATALOG.entries if entry.id == entry_id]
    return entry.advice if entry.advice and not exists(entry.advice_without) else ""


def open_tool(desktop: Desktop, arcana: Arcana, words: str, entry: str, window: str) -> None:
    """Open an entry as a user does: type words of its name, press Enter, and see its window in front."""
    assert arcana.press(f"type:{words}")["entries"][0] == entry
    state = arcana.press("Return")
    assert state["message"] == advice(entry)
    assert state["watching"]
    desktop.wait_until(f"the window of {entry}", lambda: desktop.active() == window)


def test_opens_the_right_page_of_system_settings(desktop: Desktop, arcana: Arcana) -> None:
    """All of them from the same window of Arcana, as a user does: it is as before after each one."""
    for entry, title in PAGES.items():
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
    assert arcana.press("look")["message"] == advice(entry)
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
