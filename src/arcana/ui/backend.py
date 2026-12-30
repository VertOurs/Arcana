# SPDX-License-Identifier: GPL-2.0-or-later
"""Bridge between the QML files and the core."""

from __future__ import annotations

import os
from dataclasses import asdict

from PySide6.QtCore import QObject, QTimer, Signal, Slot

from arcana import __version__
from arcana.core.control_center import Answer, ControlCenter, Item, Task
from arcana.ui.images import entry_image
from arcana.ui.motion import allows_animations

# Time between two looks at the open tools, in milliseconds (ADR 0009).
INTERVAL = 1000


def _plain(item: Item | Task) -> dict[str, object]:
    """An entry as QML reads it: a JavaScript object, with its drawing."""
    return asdict(item) | {"image": entry_image(item.id)}


class Backend(QObject):
    """What the QML files may ask. The answers are plain lists and dictionaries."""

    # A tool stopped with an error: the text to display.
    toolFailed = Signal(str)
    # A tool did not open, most often because the user closed the password window: the text to display.
    toolNotOpened = Signal(str)
    # The tool that the user asked to install is there: the text to display, and whether it is an error.
    toolArrived = Signal(str, bool)
    # A tool ended, whatever its end: what is installed may have changed.
    toolEnded = Signal()

    def __init__(self, control_center: ControlCenter, parent: QObject | None = None) -> None:
        super().__init__(parent)
        self._control_center = control_center
        self._timer = QTimer(self)
        self._timer.setInterval(INTERVAL)
        self._timer.timeout.connect(self._look_at_tools)

    @Slot(result=list)
    def categories(self) -> list[dict[str, str]]:
        return [asdict(category) for category in self._control_center.categories()]

    @Slot(str, result=list)
    def entries(self, category_id: str) -> list[dict[str, object]]:
        return [_plain(item) for item in self._control_center.entries(category_id)]

    @Slot(str, result=list)
    def search(self, query: str) -> list[dict[str, object]]:
        return [_plain(item) for item in self._control_center.search(query)]

    @Slot(result=list)
    def tasks(self) -> list[dict[str, object]]:
        """The entries that several tools can open, each one with an array of its tools."""
        return [
            _plain(task) | {"tools": [asdict(tool) for tool in task.tools]}
            for task in self._control_center.tasks()
        ]

    @Slot(str, str, result=str)
    def prefer(self, entry_id: str, command: str) -> str:
        """Keep another tool for an entry. The answer is the text to display when that could not be done."""
        return self._control_center.prefer(entry_id, command)

    @Slot(result=bool)
    def has_choices(self) -> bool:
        """Whether the user prefers a tool somewhere."""
        return self._control_center.has_choices()

    @Slot(result=str)
    def forget_choices(self) -> str:
        """Go back to the default tools everywhere. The answer is the same as the one of prefer()."""
        return self._control_center.forget_choices()

    @Slot(result=str)
    def view(self) -> str:
        """How the window shows the entries: "icons" or "list"."""
        return self._control_center.view()

    @Slot(str, result=str)
    def choose_view(self, view: str) -> str:
        """Keep the view that the user chose. The answer is the same as the one of prefer()."""
        return self._control_center.choose_view(view)

    @Slot(result=str)
    def version(self) -> str:
        return __version__

    @Slot(result=bool)
    def animated(self) -> bool:
        """Whether something may move in the window."""
        return allows_animations(os.environ)

    @Slot(str, result=dict)
    def open(self, entry_id: str) -> dict[str, object]:
        return self._started(self._control_center.open(entry_id))

    @Slot(str, result=dict)
    def install(self, entry_id: str) -> dict[str, object]:
        return self._started(self._control_center.install(entry_id))

    @Slot(str, str, result=dict)
    def install_tool(self, entry_id: str, command: str) -> dict[str, object]:
        """Install a tool that the user would like for an entry: it does not open."""
        return self._started(self._control_center.install_tool(entry_id, command))

    def _started(self, answer: Answer) -> dict[str, object]:
        if self._control_center.is_waiting:
            self._timer.start()
        return asdict(answer)

    def _look_at_tools(self) -> None:
        arrival = self._control_center.arrival()
        if arrival:
            self.toolArrived.emit(arrival.message, arrival.error)
        endings = self._control_center.endings()
        for ending in endings:
            if ending.message:
                signal = self.toolFailed if ending.error else self.toolNotOpened
                signal.emit(ending.message)
        if endings:
            self.toolEnded.emit()
        if not self._control_center.is_waiting:
            self._timer.stop()
