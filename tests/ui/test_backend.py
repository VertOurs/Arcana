# SPDX-License-Identifier: GPL-2.0-or-later
"""The timer that looks at the open tools: it runs only while a tool is open."""

from __future__ import annotations

import time
from collections.abc import Callable

import pytest
from PySide6.QtCore import QCoreApplication, QTimer, QUrl

from arcana import __version__
from arcana.core.control_center import Answer, ControlCenter, Ending, Item, Task, Tool
from arcana.ui import backend
from arcana.ui.backend import Backend
from arcana.ui.images import IMAGES


class FakeCenter(ControlCenter):
    """A control center with one tool, that the test opens and closes."""

    waiting = False
    ended: tuple[Ending, ...] = ()
    arrived: Answer | None = None

    def __init__(self) -> None:
        pass

    def open(self, entry_id: str) -> Answer:
        self.waiting = entry_id == "installed"
        return Answer(self.waiting, entry_id, not self.waiting)

    def entries(self, category_id: str) -> list[Item]:
        return [Item(category_id, "Name", "Description.", "", can_change=True)]

    def search(self, query: str) -> list[Item]:
        return [Item(query, "Name", "Description.", "Not installed")]

    def tasks(self) -> list[Task]:
        tool = Tool("desk-tool", "Desk Tool", "Note", "", False, True, current=True, default=True)
        return [Task("disks", "Disks", "Desk Tool", "About.", True, (tool,))]

    def prefer(self, entry_id: str, command: str) -> str:
        return f"{entry_id} with {command}: refused"

    def has_choices(self) -> bool:
        return True

    def forget_choices(self) -> str:
        return "nothing forgotten"

    def install_tool(self, entry_id: str, command: str) -> Answer:
        self.waiting = True
        return Answer(True, f"installing {command} for {entry_id}")

    def view(self) -> str:
        return "list"

    def choose_view(self, view: str) -> str:
        return f"{view}: refused"

    def install(self, entry_id: str) -> Answer:
        self.waiting = True
        return Answer(True, f"installing {entry_id}")

    def arrival(self) -> Answer | None:
        found, self.arrived = self.arrived, None
        return found

    @property
    def is_waiting(self) -> bool:
        return self.waiting

    def endings(self) -> list[Ending]:
        found, self.ended = self.ended, ()
        return list(found)


@pytest.fixture
def center() -> FakeCenter:
    return FakeCenter()


@pytest.fixture
def bridge(center: FakeCenter, monkeypatch: pytest.MonkeyPatch) -> Backend:
    monkeypatch.setattr(backend, "INTERVAL", 5)
    return Backend(center, QCoreApplication.instance() or QCoreApplication([]))


def is_running(bridge: Backend) -> bool:
    timer = bridge.findChild(QTimer)
    assert isinstance(timer, QTimer)
    return timer.isActive()


def wait_until(condition: Callable[[], bool]) -> None:
    deadline = time.monotonic() + 10
    while not condition():
        assert time.monotonic() < deadline, "it did not happen"
        QCoreApplication.processEvents()
        time.sleep(0.001)


def test_the_timer_runs_only_while_a_tool_is_open(bridge: Backend, center: FakeCenter) -> None:
    assert not is_running(bridge)
    missing = {"started": False, "message": "missing", "can_install": True, "error": False, "advice": ""}
    assert bridge.open("missing") == missing
    assert not is_running(bridge)
    opened = {"started": True, "message": "installed", "can_install": False, "error": False, "advice": ""}
    assert bridge.open("installed") == opened
    assert is_running(bridge)
    # Still running after a look at a tool that is still open.
    looked: list[str] = []
    bridge.toolFailed.connect(looked.append)
    center.ended = (Ending(True, "another tool"),)
    wait_until(lambda: bool(looked))
    assert is_running(bridge)
    center.waiting = False
    wait_until(lambda: not is_running(bridge))


def test_tells_an_error_from_a_tool_that_did_not_open(bridge: Backend, center: FakeCenter) -> None:
    failed: list[str] = []
    not_opened: list[str] = []
    bridge.toolFailed.connect(failed.append)
    bridge.toolNotOpened.connect(not_opened.append)
    center.ended = (Ending(True, "error"), Ending(False, "closed"))
    bridge.open("installed")
    center.waiting = False
    wait_until(lambda: not is_running(bridge))
    assert (failed, not_opened) == (["error"], ["closed"])


def test_looks_at_the_installer_until_it_ends(bridge: Backend, center: FakeCenter) -> None:
    said: list[str] = []
    ended: list[bool] = []
    for signal in (bridge.toolFailed, bridge.toolNotOpened):
        signal.connect(said.append)
    bridge.toolEnded.connect(lambda: ended.append(is_running(bridge)))
    installing = {
        "started": True,
        "message": "installing tool",
        "can_install": False,
        "error": False,
        "advice": "",
    }
    assert bridge.install("tool") == installing
    assert is_running(bridge)
    # A normal end: nothing to say, but the list may have changed.
    center.ended = (Ending(False, ""),)
    center.waiting = False
    wait_until(lambda: not is_running(bridge))
    assert said == []
    assert ended == [True]


def test_says_once_that_the_installed_tool_arrived(bridge: Backend, center: FakeCenter) -> None:
    said: list[tuple[str, bool]] = []
    bridge.toolArrived.connect(lambda text, error: said.append((text, error)))
    bridge.install("tool")
    center.arrived = Answer(True, "it opens")
    wait_until(lambda: bool(said))
    # The tool cannot open here.
    center.arrived = Answer(False, "it cannot", error=True)
    wait_until(lambda: len(said) == 2)
    center.waiting = False
    wait_until(lambda: not is_running(bridge))
    assert said == [("it opens", False), ("it cannot", True)]


def test_gives_the_entries_as_plain_values(bridge: Backend) -> None:
    # Neither "system" nor "words" is the id of an entry of the catalog: the plain drawing.
    plain = QUrl.fromLocalFile(str(IMAGES / "entry.svg")).toString()
    entry = {"id": "system", "name": "Name", "description": "Description.", "image": plain}
    choice = {"notice": "", "can_change": True, "asks_password": False}
    assert bridge.entries("system") == [entry | choice]
    missing = {"id": "words", "notice": "Not installed", "can_change": False, "asks_password": False}
    assert bridge.search("words") == [entry | missing]


def test_gives_the_tasks_as_plain_values(bridge: Backend) -> None:
    """QML reads lists and dictionaries: the tools of a task are a list too, not a tuple."""
    drawing = QUrl.fromLocalFile(str(IMAGES / "entries" / "disks.svg")).toString()
    task = {"id": "disks", "name": "Disks", "current": "Desk Tool", "image": drawing}
    words = {"command": "desk-tool", "name": "Desk Tool", "note": "Note", "notice": ""}
    tool = words | {"can_install": False, "asks_password": True, "current": True, "default": True}
    about = {"about_change": "About.", "change_is_risky": True}
    assert bridge.tasks() == [task | about | {"tools": [tool]}]


def test_passes_the_choice_of_a_tool_and_what_went_wrong(bridge: Backend) -> None:
    assert bridge.prefer("disks", "gparted") == "disks with gparted: refused"
    assert bridge.has_choices()
    assert bridge.forget_choices() == "nothing forgotten"


def test_looks_for_the_tool_that_the_user_would_like(bridge: Backend) -> None:
    assert bridge.install_tool("disks", "gparted")["message"] == "installing gparted for disks"
    assert is_running(bridge)


def test_passes_the_view_and_what_went_wrong(bridge: Backend) -> None:
    assert bridge.view() == "list"
    assert bridge.choose_view("icons") == "icons: refused"


def test_gives_the_version_that_the_command_line_says(bridge: Backend) -> None:
    assert bridge.version() == __version__
