# SPDX-License-Identifier: GPL-2.0-or-later
"""The dark mode outside Plasma, without a window. The real desktops: test_other_desktops.py."""

from __future__ import annotations

from pathlib import Path
from typing import cast

import pytest
from PySide6.QtCore import QObject, Qt, Signal
from PySide6.QtGui import QColor, QFont, QIcon, QPalette
from PySide6.QtWidgets import QApplication

from arcana.ui.colors import SCHEME_PROPERTY, arguments, follow_dark_mode, palette

DARK, LIGHT, UNKNOWN = Qt.ColorScheme.Dark, Qt.ColorScheme.Light, Qt.ColorScheme.Unknown
# Colours that no theme has: the ones of these files must be used.
SCHEME = "[Colors:Window]\nBackgroundNormal=%s,2,3\n[Colors:Button]\nBackgroundNormal=4,5,6\n"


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
        self.current = QFont("The font of the start")

    def styleHints(self) -> Hints:
        return self.hints

    def setPalette(self, colors: QPalette) -> None:
        own = colors.isBrushSet(QPalette.ColorGroup.Active, QPalette.ColorRole.Window)
        name = colors.color(QPalette.ColorRole.Window).name() if own else ""
        self.changes.append((self.property(SCHEME_PROPERTY) or "", name, QIcon.fallbackThemeName()))

    def font(self) -> QFont:
        return self.current

    def setFont(self, font: QFont) -> None:
        self.current = font


@pytest.fixture
def schemes(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    """The folder of the two schemes of Breeze."""
    folder = tmp_path / "color-schemes"
    folder.mkdir()
    for name, red in (("Dark", 1), ("Light", 9)):
        folder.joinpath(f"Breeze{name}.colors").write_text(SCHEME % red, encoding="utf-8")
    # An empty name gives back the one of the system.
    QIcon.setFallbackThemeName("")
    monkeypatch.setenv("XDG_DATA_HOME", str(tmp_path / "none"))
    monkeypatch.setenv("XDG_DATA_DIRS", str(tmp_path))
    return folder


def follow(app: Application, home: Path, desktop: str = "GNOME", **others: str) -> None:
    follow_dark_mode(cast(QApplication, app), {"HOME": str(home), "XDG_CURRENT_DESKTOP": desktop} | others)


def in_dark(schemes: Path) -> tuple[str, str, str]:
    """What Arcana imposes on a dark desktop: the file, its colour and the spare icons."""
    return str(schemes / "BreezeDark.colors"), "#010203", "breeze-dark"


def in_light(schemes: Path) -> tuple[str, str, str]:
    return str(schemes / "BreezeLight.colors"), "#090203", "breeze"


def test_follows_the_mode_of_the_desktop(schemes: Path, tmp_path: Path) -> None:
    app = Application(DARK)
    follow(app, tmp_path)
    dark, light = in_dark(schemes), in_light(schemes)
    assert app.changes == [dark]
    for mode in (DARK, LIGHT, LIGHT, DARK):
        app.hints.colorSchemeChanged.emit(mode)
    # Only the real changes.
    assert app.changes == [dark, light, dark]


def test_a_light_desktop_is_light(schemes: Path, tmp_path: Path) -> None:
    app = Application(LIGHT)
    follow(app, tmp_path)
    assert app.changes == [in_light(schemes)]


def test_a_desktop_that_tells_nothing_changes_nothing(schemes: Path, tmp_path: Path) -> None:
    app = Application(UNKNOWN)
    follow(app, tmp_path)
    assert app.changes == []
    # It tells something, then nothing again: what was imposed is taken away.
    icons = QIcon.fallbackThemeName()
    app.hints.colorSchemeChanged.emit(DARK)
    app.hints.colorSchemeChanged.emit(UNKNOWN)
    assert app.changes == [in_dark(schemes), ("", "", icons)]


@pytest.mark.parametrize(
    ("desktop", "others"), [("KDE", {}), ("GNOME", {"QT_QPA_PLATFORMTHEME": "qt6ct"})], ids=["plasma", "user"]
)
def test_stays_out_of_the_way(schemes: Path, tmp_path: Path, desktop: str, others: dict[str, str]) -> None:
    """Plasma gives its colours itself, and a user who chose the platform theme keeps its colours."""
    app = Application(DARK)
    follow(app, tmp_path, desktop, **others)
    app.hints.colorSchemeChanged.emit(LIGHT)
    assert app.changes == []


@pytest.mark.parametrize("config", [".config", "elsewhere"])
def test_the_colours_that_plasma_left_do_not_count(schemes: Path, tmp_path: Path, config: str) -> None:
    file = tmp_path / config / "kdeglobals"
    file.parent.mkdir()
    file.write_text("[General]\nColorScheme=BreezeLight\n[Colors:View]\nBackgroundNormal=1,1,1\n", "utf-8")
    app = Application(DARK)
    follow(app, tmp_path, XDG_CONFIG_HOME=str(file.parent))
    app.hints.colorSchemeChanged.emit(LIGHT)
    assert app.changes == [in_dark(schemes), in_light(schemes)]


def test_without_the_schemes_nothing_changes(schemes: Path, tmp_path: Path) -> None:
    for file in schemes.iterdir():
        file.unlink()
    app = Application(DARK)
    follow(app, tmp_path)
    app.hints.colorSchemeChanged.emit(LIGHT)
    assert app.changes == []


@pytest.mark.parametrize("installed", [True, False])
def test_the_font_of_the_start_stays(schemes: Path, tmp_path: Path, installed: bool) -> None:
    if not installed:
        for file in schemes.iterdir():
            file.unlink()
    app = Application(LIGHT)
    font = app.font()
    follow(app, tmp_path)
    for mode in (DARK, LIGHT):
        # What Qt does on GNOME and Xfce when the mode changes.
        app.setFont(QFont("monospace"))
        app.hints.colorSchemeChanged.emit(mode)
        assert app.font() == font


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
