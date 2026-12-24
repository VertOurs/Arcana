# SPDX-License-Identifier: GPL-2.0-or-later
"""Run the application in a process of its own, look at its window, then quit.

Usage: window_probe.py LOCALE_DIR LANGUAGE [QML_FILE]. Prints the titles of the visible windows.
"""

from __future__ import annotations

import sys
from pathlib import Path

from PySide6.QtCore import QTimer
from PySide6.QtGui import QGuiApplication

from arcana.core.i18n import load_translations
from arcana.ui import application


class ProbeApplication(QGuiApplication):
    """An application that closes itself once its window has been drawn."""

    def exec(self) -> int:  # type: ignore[override]  # static in the stubs, called on the instance
        QTimer.singleShot(500, self.report)
        return QGuiApplication.exec()

    def report(self) -> None:
        for window in self.topLevelWindows():
            if window.isVisible():
                print(window.title())
        self.quit()


if __name__ == "__main__":
    application.QGuiApplication = ProbeApplication  # type: ignore[attr-defined]  # only in this process
    translations = load_translations(Path(sys.argv[1]), [sys.argv[2]])
    qml_file = Path(sys.argv[3]) if len(sys.argv) > 3 else application.MAIN_QML
    sys.exit(application.run(["arcana"], translations, qml_file))
