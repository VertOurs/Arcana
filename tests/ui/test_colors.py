# SPDX-License-Identifier: GPL-2.0-or-later
"""The dark mode outside Plasma, without a window. The real desktops: test_other_desktops.py."""

from __future__ import annotations

from pathlib import Path
from typing import cast

import pytest
from PySide6.QtCore import QObject, Qt, Signal
from PySide6.QtGui import QColor, QIcon, QPalette
from PySide6.QtWidgets import QApplication

from arcana.ui.colors import SCHEME_PROPERTY, arguments, follow_dark_mode, palette

DARK, LIGHT = Qt.ColorScheme.Dark, Qt.ColorScheme.Light
# Colours that no theme has: the ones of this file must be used.
SCHEME = "[Colors:Window]\nBackgroundNormal=1,2,3\n[Colors:Button]\nBackgroundNormal=4,5,6\n"


@pytest.mark.parametrize(
    ("environment", "added"),
    [
        ({}, True),
        ({"XDG_CURRENT_DESKTOP": "GNOME"}, True),
        ({"XDG_CURRENT_DESKTOP": "XFCE"}, True),
        ({"XDG_CURRENT_DESKTOP": "KDE"}, False),
        # The choice of the user, or of LXQt.
        ({"XDG_CURRENT_DESKTOP": "LXQt", "QT_QPA_PLATFORMTHEME": "lxqt"}, False),
    ],
)
def test_asks_the_desktop_for_its_mode(environment: dict[str, str], added: bool) -> None:
    ours = ["-platformtheme", "xdgdesktopportal"] if added else []
    # Before the arguments of the user: for Qt, the last one wins.
    assert arguments(["arcana", "-x"], environment) == ["arcana", *ours, "-x"]


class Hints(QObject):
    """What Qt says of the desktop."""

    colorSchemeChanged = Signal(Qt.ColorScheme)

    def __init__(self, scheme: Qt.ColorScheme) -> None:
        super().__init__()
        self.scheme = scheme

    def colorScheme(self) -> Qt.ColorScheme:
        return self.scheme


class Application(QObject):
    """A stand-in: without a screen, Qt is always light."""

    def __init__(self, scheme: Qt.ColorScheme) -> None:
        super().__init__()
        self.hints = Hints(scheme)
        # Each palette, with the scheme and the icons that Kirigami finds when it comes.
        self.changes: list[tuple[str, str, str]] = []

    def styleHints(self) -> Hints:
        return self.hints

    def setPalette(self, colors: QPalette) -> None:
        own = colors.isBrushSet(QPalette.ColorGroup.Active, QPalette.ColorRole.Window)
        name = colors.color(QPalette.ColorRole.Window).name() if own else ""
        self.changes.append((self.property(SCHEME_PROPERTY) or "", name, QIcon.fallbackThemeName()))


@pytest.fixture
def scheme(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    file = tmp_path / "color-schemes" / "BreezeDark.colors"
    file.parent.mkdir()
    file.write_text(SCHEME, encoding="utf-8")
    monkeypatch.setenv("XDG_DATA_HOME", str(tmp_path / "none"))
    monkeypatch.setenv("XDG_DATA_DIRS", str(tmp_path))
    return file


def follow(app: Application, home: Path, desktop: str = "GNOME") -> None:
    follow_dark_mode(cast(QApplication, app), {"HOME": str(home), "XDG_CURRENT_DESKTOP": desktop})


def test_follows_the_mode_of_the_desktop(scheme: Path, tmp_path: Path) -> None:
    app = Application(DARK)
    follow(app, tmp_path)
    dark, light = (str(scheme), "#010203", "breeze-dark"), ("", "", "breeze")
    assert app.changes == [dark]
    for mode in (DARK, LIGHT, LIGHT, DARK):
        app.hints.colorSchemeChanged.emit(mode)
    # Only the real changes.
    assert app.changes == [dark, light, dark]


def test_a_light_desktop_changes_nothing(scheme: Path, tmp_path: Path) -> None:
    app = Application(LIGHT)
    follow(app, tmp_path)
    assert app.changes == []


def test_plasma_keeps_its_colours(scheme: Path, tmp_path: Path) -> None:
    app = Application(DARK)
    follow(app, tmp_path, "KDE")
    app.hints.colorSchemeChanged.emit(DARK)
    assert app.changes == []


def test_the_colours_of_the_user_stay(scheme: Path, tmp_path: Path) -> None:
    file = tmp_path / ".config" / "kdeglobals"
    file.parent.mkdir()
    file.write_text("[General]\nColorScheme=BreezeClassic\n", encoding="utf-8")
    app = Application(DARK)
    follow(app, tmp_path)
    app.hints.colorSchemeChanged.emit(DARK)
    assert app.changes == []


def test_stays_light_without_the_dark_scheme(scheme: Path, tmp_path: Path) -> None:
    scheme.unlink()
    app = Application(DARK)
    follow(app, tmp_path)
    assert app.changes == []


def test_the_palette_has_the_colours_of_the_scheme() -> None:
    parts = {
        "[Colors:Window]": {"BackgroundNormal": "1,2,3"},
        "[Colors:Button]": {"BackgroundNormal": "4,5,6"},
    }
    colors = palette(parts | {"[Colors:View]": {"ForegroundNormal": "7,8,9"}})
    role = QPalette.ColorRole
    assert colors.color(role.Window) == QColor(1, 2, 3)
    assert colors.color(role.Button) == QColor(4, 5, 6)
    assert colors.color(role.Text) == QColor(7, 8, 9)
    # A scheme that is not whole gives nothing, rather than a window half dark.
    assert palette({}) == QPalette()
