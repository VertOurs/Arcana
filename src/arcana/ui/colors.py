# SPDX-License-Identifier: GPL-2.0-or-later
"""The dark mode outside Plasma (ADR 0010).

Kirigami takes its colours from the files of KDE. Without them, it uses the light colours of Breeze,
even when the desktop is dark. No colour is written here: they all come from the dark scheme of Breeze.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from pathlib import Path

from PySide6.QtCore import QStandardPaths, Qt
from PySide6.QtGui import QColor, QIcon, QPalette
from PySide6.QtWidgets import QApplication

from arcana.core.colors import Parts, color, has_colors, read_parts, user_file
from arcana.core.selection import current_desktops

# The desktop that gives its colours to Kirigami itself: nothing to do there.
PLASMA = "KDE"
# In /usr/share, from the package breeze-common. Without it, Arcana stays light.
DARK_SCHEME = "color-schemes/BreezeDark.colors"
# What KDE reads to use another colour scheme for one application.
SCHEME_PROPERTY = "KDE_COLOR_SCHEME_PATH"
# Kirigami takes some icons in Breeze outside Plasma, and three of the catalog are in one colour there:
# dark ones cannot be seen on a dark window. Kirigami reads this name once: after a change of mode, these
# three keep their first colour until Arcana starts again. Both themes are in breeze-icons, which
# Kirigami brings.
LIGHT_ICONS, DARK_ICONS = "breeze", "breeze-dark"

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


def arguments(argv: Sequence[str], environment: Mapping[str, str]) -> list[str]:
    """The arguments for Qt, with what tells it whether the desktop is dark.

    An argument and not the variable QT_QPA_PLATFORMTHEME: the tools would inherit the variable. The
    one of the user stays, and wins.
    """
    program, *others = argv
    if PLASMA in current_desktops(environment) or environment.get("QT_QPA_PLATFORMTHEME"):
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
    """Make the window dark when the desktop is dark, now and at each change.

    Never on Plasma, nor for a user who chose colours in the settings of KDE.
    """
    if PLASMA in current_desktops(environment) or has_colors(read_parts(user_file(environment))):
        return

    def follow(scheme: Qt.ColorScheme) -> None:
        data = QStandardPaths.StandardLocation.GenericDataLocation
        file = QStandardPaths.locate(data, DARK_SCHEME) if scheme == Qt.ColorScheme.Dark else ""
        if file == (app.property(SCHEME_PROPERTY) or ""):
            return
        # Kirigami reads the property again when the palette changes: in this order.
        app.setProperty(SCHEME_PROPERTY, file or None)
        QIcon.setFallbackThemeName(DARK_ICONS if file else LIGHT_ICONS)
        app.setPalette(palette(read_parts(Path(file))) if file else QPalette())

    hints = app.styleHints()
    follow(hints.colorScheme())
    hints.colorSchemeChanged.connect(follow)
