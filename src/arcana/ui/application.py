# SPDX-License-Identifier: GPL-2.0-or-later
"""The graphical application."""

from __future__ import annotations

import gettext
import os
import signal
import sys
from collections.abc import Sequence
from pathlib import Path

from PySide6.QtCore import QUrl
from PySide6.QtGui import QIcon
from PySide6.QtQml import QQmlApplicationEngine, QQmlError
from PySide6.QtQuickControls2 import QQuickStyle
from PySide6.QtWidgets import QApplication

from arcana.core.control_center import ControlCenter
from arcana.ui import colors
from arcana.ui.backend import Backend
from arcana.ui.images import PROGRAM
from arcana.ui.translator import GettextTranslator

# Name of the desktop file: it gives the window its icon and its place in the task bar on Wayland.
APPLICATION_ID = "io.github.vertours.Arcana"
# The icon of the desktop file, which the package puts in the icon theme "hicolor".
ICON = APPLICATION_ID
MAIN_QML = Path(__file__).parent / "qml" / "Main.qml"


def select_style() -> None:
    """Use the desktop style of KDE, unless the user or the desktop chose another one."""
    if not os.environ.get("QT_QUICK_CONTROLS_STYLE"):
        QQuickStyle.setStyle("org.kde.desktop")


def run(
    argv: Sequence[str],
    translations: gettext.NullTranslations,
    control_center: ControlCenter,
    qml_file: Path = MAIN_QML,
) -> int:
    """Open the window, wait until it is closed, and return the exit status."""
    select_style()
    # Before the application: Qt gives this name to the desktop as soon as it starts, and only once.
    QApplication.setDesktopFileName(APPLICATION_ID)
    # Not a QGuiApplication: on Plasma, plasma-integration would replace the style chosen above by
    # org.kde.breeze. Its package only works alone since 2026-12-27, the day Mageia made it install
    # the module that it needs (docs/DEPENDENCIES.md, "Traps").
    app = QApplication(colors.arguments(argv, os.environ))
    app.setApplicationName("arcana")
    # For X11. Wayland reads the icon in the desktop file. The second one: Arcana is not installed.
    app.setWindowIcon(QIcon.fromTheme(ICON, QIcon(str(PROGRAM))))
    colors.follow_dark_mode(app, os.environ)
    translator = GettextTranslator(translations, app)
    app.installTranslator(translator)

    backend = Backend(control_center, app)
    engine = QQmlApplicationEngine()
    engine.setInitialProperties({"backend": backend})
    problems: list[QQmlError] = []
    engine.warnings.connect(problems.extend)
    engine.load(QUrl.fromLocalFile(str(qml_file)))
    if not engine.rootObjects():
        message = translations.gettext(
            "Arcana could not open its window. Check that Kirigami and qqc2-desktop-style are installed."
        )
        print(message, file=sys.stderr)
        if problems:
            # Qt goes from the consequences to their origin: the last one says what is missing.
            cause = problems[-1].toString()
            print(translations.gettext("Cause given by Qt: {cause}").format(cause=cause), file=sys.stderr)
        return 1
    # Python only sees a signal between two of its own instructions, and Qt gives it none while it
    # waits: Ctrl-C in a terminal would do nothing.
    signal.signal(signal.SIGINT, signal.SIG_DFL)
    status = app.exec()
    # The engine must go before the application: Qt does not support the other order.
    del engine
    return status
