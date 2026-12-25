# SPDX-License-Identifier: GPL-2.0-or-later
"""The timer that looks at the open tools: it runs only while a tool is open."""

from __future__ import annotations

import time
from collections.abc import Callable

import pytest
from PySide6.QtCore import QCoreApplication, QTimer

from arcana.core.control_center import Answer, ControlCenter, Ending
from arcana.ui import backend
from arcana.ui.backend import Backend


class FakeCenter(ControlCenter):
    """A control center with one tool, that the test opens and closes."""

    waiting = False
    ended: tuple[Ending, ...] = ()

    def __init__(self) -> None:
        pass

    def open(self, entry_id: str) -> Answer:
        self.waiting = entry_id == "installed"
        return Answer(self.waiting, entry_id)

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
    assert bridge.open("missing") == {"started": False, "message": "missing"}
    assert not is_running(bridge)
    assert bridge.open("installed") == {"started": True, "message": "installed"}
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
