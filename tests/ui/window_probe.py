# SPDX-License-Identifier: GPL-2.0-or-later
"""Run the application in a process of its own, use it with the keyboard, then quit.

Usage: window_probe.py LOCALE_DIR LANGUAGE QML_FILE [STEP...]

A step is one of:
* the name of a key ("Down", "Return"), with the keys held before it ("Shift+F10");
* a text to type ("type:disk");
* "click:TEXT", which clicks on the line or on the button that has this text;
* "right-click:LINE", which clicks on a line with the right button of the mouse;
* "hover:LINE", which puts the mouse over a line;
* "no-browser", after which nothing can open an address;
* "wait:TEXT", which waits until TEXT is in the message or in a notification, 10 seconds at most;
* "wait-end", which waits until every tool has ended, 10 seconds at most, the ones that are awaited left out;
* "look", which does nothing: only the state is printed;
* "smallest", which gives the window its smallest size, and "size:1044x648", another one;
* "measure", which also gives the colours really drawn for each text that is inside the window;
* "stdin", always the last one: the next steps come from the standard input, one line for each. The
  caller waits for the state before it sends the next step. The window closes at the end of the input.

A "line" is an entry, a card or a row, or a category.

The variable ARCANA_TEST_ROOT gives the folder where Arcana looks for what a tool needs, instead of "/".
The variable ARCANA_TEST_VIEW gives the view of the entries, "icons" or "list", in the place of the one of
the settings.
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
from itertools import combinations
from pathlib import Path
from typing import cast

from PySide6.QtCore import QEvent, QObject, QPointF, QRectF, QSocketNotifier, Qt, QTimer, QUrl, Slot
from PySide6.QtGui import (
    QAccessible,
    QAccessibleInterface,
    QColor,
    QDesktopServices,
    QImage,
    QKeyEvent,
    QMouseEvent,
)
from PySide6.QtQml import QQmlProperty, qmlEngine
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
# The one of Arcana.
LAUNCHERS: list[Launcher] = []
# The addresses that a browser would have opened.
PAGES: list[str] = []
MENUS = ("generalMenu",)
DIALOGS = ("toolsDialog", "shortcutsDialog", "aboutDialog")


class RecordingLauncher(Launcher):
    """The launcher of Arcana, which also notes how each tool ended."""

    def __init__(self) -> None:
        super().__init__()
        LAUNCHERS.append(self)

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


def is_label(item: QQuickItem) -> bool:
    return any(map(item.inherits, ("QQuickText", "QQuickTextEdit"))) and bool(item.property("text"))


def labels(item: QQuickItem) -> list[QQuickItem]:
    return [child for child in descendants(item) if is_label(child)]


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
    colors = Counter(memoryview(pixels.constBits()).cast("I")).most_common()
    behind = QColor(colors[0][0])
    # Only one colour: something is drawn over the text.
    color = QColor(label.property("color")) if len(colors) > 1 else behind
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


def visible_place(item: QQuickItem) -> QRectF:
    """Where an item is in the window, without what its list or its small window hides."""
    place = item.mapRectToScene(QRectF(0, 0, item.width(), item.height()))
    parent: QQuickItem | None = item.parentItem()
    while parent:
        if parent.clip():
            place = place.intersected(parent.mapRectToScene(QRectF(0, 0, parent.width(), parent.height())))
        parent = parent.parentItem()
    return place


def is_whole(item: QQuickItem) -> bool:
    """Nothing of it is out of its list. Half a pixel is nothing: a place is not always a round number."""
    place = visible_place(item)
    return place.width() > item.width() - 0.5 and place.height() > item.height() - 0.5


def overlaps(parts: list[QQuickItem]) -> list[list[str]]:
    """The texts, the icons and the drawings that are over one another."""
    found = [(str(part.property("text")), visible_place(part)) for part in parts if is_label(part)]
    # Of the files that make the drawing of an entry, the disc.
    names = [(icon_name(part)[0], part) for part in parts if is_icon(part)]
    found += [
        (name, visible_place(part))
        for name, part in names
        if not name.endswith(".svg") or name in ("medallion.svg", "cards.svg")
    ]
    pairs = [
        (one, other, place.intersected(under)) for (one, place), (other, under) in combinations(found, 2)
    ]
    # More than a border in common.
    return [[one, other] for one, other, both in pairs if both.width() > 1 and both.height() > 1]


def holder(label: QQuickItem, item: QQuickItem) -> QQuickItem:
    """What a text must fit in: a part of the window, or what the user can scroll in it."""
    above: list[QQuickItem] = [label]
    while above[-1] is not item:
        above.append(above[-1].parentItem())
        if above[-1].inherits("QQuickFlickable"):
            # Under the item that Qt moves.
            return above[-3]
    return item


def zone(item: QQuickItem, picture: QImage | None) -> dict[str, object]:
    """The texts of a part of the window. With a picture, also the colours drawn."""
    found = labels(item) if item.isVisible() else []
    return {
        "texts": [label.property("text") for label in found],
        "fonts": [label.property("font").family() for label in found],
        "cut": [label.property("text") for label in found if is_cut(label, *[holder(label, item)] * 2)],
        "in_sight": [label.property("text") for label in found if is_whole(label)],
        "drawn": [drawn(label, picture) for label in found] if picture else [],
        "icons": [icon_name(icon)[0] for icon in icons(item)] if found else [],
        "icon_drawn": [drawn_icon(icon, picture) for icon in icons(item)] if picture and found else [],
        "buttons_drawn": [
            drawn_button(button, picture)
            for button in descendants(item)
            # The one of Kirigami that closes a message has no text: only a cross.
            if button.inherits("QQuickButton")
            and button.property("text")
            and button.width() > button.height()
            # A button that cannot be used is pale on purpose: WCAG asks nothing of it.
            and button.isEnabled()
        ]
        if picture and found
        else [],
    }


def popup(window: QQuickWindow) -> tuple[str, QQuickItem | None]:
    """The name of the small window that is open, and what it shows."""
    for name in DIALOGS:
        dialog = window.findChild(QObject, name)
        assert dialog, f"no {name} in the window"
        if dialog.property("visible"):
            return name, cast(QQuickItem, dialog.property("contentItem")).parentItem()
    return "", None


def tasks(content: QQuickItem) -> dict[str, object]:
    """The lines of the window "Choose the tools", and the tools of the one that is open."""
    found = [child for child in descendants(content) if child.inherits("QQuickAbstractButton")]
    return {
        # The name of each line and the tool under it.
        "tasks": [for_screen_reader(line) for line in found if line.inherits("QQuickItemDelegate")],
        # The name of each tool, what is said of it, and whether it is the chosen one.
        "choices": [
            [*for_screen_reader(tool), tool.property("checked")]
            for tool in found
            if tool.inherits("QQuickRadioButton")
        ],
        # The other buttons, and whether they can be used.
        "actions": [
            [button.property("text"), button.isEnabled()]
            for button in found
            if button.inherits("QQuickButton") and button.property("text")
        ],
    }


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


def is_round_button(item: QQuickItem) -> bool:
    """The circle of a tool in the window "Choose the tools"."""
    above: QQuickItem | None = item.parentItem()
    return above is not None and above.inherits("QQuickRadioButton") and above.property("indicator") == item


def is_icon(item: QQuickItem) -> bool:
    return item.inherits("Icon") or item.inherits("QQuickImage") or is_round_button(item)


def icons(item: QQuickItem) -> list[QQuickItem]:
    """The icons of the theme that an item shows, and the drawings of Arcana."""
    return [child for child in descendants(item) if is_icon(child)]


def icon_name(icon: QQuickItem) -> list[str]:
    """The name of an icon and its spare one, or the file of a drawing."""
    if is_round_button(icon):
        return ["round-button"]
    if icon.inherits("QQuickImage"):
        return [cast(QUrl, icon.property("source")).fileName()]
    return [str(icon.property("source")), str(icon.property("fallback"))]


def drawn_icon(button: QQuickItem, picture: QImage) -> list[str]:
    """The colour of an icon, or of the one of a button, and the one behind it, as the user sees them.

    Nothing for an icon that is not whole in the window, or in its list.
    """
    scale = picture.devicePixelRatio()
    if not is_whole(button):
        return []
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


def drawn_button(button: QQuickItem, picture: QImage) -> dict[str, object]:
    """The colours of a button that the style draws in one piece: its text, and its icon when it has one."""
    scale = picture.devicePixelRatio()
    # Without the border.
    place = button.mapRectToScene(QRectF(0, 0, button.width(), button.height()).adjusted(5, 5, -5, -5))
    icon, text = QRectF(place), QRectF(place)
    parts = [text]
    if QQmlProperty.read(button, "icon.name"):
        icon.setWidth(place.height())
        text.setLeft(icon.right())
        parts.append(icon)
    colors = []
    for part in parts:
        area = QRectF(part.topLeft() * scale, part.size() * scale).toRect()
        if not picture.rect().contains(area):
            return {}
        pixels = picture.copy(area).convertToFormat(QImage.Format.Format_RGB32)
        found = Counter(memoryview(pixels.constBits()).cast("I"))
        behind = QColor(found.most_common(1)[0][0])
        far = max(found, key=lambda color: abs(QColor(color).lightness() - behind.lightness()))
        colors.append([QColor(far).name(), behind.name()])
    return {"name": button.property("text"), "text": colors[0], "icon": colors[1] if len(colors) > 1 else []}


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


def lines(view: QQuickItem, picture: QImage | None) -> list[dict[str, object]]:
    """What each line of a list shows, from top to bottom and from left to right in a row of cards.

    With a picture, also the colours drawn.
    """
    delegates = [child for child in descendants(view) if child.inherits("QQuickItemDelegate")]
    return [
        {
            "texts": texts(delegate),
            "fonts": [label.property("font").family() for label in labels(delegate)],
            # The background shows which line is selected, and its border which one Enter opens.
            "background": background(delegate),
            "cut": [label.property("text") for label in labels(delegate) if is_cut(label, delegate, view)],
            # On how many lines each text is written.
            "rows": [label.property("lineCount") for label in labels(delegate)],
            "drawn": [drawn(label, picture) for label in labels(delegate)] if picture else [],
            "icons": [icon_name(icon) for icon in icons(delegate)],
            "icon_drawn": [drawn_icon(icon, picture) for icon in icons(delegate)] if picture else [],
            "selected": delegate.property("highlighted"),
            "reader": for_screen_reader(delegate),
            # How far the ring of stars around a drawing has turned, in degrees.
            "turn": [
                child.property("turn")
                for child in descendants(delegate)
                if child.property("turn") is not None
            ],
            "place": [delegate.x(), delegate.y(), delegate.width(), delegate.height()],
        }
        for delegate in sorted(delegates, key=lambda delegate: (delegate.y(), delegate.x()))
    ]


class Browser(QObject):
    """What the desktop would open for an address."""

    @Slot(QUrl)
    def open(self, page: QUrl) -> None:
        PAGES.append(page.toString())


class ProbeApplication(application.QApplication):  # type: ignore[name-defined,misc]  # as Arcana has it
    """An application that plays its steps, then closes itself."""

    steps: list[str]
    waiting_since: float | None = None
    reading = False
    measuring = False
    place: object = 0.0

    def __init__(self, arguments: list[str]) -> None:
        super().__init__(arguments)
        # Qt Quick gives some names to the screen reader only when one is there.
        QAccessible.setActive(True)
        self.browser = Browser(self)
        QDesktopServices.setUrlHandler("https", self.browser, "open")  # type: ignore[arg-type]  # refuses bytes

    def exec(self) -> int:
        view = os.environ.get("ARCANA_TEST_VIEW")
        if view:
            self.window().setProperty("view", view)
        QTimer.singleShot(500, self.play)
        return int(super().exec())

    def play(self) -> None:
        window = self.window()
        engine = qmlEngine(window)
        controller = engine.incubationController() if engine else None
        if controller and controller.incubatingObjectCount():
            # A line that is only half made, on a slow machine: it has neither its colours nor its texts.
            QTimer.singleShot(DELAY, self.play)
            return
        state = self.state(window, window.grabWindow() if self.measuring else None)
        if self.steps and self.steps[0].startswith("wait") and self.must_wait(state):
            QTimer.singleShot(DELAY, self.play)
            return
        for name in MENUS + DIALOGS:
            popup_item = window.findChild(QObject, name)
            assert popup_item, f"no {name} in the window"
            if popup_item.property("visible") != popup_item.property("opened"):
                # Still opening or closing: the state would depend on the speed of the machine.
                QTimer.singleShot(DELAY, self.play)
                return
        if state["place"] != self.place:
            # The list goes smoothly to its place: the state is the one where it stops.
            self.place = state["place"]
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
        """Click on a line or on a button. Without any button of the mouse: only go over it."""
        item = next(
            child
            # A small window covers the rest.
            for child in descendants(popup(window)[1] or window.contentItem())
            if child.inherits("QQuickAbstractButton") and child.property("text") == text
        )
        place = item.mapToScene(QPointF(item.width() / 2, item.height() / 2))
        none = Qt.MouseButton.NoButton
        clicks = ((QEvent.Type.MouseButtonPress, button), (QEvent.Type.MouseButtonRelease, none))
        for kind, buttons in ((QEvent.Type.MouseMove, none),) if button is none else clicks:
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
        if step.startswith("hover:"):
            self.click(window, step.removeprefix("hover:"), Qt.MouseButton.NoButton)
            return
        modifiers = Qt.KeyboardModifier.NoModifier
        if step == "smallest":
            window.resize(window.minimumSize())
            return
        if step == "no-browser":
            QDesktopServices.unsetUrlHandler("https")
            return
        if step.startswith("size:"):
            window.resize(*map(int, step.removeprefix("size:").split("x")))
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
        # The window of the tools has its own.
        messages = [child("message"), child("toolsMessage")]
        message = next((found for found in messages if found.isVisible()), messages[0])
        watch = window.property("backend").findChild(QTimer)
        parts = list(descendants(window.contentItem()))
        # What comes over the window: the reminders, the menus and the small windows.
        reminders = [
            item
            for item in parts
            if str(item.metaObject().className()).startswith("PassiveNotificationsManager")
        ]
        layers = [item for item in parts if item.inherits("QQuickOverlay")] + reminders
        over = {id(item) for layer in layers for item in descendants(layer)}
        dialog, content = popup(window)
        buttons = [part for part in descendants(message) if part.inherits("QQuickAbstractButton")]
        entries = child("entryList").property("model")
        tools = lines(child("entryList"), picture)
        in_lines = [text for line in tools for text in cast(list[str], line["texts"])]
        return {
            "title": window.title(),
            "size": [window.width(), window.height()],
            "title_shown_again": window.title() in texts(child("topBand")),
            "view": window.property("view"),
            "band": zone(child("topBand"), picture),
            "brand": zone(child("brand"), picture),
            "message_zone": zone(message, picture),
            # The small window that is open: its name, and what it shows.
            "dialog": {"name": dialog, **zone(content, picture), **tasks(content)} if content else {},
            "overlaps": overlaps([part for part in parts if id(part) not in over])
            + (overlaps(list(descendants(content))) if content else []),
            "style": QQuickStyle.name(),
            "focus": next((name for name in names if child(name).property("activeFocus")), ""),
            "keyboard": keyboard_place(window),
            "search": child("searchField").property("text"),
            "entries": [entry["id"] for entry in entries],
            "current": child("entryList").property("currentIndex"),
            "place": child("entryList").property("contentY"),
            "pages": PAGES,
            # Whether a tool is still open, and whether Arcana still looks for something each second.
            "watching": any(launcher.is_waiting for launcher in LAUNCHERS),
            "looking": watch.isActive(),
            "ended": ENDED,
            "message": message.property("text") if message.property("visible") else "",
            # Something went wrong: Kirigami.MessageType.Error, the last of its four kinds.
            "error": message.property("visible") and message.property("type") == 3,
            # The buttons of the message: their name for a screen reader, and whether they have the keyboard.
            "buttons": [[*for_screen_reader(button)[:1], role(button)] for button in buttons],
            "button": next((for_screen_reader(item)[0] for item in buttons if item.hasActiveFocus()), ""),
            "notifications": [text for item in reminders for text in texts(item)],
            # The open menu: the name of each line, whether it has the mark, and whether it can be chosen.
            "menu": [
                [item.property("text"), item.property("checked"), item.property("enabled")]
                for item in menu_items(window)
            ],
            "menu_cut": menu_is_cut(window),
            "menu_drawn": [drawn(label, picture) for item in menu_items(window) for label in labels(item)]
            if picture
            else [],
            "categories": lines(child("categoryList"), picture),
            "tools": tools,
            # What the list of the tools shows outside its lines.
            "placeholder": [text for text in texts(child("entryList")) if text not in in_lines],
            "placeholder_zone": zone(child("entryList"), picture) if not entries else {},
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
