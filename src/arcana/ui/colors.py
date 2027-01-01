# SPDX-License-Identifier: GPL-2.0-or-later
"""The dark mode outside Plasma (ADR 0010).

Kirigami takes its colours from the files of KDE. Without them, it uses the light colours of Breeze,
even when the desktop is dark. And an account that has opened Plasma once keeps the colours of Plasma,
whatever the desktop of today. No colour is written here: they all come from the two schemes of Breeze.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from pathlib import Path

from PySide6.QtCore import QStandardPaths, Qt
from PySide6.QtGui import QColor, QIcon, QPalette
from PySide6.QtWidgets import QApplication

from arcana.core.colors import Parts, color, read_parts
from arcana.core.selection import current_desktops

# The desktop that gives its colours to Kirigami itself: nothing to do there.
PLASMA = "KDE"
# The variable of a user who chose how Qt asks the desktop, or of LXQt: Arcana then adds nothing.
PLATFORM_THEME = "QT_QPA_PLATFORMTHEME"
# What KDE reads to use another colour scheme for one application.
SCHEME_PROPERTY = "KDE_COLOR_SCHEME_PATH"
# For each mode: the colours, in /usr/share from the package breeze-common (without it, Arcana imposes
# nothing), and the spare icons. Kirigami takes some icons in Breeze outside Plasma: those in one
# colour cannot be seen when they are dark on a dark window. Kirigami reads this name once: after a
# change of mode, they keep their first colour. So the ones that Arcana shows are masks, which take the
# colour of the text. Both themes are in breeze-icons, which Kirigami brings.
MODES = {
    Qt.ColorScheme.Light: ("color-schemes/BreezeLight.colors", "breeze"),
    Qt.ColorScheme.Dark: ("color-schemes/BreezeDark.colors", "breeze-dark"),
}

Role = QPalette.ColorRole
# Where each colour of Qt is in a colour scheme of KDE. The title bar and the border of the window
# use them; what is inside the window reads the scheme itself.
ROLES = {
    Role.Window: ("Window", "BackgroundNormal"),
    Role.WindowText: ("Window", "ForegroundNormal"),
    Role.Base: ("View", "BackgroundNormal"),
    Role.AlternateBase: ("View", "BackgroundAlternate"),
    Role.Text: ("View", "ForegroundNormal"),
    Role.PlaceholderText: ("View", "ForegroundInactive"),
    Role.Link: ("View", "ForegroundLink"),
    Role.LinkVisited: ("View", "ForegroundVisited"),
    Role.Button: ("Button", "BackgroundNormal"),
    Role.ButtonText: ("Button", "ForegroundNormal"),
    Role.Highlight: ("Selection", "BackgroundNormal"),
    Role.HighlightedText: ("Selection", "ForegroundNormal"),
    Role.ToolTipBase: ("Tooltip", "BackgroundNormal"),
    Role.ToolTipText: ("Tooltip", "ForegroundNormal"),
}


def asks_the_desktop(environment: Mapping[str, str]) -> bool:
    """Tell whether Arcana takes the mode of the desktop: never on Plasma, nor against the user."""
    return PLASMA not in current_desktops(environment) and not environment.get(PLATFORM_THEME)


def arguments(argv: Sequence[str], environment: Mapping[str, str]) -> list[str]:
    """The arguments for Qt, with what tells it whether the desktop is dark.

    An argument and not the variable QT_QPA_PLATFORMTHEME: the tools would inherit the variable.
    """
    program, *others = argv
    if not asks_the_desktop(environment):
        return [program, *others]
    return [program, "-platformtheme", "xdgdesktopportal", *others]


def palette(scheme: Parts) -> QPalette:
    """The colours of a scheme, as Qt keeps them. Qt makes the other ones from the first two."""
    found = {role: color(scheme, *place) for role, place in ROLES.items()}
    known = {role: QColor(*parts) for role, parts in found.items() if parts}
    if not {Role.Button, Role.Window} <= known.keys():
        return QPalette()
    result = QPalette(known[Role.Button], known[Role.Window])
    for role, value in known.items():
        result.setColor(role, value)
    return result


def follow_dark_mode(app: QApplication, environment: Mapping[str, str]) -> None:
    """Make the window light or dark as the desktop is, now and at each change.

    The colours that Plasma left in the settings of the user do not count: Plasma writes them by itself.
    """
    if not asks_the_desktop(environment):
        return
    font = app.font()

    def follow(scheme: Qt.ColorScheme) -> None:
        # A desktop that does not tell its mode has none here: nothing is imposed.
        name, icons = MODES.get(scheme, ("", ""))
        data = QStandardPaths.StandardLocation.GenericDataLocation
        file = QStandardPaths.locate(data, name) if name else ""
        if file == (app.property(SCHEME_PROPERTY) or ""):
            return
        # Kirigami reads the property again when the palette changes: in this order.
        app.setProperty(SCHEME_PROPERTY, file or None)
        QIcon.setFallbackThemeName(icons)
        app.setPalette(palette(read_parts(Path(file))) if file else QPalette())

    hints = app.styleHints()
    follow(hints.colorScheme())
    hints.colorSchemeChanged.connect(follow)
    # After this signal, the font of the application becomes "monospace" (Qt 6.10 on GNOME and Xfce,
    # cause not found): the lines made later would have it. A font that Arcana sets stays.
    hints.colorSchemeChanged.connect(lambda: app.setFont(font))
