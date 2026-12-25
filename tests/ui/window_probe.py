# SPDX-License-Identifier: GPL-2.0-or-later
"""Run the application in a process of its own, use it with the keyboard, then quit.

Usage: window_probe.py LOCALE_DIR LANGUAGE QML_FILE [STEP...]

A step is one of:
* the name of a key ("Down", "Return");
* a text to type ("type:disk");
* "click", which clicks on the current entry;
* "wait-message", which waits for an error message.

The state of the window is printed when it opens and after each step, as one line of JSON.
"""

from __future__ import annotations

import json
import os
import sys
from pathlib import Path

from PySide6.QtCore import QEvent, QObject, QPointF, Qt, QTimer
from PySide6.QtGui import QKeyEvent, QMouseEvent
from PySide6.QtQuick import QQuickItem, QQuickWindow
from PySide6.QtQuickControls2 import QQuickStyle
from PySide6.QtWidgets import QApplication

from arcana.core.catalog import load_catalog
from arcana.core.control_center import ControlCenter
from arcana.core.i18n import load_translations
from arcana.core.selection import current_desktops
from arcana.ui import application

DELAY = 150


class ProbeApplication(QApplication):
    """An application that plays its steps, then closes itself."""

    steps: list[str]

    def exec(self) -> int:  # type: ignore[override]  # static in the stubs, called on the instance
        QTimer.singleShot(500, self.play)
        return QApplication.exec()

    def play(self) -> None:
        window = next(window for window in self.topLevelWindows() if isinstance(window, QQuickWindow))
        state = self.state(window)
        if self.steps and self.steps[0] == "wait-message" and not state["message"]:
            QTimer.singleShot(DELAY, self.play)
            return
        print(json.dumps(state), flush=True)
        if self.steps:
            self.press(window, self.steps.pop(0))
            QTimer.singleShot(DELAY, self.play)
        else:
            self.quit()

    def click(self, window: QQuickWindow) -> None:
        entries = window.findChild(QObject, "entryList")
        item = entries.property("currentItem") if entries else None
        assert isinstance(item, QQuickItem)
        place = item.mapToScene(QPointF(item.width() / 2, item.height() / 2))
        left, none = Qt.MouseButton.LeftButton, Qt.MouseButton.NoButton
        for kind, buttons in ((QEvent.Type.MouseButtonPress, left), (QEvent.Type.MouseButtonRelease, none)):
            event = QMouseEvent(kind, place, place, left, buttons, Qt.KeyboardModifier.NoModifier)
            self.sendEvent(window, event)

    def press(self, window: QQuickWindow, step: str) -> None:
        if step == "click":
            self.click(window)
            return
        if step.startswith("type:"):
            keys = [(Qt.Key.Key_unknown, character) for character in step.removeprefix("type:")]
        elif step == "wait-message":
            keys = []
        else:
            keys = [(Qt.Key[f"Key_{step}"], "")]
        for key, text in keys:
            for kind in (QEvent.Type.KeyPress, QEvent.Type.KeyRelease):
                self.sendEvent(window, QKeyEvent(kind, key, Qt.KeyboardModifier.NoModifier, text))

    @staticmethod
    def state(window: QQuickWindow) -> dict[str, object]:
        def child(name: str) -> QObject:
            found = window.findChild(QObject, name)
            assert found, f"no {name} in the window"
            return found

        names = ("searchField", "categoryList", "entryList")
        message = child("message")
        entries = child("entryList").property("model")
        return {
            "title": window.title(),
            "style": QQuickStyle.name(),
            "focus": next((name for name in names if child(name).property("activeFocus")), ""),
            "search": child("searchField").property("text"),
            "entries": [entry["id"] for entry in entries],
            "current": child("entryList").property("currentIndex"),
            "message": message.property("text") if message.property("visible") else "",
        }


if __name__ == "__main__":
    application.QApplication = ProbeApplication  # type: ignore[attr-defined]  # only in this process
    ProbeApplication.steps = sys.argv[4:]
    translations = load_translations(Path(sys.argv[1]), [sys.argv[2]])
    center = ControlCenter(load_catalog(), translations, current_desktops(os.environ))
    sys.exit(application.run(["arcana"], translations, center, Path(sys.argv[3])))
