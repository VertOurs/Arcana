# SPDX-License-Identifier: GPL-2.0-or-later
"""The application around the window. A tiny QML file replaces the window: Kirigami is not needed."""

from __future__ import annotations

import os
import signal
import subprocess
import sys
import threading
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
# Says when it is there, and stays.
WINDOW_THAT_STAYS = """
import QtQml
QtObject {
    property var backend
    Component.onCompleted: Qt.callLater(() => console.warn("ready"))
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


def test_ctrl_c_in_a_terminal_stops_arcana(tmp_path: Path) -> None:
    window = tmp_path / "Window.qml"
    window.write_text(WINDOW_THAT_STAYS, encoding="utf-8")
    environment = os.environ | {"QT_QPA_PLATFORM": "offscreen", "QT_FORCE_STDERR_LOGGING": "1"}
    command = [sys.executable, "-c", RUN, str(window), str(tmp_path / "settings.json")]
    with subprocess.Popen(command, env=environment, stderr=subprocess.PIPE, text=True) as process:
        assert process.stderr is not None
        # Without any line, the reading would wait for ever.
        watchdog = threading.Timer(30, process.kill)
        watchdog.start()
        try:
            assert any("ready" in line for line in process.stderr)
            process.send_signal(signal.SIGINT)
            assert process.wait(10) == -signal.SIGINT
        finally:
            watchdog.cancel()
            process.kill()
