# SPDX-License-Identifier: GPL-2.0-or-later
"""The application around the window. A tiny QML file replaces the window: Kirigami is not needed."""

from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path

import pytest

PACKAGING = Path(__file__).resolve().parents[2] / "packaging"

# Ends by itself, with a status that nothing else gives.
WINDOW = """
import QtQml
QtObject {
    property var backend
    Component.onCompleted: Qt.callLater(() => Qt.exit(7))
}
"""
RUN = """
import gettext, sys
from pathlib import Path
from PySide6.QtQuickControls2 import QQuickStyle
from PySide6.QtWidgets import QApplication
from arcana.core.catalog import Catalog
from arcana.core.control_center import ControlCenter
from arcana.ui import application

class Application(QApplication):
    def exec(self):
        print(self.desktopFileName(), QQuickStyle.name())
        return QApplication.exec()

application.QApplication = Application
nothing = gettext.NullTranslations()
center = ControlCenter(Catalog((), ()), nothing, (), Path(sys.argv[2]))
sys.exit(application.run(["arcana"], nothing, center, Path(sys.argv[1])))
"""


@pytest.mark.parametrize(("chosen", "style"), [("", "org.kde.desktop"), ("Basic", "Basic")])
def test_the_application(tmp_path: Path, chosen: str, style: str) -> None:
    window = tmp_path / "Window.qml"
    window.write_text(WINDOW, encoding="utf-8")
    environment = os.environ | {"QT_QPA_PLATFORM": "offscreen", "QT_QUICK_CONTROLS_STYLE": chosen}
    command = [sys.executable, "-c", RUN, str(window), str(tmp_path / "settings.json")]
    result = subprocess.run(command, env=environment, capture_output=True, text=True, timeout=60, check=False)
    # The status of Qt is the one of the command.
    assert result.returncode == 7, result.stderr
    # Wayland finds the icon and the name of the window with the name of the desktop file.
    (desktop_file,) = PACKAGING.glob("*.desktop.in")
    assert result.stdout.split() == [desktop_file.name.removesuffix(".desktop.in"), style]
