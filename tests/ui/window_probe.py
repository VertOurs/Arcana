# SPDX-License-Identifier: GPL-2.0-or-later
"""Run the application in a process of its own, use it with the keyboard, then quit.

Usage: window_probe.py LOCALE_DIR LANGUAGE QML_FILE [STEP...]

A step is one of:
* the name of a key ("Down", "Return"), with the keys held before it ("Shift+F10");
* a text to type ("type:disk");
* "click:TEXT", which clicks on the line or on the button that has this text;
* "click:LINE>TEXT", which clicks on the button that has this text in the line of this name;
* "right-click:LINE", which clicks on a line with the right button of the mouse;
* "wait:TEXT", which waits until TEXT is in the message or in a notification, 10 seconds at most;
* "wait-end", which waits until every tool has ended, 10 seconds at most;
* "look", which does nothing: only the state is printed;
* "smallest", which gives the window its smallest size, and lets the lists make all their lines;
* "measure", which also gives the colours really drawn for each text that is inside the window;
* "stdin", always the last one: the next steps come from the standard input, one line for each. The
  caller waits for the state before it sends the next step. The window closes at the end of the input.

The variable ARCANA_TEST_ROOT gives the folder where Arcana looks for what a tool needs, instead of "/".
The choices of the user are kept where XDG_CONFIG_HOME or HOME say: the caller gives a folder of its own.

The state of the window is printed when it opens and after each step, as one line of JSON.
"""

from __future__ import annotations

import json
import os
import sys
import time
from collections import Counter
from collections.abc import Iterator
from pathlib import Path
from typing import cast

from PySide6.QtCore import QEvent, QObject, QPointF, QRectF, QSocketNotifier, Qt, QTimer, QUrl
from PySide6.QtGui import QAccessible, QAccessibleInterface, QColor, QImage, QKeyEvent, QMouseEvent
from PySide6.QtQml import QQmlProperty
from PySide6.QtQuick import QQuickItem, QQuickWindow
from PySide6.QtQuickControls2 import QQuickStyle

from arcana.core import control_center, selection
from arcana.core.catalog import Alternative, load_catalog
from arcana.core.i18n import load_translations
from arcana.core.launcher import Launcher
from arcana.core.selection import current_desktops
from arcana.core.settings import settings_file
from arcana.ui import application

DELAY = 150
PATIENCE = 10
# Command and exit status of the tools that ended.
ENDED: list[tuple[str, int]] = []


class RecordingLauncher(Launcher):
    """The launcher of Arcana, which also notes how each tool ended."""

    def ended(self) -> list[tuple[Alternative, int]]:
        ended = super().ended()
        ENDED.extend((tool.command[0], status) for tool, status in ended)
        return ended


# Every item that was looked at, kept for the whole run. Without it, PySide6 (6.10) forgets an item
# between two looks, and can give it back as something else than an item: the icon of Kirigami,
# whose class is named "Icon", came back as an enumeration of the same name.
SEEN: dict[int, QQuickItem] = {}


def descendants(item: QQuickItem) -> Iterator[QQuickItem]:
    """What an item shows, down to the last level. What is hidden is left out."""
    for child in item.childItems():
        SEEN[id(child)] = child
        if child.isVisible():
            yield child
            yield from descendants(child)


def labels(item: QQuickItem) -> list[QQuickItem]:
    kinds = ("QQuickText", "QQuickTextEdit")
    return [
        child for child in descendants(item) if any(map(child.inherits, kinds)) and child.property("text")
    ]


def texts(item: QQuickItem) -> list[str]:
    """The texts that an item shows."""
    return [str(label.property("text")) for label in labels(item)]


def for_screen_reader(item: QObject) -> list[str]:
    """The name and the description that a screen reader gets."""
    interface = cast(QAccessibleInterface | None, QAccessible.queryAccessibleInterface(item))
    if interface is None:
        # Nothing: a screen reader does not see this item.
        return [str(item.metaObject().className()), ""]
    return [interface.text(kind).strip() for kind in (QAccessible.Text.Name, QAccessible.Text.Description)]


def role(item: QObject) -> str:
    """The kind of thing that a screen reader announces."""
    return QAccessible.queryAccessibleInterface(item).role().name


def drawn(label: QQuickItem, picture: QImage) -> list[str]:
    """The colour of a text and the one behind it, both as the user sees them.

    Nothing for a text that is not whole in the window: further down in its list.
    """
    scale = picture.devicePixelRatio()
    place = label.mapRectToScene(QRectF(0, 0, label.width(), label.height()))
    area = QRectF(place.topLeft() * scale, place.size() * scale).toRect()
    if not picture.rect().contains(area):
        return []
    # A text covers less than half of its rectangle: the colour behind it is the most common one.
    pixels = picture.copy(area).convertToFormat(QImage.Format.Format_RGB32)
    behind = QColor(Counter(memoryview(pixels.constBits()).cast("I")).most_common(1)[0][0])
    color = QColor(label.property("color"))
    opacity = color.alphaF()
    item: QQuickItem | None = label
    while item:
        opacity *= item.opacity()
        item = item.parentItem()
    parts = (color.red(), behind.red()), (color.green(), behind.green()), (color.blue(), behind.blue())
    mixed = QColor(*(round(front * opacity + back * (1 - opacity)) for front, back in parts))
    return [mixed.name(), behind.name()]


def is_cut(label: QQuickItem, line: QQuickItem, view: QQuickItem) -> bool:
    """Tell whether a part of a text is missing: cut by "...", or outside its place, its line or its list."""
    width, height = float(label.property("contentWidth")), float(label.property("contentHeight"))
    # A whole pixel: the sizes are not always round numbers.
    outside = width > label.width() + 1 or height > label.height() + 1
    place = QRectF(0, 0, label.width(), label.height())
    in_line = QRectF(-1, -1, line.width() + 2, line.height() + 2).contains(line.mapRectFromItem(label, place))
    return bool(label.property("truncated")) or outside or not in_line or line.width() > view.width()


def tool_buttons(line: QQuickItem) -> list[QQuickItem]:
    """The button of a line that opens the menu of its tools, when the line has one."""
    return [child for child in descendants(line) if child.inherits("QQuickToolButton")]


def keyboard_place(window: QQuickWindow) -> str:
    """The name of what has the keyboard, whatever it is. Empty when the user cannot see it."""
    item: QQuickItem | None = window.activeFocusItem()
    if item is None or not item.isVisible():
        return ""
    SEEN[id(item)] = item
    if item.inherits("QQuickItemDelegate") and not background(item)[1]:
        return ""
    return for_screen_reader(item)[0]


def background(line: QQuickItem) -> tuple[bool, bool]:
    """Whether the background of a line has a colour, and whether it has a border."""
    (found,) = [child for child in descendants(line) if child.objectName() == "lineBackground"]
    # PySide6 cannot read the group "border" itself.
    return QColor(found.property("color")).alpha() > 0, QQmlProperty.read(found, "border.width") > 0


def icons(item: QQuickItem) -> list[QQuickItem]:
    """The icons of the theme that an item shows, and the drawings of Arcana."""
    return [
        child
        for child in descendants(item)
        if str(child.metaObject().className()) == "Icon" or child.inherits("QQuickImage")
    ]


def icon_name(icon: QQuickItem) -> list[str]:
    """The name of an icon and its spare one, or the file of a drawing."""
    if icon.inherits("QQuickImage"):
        return [cast(QUrl, icon.property("source")).fileName()]
    return [str(icon.property("source")), str(icon.property("fallback"))]


def drawn_icon(button: QQuickItem, picture: QImage) -> list[str]:
    """The colour of an icon, or of the one of a button, and the one behind it, as the user sees them.

    Nothing for an icon that is not whole in the window.
    """
    scale = picture.devicePixelRatio()
    place = button.mapRectToScene(QRectF(0, 0, button.width(), button.height()))
    area = QRectF(place.topLeft() * scale, place.size() * scale).toRect()
    if not picture.rect().contains(area):
        return []
    pixels = picture.copy(area).convertToFormat(QImage.Format.Format_RGB32)
    # An icon can fill most of its rectangle: the colour behind it is the one next to it.
    behind = QColor(picture.pixel(area.left() - 1, area.center().y()))
    # The icon is in one colour, with softer edges: of all the pixels, the one that differs the most.
    colors = set(memoryview(pixels.constBits()).cast("I"))
    far = max(colors, key=lambda color: abs(QColor(color).lightness() - behind.lightness()))
    return [QColor(far).name(), behind.name()]


def menu_items(window: QQuickWindow) -> list[QQuickItem]:
    """The lines of the open menu, from top to bottom."""
    found = [child for child in descendants(window.contentItem()) if child.inherits("QQuickMenuItem")]
    return sorted(found, key=lambda item: item.mapToScene(QPointF(0, 0)).y())


def menu_is_cut(window: QQuickWindow) -> list[str]:
    """The lines of the open menu that are not whole: outside the window, or with a text cut by "..."."""
    inside = QRectF(0, 0, window.width(), window.height())
    return [
        str(item.property("text"))
        for item in menu_items(window)
        if not inside.contains(item.mapRectToScene(QRectF(0, 0, item.width(), item.height())))
        or any(label.property("truncated") for label in labels(item))
    ]


def hidden_by_menu(window: QQuickWindow, view: QQuickItem) -> list[str]:
    """The selected lines of a list that the open menu covers, even in part."""

    def place(item: QQuickItem) -> QRectF:
        return item.mapRectToScene(QRectF(0, 0, item.width(), item.height()))

    covered = [place(item) for item in menu_items(window)]
    return [
        str(line.property("text"))
        for line in descendants(view)
        if line.inherits("QQuickItemDelegate")
        and line.property("highlighted")
        and any(place(line).intersects(area) for area in covered)
    ]


def lines(view: QQuickItem, picture: QImage | None) -> list[dict[str, object]]:
    """What each line of a list shows, from top to bottom. With a picture, also the colours drawn."""
    delegates = [child for child in descendants(view) if child.inherits("QQuickItemDelegate")]
    return [
        {
            "texts": texts(delegate),
            "fonts": [label.property("font").family() for label in labels(delegate)],
            # The background shows which line is selected, and its border which one Enter opens.
            "background": background(delegate),
            "cut": [label.property("text") for label in labels(delegate) if is_cut(label, delegate, view)],
            "drawn": [drawn(label, picture) for label in labels(delegate)] if picture else [],
            "icons": [icon_name(icon) for icon in icons(delegate)],
            "icon_drawn": [drawn_icon(icon, picture) for icon in icons(delegate)] if picture else [],
            "selected": delegate.property("highlighted"),
            "reader": for_screen_reader(delegate),
            # The button "Choose another tool", when the line has one: what a screen reader gets.
            "button": [for_screen_reader(button) for button in tool_buttons(delegate)],
            "button_drawn": [drawn_icon(button, picture) for button in tool_buttons(delegate)]
            if picture
            else [],
        }
        for delegate in sorted(delegates, key=QQuickItem.y)
    ]


class ProbeApplication(application.QApplication):  # type: ignore[name-defined,misc]  # as Arcana has it
    """An application that plays its steps, then closes itself."""

    steps: list[str]
    waiting_since: float | None = None
    reading = False
    measuring = False

    def __init__(self, arguments: list[str]) -> None:
        super().__init__(arguments)
        # Qt Quick gives some names to the screen reader only when one is there.
        QAccessible.setActive(True)

    def exec(self) -> int:
        QTimer.singleShot(500, self.play)
        return int(super().exec())

    def play(self) -> None:
        window = self.window()
        state = self.state(window, window.grabWindow() if self.measuring else None)
        if self.steps and self.steps[0].startswith("wait") and self.must_wait(state):
            QTimer.singleShot(DELAY, self.play)
            return
        menu = window.findChild(QObject, "toolMenu")
        assert menu, "no toolMenu in the window"
        if menu.property("visible") != menu.property("opened"):
            # The menu is still opening or closing: the state would depend on the speed of the machine.
            QTimer.singleShot(DELAY, self.play)
            return
        print(json.dumps(state), flush=True)
        if self.steps == ["stdin"]:
            # From now on, read_step() presses the keys.
            QSocketNotifier(0, QSocketNotifier.Type.Read, self).activated.connect(self.read_step)
            self.steps = []
            self.reading = True
        elif self.steps:
            self.press(window, self.steps.pop(0))
            QTimer.singleShot(DELAY, self.play)
        elif not self.reading:
            self.quit()

    def read_step(self) -> None:
        # Not sys.stdin, which could keep a line for itself.
        step = os.read(0, 1000).decode().strip()
        if step:
            self.press(self.window(), step)
            QTimer.singleShot(DELAY, self.play)
        else:
            self.quit()

    def window(self) -> QQuickWindow:
        return next(window for window in self.topLevelWindows() if isinstance(window, QQuickWindow))

    def must_wait(self, state: dict[str, object]) -> bool:
        """Tell whether what the step waits for is still missing. Too late, the test shows what is there."""
        self.waiting_since = self.waiting_since or time.monotonic()
        said = f"{state['message']}\n{state['notifications']}"
        step = self.steps[0]
        missing = state["watching"] if step == "wait-end" else step.removeprefix("wait:") not in said
        if missing and time.monotonic() - self.waiting_since < PATIENCE:
            return True
        self.waiting_since = None
        return False

    def click(self, window: QQuickWindow, text: str, button: Qt.MouseButton) -> None:
        line, inside, text = text.rpartition(">")
        buttons_shown = [
            child for child in descendants(window.contentItem()) if child.inherits("QQuickAbstractButton")
        ]
        if inside:
            # Only the buttons of the line that has this name.
            (within,) = (found for found in buttons_shown if found.property("text") == line)
            buttons_shown = list(descendants(within))
        item = next(found for found in buttons_shown if found.property("text") == text)
        place = item.mapToScene(QPointF(item.width() / 2, item.height() / 2))
        none = Qt.MouseButton.NoButton
        for kind, buttons in ((QEvent.Type.MouseButtonPress, button), (QEvent.Type.MouseButtonRelease, none)):
            event = QMouseEvent(kind, place, place, button, buttons, Qt.KeyboardModifier.NoModifier)
            self.sendEvent(window, event)

    def press(self, window: QQuickWindow, step: str) -> None:
        self.measuring = step == "measure"
        if step.startswith("click:"):
            self.click(window, step.removeprefix("click:"), Qt.MouseButton.LeftButton)
            return
        if step.startswith("right-click:"):
            self.click(window, step.removeprefix("right-click:"), Qt.MouseButton.RightButton)
            return
        modifiers = Qt.KeyboardModifier.NoModifier
        if step == "smallest":
            window.resize(window.minimumSize())
            for view in window.findChildren(QQuickItem):
                if view.objectName() in ("categoryList", "entryList"):
                    view.setProperty("cacheBuffer", 10000)
            return
        if step.startswith("type:"):
            keys = [(Qt.Key.Key_unknown, character) for character in step.removeprefix("type:")]
        elif step in ("look", "measure") or step.startswith("wait"):
            keys = []
        else:
            *held, name = step.split("+")
            keys = [(Qt.Key[f"Key_{name}"], "")]
            for modifier in held:
                modifiers |= Qt.KeyboardModifier[f"{modifier}Modifier"]
        for key, text in keys:
            for kind in (QEvent.Type.KeyPress, QEvent.Type.KeyRelease):
                self.sendEvent(window, QKeyEvent(kind, key, modifiers, text))

    @staticmethod
    def state(window: QQuickWindow, picture: QImage | None) -> dict[str, object]:
        def child(name: str) -> QQuickItem:
            found = window.findChild(QObject, name)
            assert isinstance(found, QQuickItem), f"no {name} in the window"
            return found

        names = ("searchField", "categoryList", "entryList")
        message = child("message")
        watch = window.property("backend").findChild(QTimer)
        notifications = [
            text
            for item in descendants(window.contentItem())
            if str(item.metaObject().className()).startswith("PassiveNotificationsManager")
            for text in texts(item)
        ]
        buttons = [part for part in descendants(message) if part.inherits("QQuickAbstractButton")]
        entries = child("entryList").property("model")
        tools = lines(child("entryList"), picture)
        in_lines = [text for line in tools for text in cast(list[str], line["texts"])]
        return {
            "title": window.title(),
            "size": [window.width(), window.height()],
            "title_shown_again": window.title() in texts(window.contentItem()),
            "style": QQuickStyle.name(),
            "focus": next((name for name in names if child(name).property("activeFocus")), ""),
            "keyboard": keyboard_place(window),
            "search": child("searchField").property("text"),
            # The icons of the search field, the magnifying glass and the button that clears it: the
            # colour of each one and the one behind it.
            "search_icons_drawn": [drawn_icon(icon, picture) for icon in icons(child("searchField"))]
            if picture
            else [],
            "entries": [entry["id"] for entry in entries],
            "current": child("entryList").property("currentIndex"),
            "place": child("entryList").property("contentY"),
            # Whether Arcana still watches an open tool.
            "watching": watch.isActive(),
            "ended": ENDED,
            "message": message.property("text") if message.property("visible") else "",
            # The buttons of the message: their name for a screen reader, and whether they have the keyboard.
            "buttons": [[*for_screen_reader(button)[:1], role(button)] for button in buttons],
            "button": next((for_screen_reader(item)[0] for item in buttons if item.hasActiveFocus()), ""),
            "notifications": notifications,
            # The open menu: the name of each line, whether it has the mark, and whether it can be chosen.
            "menu": [
                [item.property("text"), item.property("checked"), item.property("enabled")]
                for item in menu_items(window)
            ],
            "menu_cut": menu_is_cut(window),
            # The menu must leave the line that it speaks about in sight.
            "menu_hides": hidden_by_menu(window, child("entryList")),
            "categories": lines(child("categoryList"), picture),
            "tools": tools,
            # What the list of the tools shows outside its lines.
            "placeholder": [text for text in texts(child("entryList")) if text not in in_lines],
            "placeholder_cut": [
                label.property("text")
                for label in labels(child("entryList"))
                if not entries and is_cut(label, child("entryList"), child("entryList"))
            ],
            "readers": {name: [*for_screen_reader(child(name)), role(child(name))] for name in names},
        }


if __name__ == "__main__":
    application.QApplication = ProbeApplication  # type: ignore[assignment,attr-defined]  # only in this process
    control_center.Launcher = RecordingLauncher  # type: ignore[attr-defined]  # only in this process
    selection.ROOT = Path(os.environ.get("ARCANA_TEST_ROOT", "/"))
    ProbeApplication.steps = sys.argv[4:]
    translations = load_translations(Path(sys.argv[1]), [sys.argv[2]])
    desktops, settings = current_desktops(os.environ), settings_file(os.environ)
    center = control_center.ControlCenter(load_catalog(), translations, desktops, settings)
    sys.exit(application.run(["arcana"], translations, center, Path(sys.argv[3])))
