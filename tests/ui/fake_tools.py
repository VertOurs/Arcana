# SPDX-License-Identifier: GPL-2.0-or-later
"""Fake commands of a Mageia system, for the scenarios of the acceptance test (test_scenarios.py).

Usage: fake_tools.py NAME [ARGUMENT...]

FAKE_FOLDER is the folder that these commands share with the test:
* bin/: the fake commands themselves, first in the PATH;
* scenario/windows.log: where the real test records the password windows;
* password: what the test answered to the last password window;
* arcana: the pipe that gives Arcana its keys;
* keys: the last keys that the test sent to another window than the one of Arcana;
* sources: there once Mageia Update has added its sources;
* removed: there while the package of Arcana is removed;
* faults: words that ask for a tool that behaves badly.
"""

from __future__ import annotations

import os
import subprocess
import sys
import time
import tomllib
from collections.abc import Callable
from pathlib import Path
from typing import TYPE_CHECKING

from arcana.core.catalog import load_catalog

if TYPE_CHECKING:
    from PySide6.QtWidgets import QWidget

FOLDER = Path(os.environ["FAKE_FOLDER"])
PASSWORD = FOLDER / "password"
KEYS = FOLDER / "keys"
SOURCES = FOLDER / "sources"
REMOVED = FOLDER / "removed"
FAULTS = FOLDER / "faults"
TABLE = Path(__file__).resolve().parents[2] / "scripts" / "acceptance" / "windows.toml"
PROBE = Path(__file__).with_name("window_probe.py")
# The tools that ask for a password when they open. The acceptance test compares the catalog with the
# real ones, in the virtual machine.
WITH_PASSWORD = {
    tool.command[0] for entry in load_catalog().entries for tool in entry.alternatives if tool.asks_password
}


def window_class(command: str) -> str:
    """The class of the window of the real tool, when it is known."""
    rows = tomllib.loads(TABLE.read_text(encoding="utf-8"))["tool"]
    name = next((row["class"] for row in rows if row["command"] == command), f"fake-{command}")
    return str(name[0] if isinstance(name, list) else name)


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


class Dialogs:
    """The main window of a tool, and its questions. It moves on with the keys of the test.

    Keys go to the active window, and are lost when it does nothing with them.
    """

    def __init__(self, name: str, title: str) -> None:
        from PySide6.QtWidgets import QApplication, QMainWindow

        KEYS.unlink(missing_ok=True)
        self.app = QApplication(["fake"])
        self.app.setDesktopFileName(name)
        self.app.setQuitOnLastWindowClosed(False)
        self.main_window = QMainWindow()
        self.main_window.setWindowTitle(title)
        self.main_window.show()

    def wait(self, seconds: float) -> None:
        end = time.monotonic() + seconds
        while time.monotonic() < end:
            self.app.processEvents()
            time.sleep(0.05)

    def ask(self, title: str) -> str:
        """Show a question, and give the keys that were pressed in it. Empty when it was closed."""
        from PySide6.QtWidgets import QDialog

        # Without a parent: KWin can then give the keyboard to the main window, as with the real tools.
        question = QDialog()
        question.setWindowTitle(title)
        question.show()
        pressed = ""
        while question.isVisible() and not pressed:
            self.wait(0.1)
            pressed = self.pressed(question)
        question.close()
        self.wait(0.1)
        return pressed

    def pressed(self, window: QWidget) -> str:
        active = self.app.activeWindow()
        if active is None or not KEYS.exists():
            # The keys may be for another tool.
            return ""
        keys = KEYS.read_text(encoding="utf-8")
        KEYS.unlink()
        return keys if active is window else ""

    def stay(self, act: Callable[[str], None] = lambda keys: None) -> None:
        """The main window alone, until it is closed. ``act`` gets the keys that are pressed in it."""
        while self.main_window.isVisible():
            self.wait(0.1)
            if keys := self.pressed(self.main_window):
                act(keys)


def translated(domain: str, text: str) -> str:
    """As in the real tools: the scenarios look for a title in the language of the session."""
    import gettext

    return gettext.translation(domain, "/usr/share/locale", ["en"], fallback=True).gettext(text)


def add_command(name: str) -> None:
    """Install a tool: as every fake command, a script that calls this file with its name."""
    script = (FOLDER / "bin" / "drakhardware").read_text(encoding="utf-8")
    command = FOLDER / "bin" / name
    command.write_text(script.replace("drakhardware", name), encoding="utf-8")
    command.chmod(0o755)


def dnfdragora(package: str) -> int:
    """As the real one with Qt (2.99.7): both windows have the title of the question while it is open."""
    title = "Software Management - dnfdragora"
    question = translated("dnfdragora", "Transaction result")
    dialogs = Dialogs("org.mageia.dnfdragora", title)
    # It reads the repositories first.
    dialogs.wait(1)
    # The main window takes the title first, while the list of the packages is made.
    dialogs.main_window.setWindowTitle(question)
    dialogs.wait(0.2)
    pressed = dialogs.ask(question)
    while "dnfdragora" in faults() and pressed:
        # The keys do nothing: the question stays.
        pressed = dialogs.ask(question)
    dialogs.main_window.setWindowTitle(title)
    if pressed == "Tab Tab Space" and has_password():
        add_command(package)
    dialogs.stay()
    return 0


def mageia_update() -> int:
    """The questions of drakrpm-update on a system that has no source for its updates."""
    dialogs = Dialogs("Drakrpm-update", "Software Management")
    if not SOURCES.exists():
        title = translated("rpmdrake", "Mirror choice")
        pressed = dialogs.ask(title)
        if pressed == "Tab Space":
            dialogs.ask(translated("rpmdrake", "How to choose manually your mirror"))
        # The list of the mirrors has the same title. It never comes without a network.
        if pressed != "Return" or "network" in faults() or dialogs.ask(title) != "Tab Tab Space":
            return 255
        SOURCES.touch()
        dialogs.wait(1)
    dialogs.stay()
    return 0


def emporium_page(name: str) -> int:
    """The page of a tool, with its button "Install"."""

    def install(keys: str) -> None:
        if "emporium-page" in faults():
            return
        if keys == " ".join(["Escape", *["Tab"] * 8, "Space"]) and has_password():
            add_command("partitionmanager")

    Dialogs(window_class("emporium"), name).stay(install)
    return 0


def gurpmi() -> int:
    """An RPM opened from a file manager. The second program, as root, has other windows."""
    dialogs = Dialogs("Gurpmi", "RPM installation")
    if dialogs.ask("RPM installation") != "Return" or not has_password():
        return 1
    if dialogs.ask("Package choice") != "Return" or dialogs.ask("Packages installation") != "Return":
        return 1
    print("=> ok", flush=True)
    dialogs.wait(1)
    REMOVED.unlink()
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
    if name == "dnfdragora":
        return dnfdragora(arguments[1]) if arguments[0] == "--install" else 1
    if name == "gurpmi":
        return gurpmi()
    if name in faults():
        return 3
    if name in WITH_PASSWORD and not has_password():
        if name != "partitionmanager":
            return 127
        # Opens all the same, without what it could not read.
        show(window_class(name), "An empty window")
        return 0
    if name == "drakrpm-update":
        return mageia_update()
    if name == "drakrpm":
        Dialogs(window_class(name), "Software Management").stay()
        return 0
    if name == "emporium" and "--application" in arguments:
        return emporium_page(arguments[-1])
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
    elif name == "password-window":
        show("org.kde.polkit-fake-agent", closes_with=PASSWORD)
    elif name == "systemctl":
        print("inactive")
    elif name == "rpm":
        # "rpm --verify" says nothing when all is well.
        package = arguments[-1]
        there = not REMOVED.exists() if package == "arcana" else (FOLDER / "bin" / package).exists()
        if there and arguments[0] == "-q":
            print(f"{package}-1.2.3-1.mga10.noarch")
        return 0 if there else 1
    elif name == "urpmq":
        print("Core Release" if SOURCES.exists() else "", end="")
    elif name == "journalctl":
        print("a message of the session")
    elif name == "pkaction":
        # What Mageia 10 answers: the program of the other action of the same name.
        print("  annotation:        org.freedesktop.policykit.exec.path -> /usr/libexec/drakfirewall6")
    elif name == "sudo" and "journalctl" in arguments:
        print("a message of the session\na message of the system")
    elif name == "sudo":
        if arguments != ["-n", "dnf", "-y", "remove", "arcana"]:
            return 1
        REMOVED.touch()
    else:
        return tool(name, arguments)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1], sys.argv[2:]))
