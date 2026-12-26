# SPDX-License-Identifier: GPL-2.0-or-later
"""Fake commands of a Mageia system, for the scenarios of the acceptance test (test_scenarios.py).

Usage: fake_tools.py NAME [ARGUMENT...]

FAKE_FOLDER is the folder that these commands share with the test:
* bin/: the fake commands themselves, first in the PATH;
* scenario/windows.log: where the real test records the password windows;
* password: what the test answered to the last password window;
* arcana: the pipe that gives Arcana its keys;
* faults: words that ask for a tool that behaves badly.
"""

from __future__ import annotations

import os
import subprocess
import sys
import time
import tomllib
from pathlib import Path

FOLDER = Path(os.environ["FAKE_FOLDER"])
PASSWORD = FOLDER / "password"
FAULTS = FOLDER / "faults"
TABLE = Path(__file__).resolve().parents[2] / "scripts" / "acceptance" / "windows.toml"
PROBE = Path(__file__).with_name("window_probe.py")


def window_class(command: str) -> str:
    """The class of the window of the real tool, when it is known."""
    rows = tomllib.loads(TABLE.read_text(encoding="utf-8"))["tool"]
    name = next((row["class"] for row in rows if row["command"] == command), "?")
    if isinstance(name, list):
        return str(name[0])
    return f"fake-{command}" if name == "?" else str(name)


def show(name: str, title: str = "", closes_with: Path | None = None) -> None:
    """Show a window, until it is closed or until a file appears."""
    from PySide6.QtCore import QTimer
    from PySide6.QtWidgets import QApplication, QLabel

    app = QApplication(["fake"])
    app.setDesktopFileName(name)
    label = QLabel(f"This is {name}")
    label.setWindowTitle(title or f"Title of {name}")
    label.show()
    timer = QTimer()
    if closes_with:
        timer.timeout.connect(lambda: closes_with.exists() and app.quit())
        timer.start(100)
    app.exec()


def dnfdragora() -> int:
    """Its main window, the question about the package, and its answer by the keys of the test.

    As the real one with Qt (2.99.7): both windows have the title of the question as long as it is
    open, and only the question does something with the keys.
    """
    import gettext

    from PySide6.QtCore import QTimer
    from PySide6.QtWidgets import QApplication, QDialog, QMainWindow

    keys = FOLDER / "dnfdragora-keys"
    keys.unlink(missing_ok=True)
    app = QApplication(["fake"])
    app.setDesktopFileName("org.mageia.dnfdragora")
    main_window = QMainWindow()
    main_window.setWindowTitle("Software Management - dnfdragora")
    main_window.show()
    # Without a parent: KWin can then give the keyboard to the main window, as with the real one.
    question = QDialog()
    # As in the real one: the scenario looks for this title in the language of the session.
    translations = gettext.translation("dnfdragora", "/usr/share/locale", ["en"], fallback=True)
    question.setWindowTitle(translations.gettext("Transaction result"))
    question.finished.connect(lambda: main_window.setWindowTitle("Software Management - dnfdragora"))

    def ask() -> None:
        # The main window takes the title first, while the list of the packages is made.
        main_window.setWindowTitle(question.windowTitle())
        QTimer.singleShot(200, question.show)

    # It reads the repositories first.
    QTimer.singleShot(1000, ask)

    def look() -> None:
        pressed = keys.read_text().split() if keys.exists() else []
        if not pressed:
            return
        # Keys go to the active window, and are lost when it does nothing with them.
        keys.unlink()
        if question.isActiveWindow() and "dnfdragora" not in faults():
            question.close()
            if pressed == ["Tab", "Tab", "Space"] and has_password():
                bleachbit = FOLDER / "bin" / "bleachbit"
                bleachbit.symlink_to("/usr/bin/bleachbit")

    timer = QTimer()
    timer.timeout.connect(look)
    timer.start(100)
    app.exec()
    return 0


def faults() -> list[str]:
    """The tools that behave badly in this test."""
    return FAULTS.read_text().split() if FAULTS.exists() else []


def has_password() -> bool:
    """Ask for the password as polkit does: a line in the record, then a window."""
    PASSWORD.unlink(missing_ok=True)
    with (FOLDER / "scenario" / "windows.log").open("a") as log:
        log.write("  Path=/x  Interface=x  Member=BeginAuthentication\n")
    # Not at once, as on a real system.
    time.sleep(0.5)
    # Another program, as on a real system.
    subprocess.run([sys.executable, __file__, "password-window"], check=True)
    return PASSWORD.read_text() == "typed"


def start_arcana(arguments: list[str]) -> None:
    """What systemd-run and kstart start is Arcana with a pipe for its keys."""
    environment = dict(os.environ)
    for argument in arguments:
        name, _, value = argument.removeprefix("--setenv=").partition("=")
        if name in ("PATH", "LANGUAGE"):
            environment[name] = value
    qml = Path(os.environ["FAKE_QML"])
    # An existing pipe opened for reading and writing: it never ends by itself.
    keys = os.open(FOLDER / "arcana", os.O_RDWR)
    subprocess.Popen(
        [sys.executable, str(PROBE), os.environ["FAKE_LOCALES"], environment["LANGUAGE"], str(qml), "stdin"],
        env=environment,
        stdin=keys,
        stdout=subprocess.DEVNULL,
        stderr=(FOLDER / "installed.log").open("a"),
        start_new_session=True,
    )


def tool(name: str, arguments: list[str]) -> int:
    if name == "systemsettings" and arguments == ["kcm_clock"]:
        # One page is real: tests/ui/test_real_tools.py opens them all.
        return subprocess.run(["/usr/bin/systemsettings", *arguments], check=False).returncode
    if name == "gio":
        # "gio launch" opens a terminal, and does not wait for it.
        subprocess.Popen([sys.executable, __file__, "terminal"], start_new_session=True)
        return 0
    if name == "dnfdragora":
        return dnfdragora() if arguments == ["--install", "bleachbit"] else 1
    if name in faults():
        return 3
    if name in ("drakhardware", "drakrpm") and not has_password():
        return 127
    if name == "partitionmanager" and not has_password():
        # Opens all the same, without what it could not read.
        show(window_class(name), "An empty window")
        return 0
    if name == "emporium" and "--application" in arguments:
        show(window_class(name), arguments[-1])
        return 0
    if name == "emporium":
        running = FOLDER / "emporium-is-open"
        if running.exists():
            return 0
        running.touch()
        show(window_class(name))
        running.unlink()
        return 0
    show(window_class(name))
    return 0


def main(name: str, arguments: list[str]) -> int:
    if name == "systemd-run" and "--property=ExitType=cgroup" not in arguments:
        # systemd would end the open tools with Arcana.
        return 1
    if name in ("systemd-run", "kstart"):
        start_arcana(arguments)
    elif name == "terminal":
        window = [sys.executable, __file__, "terminal-window"]
        with subprocess.Popen(window) as process:
            has_password()
            process.terminate()
    elif name == "terminal-window":
        show(window_class("gio"))
    elif name == "password-window":
        show("org.kde.polkit-fake-agent", closes_with=PASSWORD)
    elif name == "systemctl":
        print("inactive")
    elif name == "rpm":
        if arguments == ["-q", "bleachbit"] and (FOLDER / "bin" / "bleachbit").exists():
            print("bleachbit-5.0.2-1.mga10.noarch")
            return 0
        return 1
    elif name == "pkaction":
        # What Mageia 10 answers: the program of the other action of the same name.
        print("  annotation:        org.freedesktop.policykit.exec.path -> /usr/libexec/drakfirewall6")
    elif name == "sudo":
        # sudo -n dnf -y remove emporium
        if arguments[1:] != ["dnf", "-y", "remove", "emporium"]:
            return 1
        (FOLDER / "bin" / "emporium").unlink()
    else:
        return tool(name, arguments)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1], sys.argv[2:]))
