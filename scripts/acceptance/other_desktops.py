#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-or-later
"""The scenarios "gnome" and "xfce" of the acceptance test: Arcana in the session of another desktop.

Usage: other_desktops.py run SCENARIO FOLDER ACK_FOLDER

Started like scenarios.py, once vm-acceptance-guest.sh has opened the session. KWin is not there to list
the windows: the keys and the pictures of the host do the work, and the checks look at the programs that
run. What the windows show is for a person, on the pictures.
"""

from __future__ import annotations

import os
import subprocess
import sys
import time
from collections.abc import Iterator, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import TYPE_CHECKING

from arcana.core.catalog import Alternative, load_catalog
from arcana.core.control_center import ControlCenter
from arcana.core.i18n import load_translations
from arcana.core.search import simplify
from arcana.core.selection import choose, current_desktops
from arcana.core.settings import preferred_tools, settings_file

if TYPE_CHECKING:
    from scripts.acceptance import scenarios
else:
    # Next to this file, wherever it is started from.
    import scenarios

# Another command in the tests.
COMMAND = os.environ.get("ARCANA_VM_COMMAND", scenarios.COMMAND)
ENTRY = "date-time"
# The letters that are at the same place on a French keyboard and on a US one: the keyboard of the new
# session may not be the one of Plasma.
NEUTRAL = frozenset("bcdefghijklnoprstuvxy")


@dataclass(frozen=True)
class Session:
    """What tells a session, and what makes it dark."""

    # Its name in XDG_CURRENT_DESKTOP, and the variable that names its screen.
    desktop: str
    screen: str
    dark: tuple[str, ...]


THEME = ("xfconf-query", "--channel", "xsettings", "--property", "/Net/ThemeName", "--create")
SESSIONS = {
    "gnome": Session(
        "GNOME",
        "WAYLAND_DISPLAY",
        ("gsettings", "set", "org.gnome.desktop.interface", "color-scheme", "prefer-dark"),
    ),
    "xfce": Session("XFCE", "DISPLAY", (*THEME, "--type", "string", "--set", "Adwaita-dark")),
}


def programs() -> Iterator[Path]:
    """The folder in /proc of each program that runs."""
    return (folder for folder in Path("/proc").iterdir() if folder.name.isdigit())


def variables_of(session: Session) -> dict[str, str] | None:
    """The variables of a program of the session, with its bus and its screen. None before it is there."""
    for program in programs():
        try:
            text = (program / "environ").read_bytes().decode(errors="replace")
        except OSError:
            # Over, or of another user.
            continue
        variables = dict(item.split("=", 1) for item in text.split("\0") if "=" in item)
        needed = (session.screen, "DBUS_SESSION_BUS_ADDRESS")
        if session.desktop in current_desktops(variables) and all(map(variables.get, needed)):
            return variables
    return None


def commands_under(pid: int) -> list[str]:
    """The command lines of the programs that a program started, and of those that they started."""
    parents: dict[int, list[Path]] = {}
    for program in programs():
        try:
            # After the name, which can hold anything: the state, then the parent.
            fields = (program / "stat").read_text(errors="replace").rpartition(") ")[2].split()
        except OSError:
            continue
        if fields[0] != "Z":
            parents.setdefault(int(fields[1]), []).append(program)
    found = []
    waiting = [pid]
    while waiting:
        for program in parents.get(waiting.pop(), []):
            waiting.append(int(program.name))
            try:
                line = (program / "cmdline").read_bytes()
            except OSError:
                continue
            found.append(line.replace(b"\0", b" ").decode(errors="replace").strip())
    return found


class OtherDesktop:
    def __init__(self, name: str, folder: Path, answers: Path) -> None:
        self.session = SESSIONS[name]
        self.report = scenarios.Report()
        self.host = scenarios.Host(answers)
        self.log = folder / "arcana.log"

    def play(self) -> None:
        arcana = None
        try:
            variables = scenarios.wait_until(lambda: variables_of(self.session))
            if variables is None:
                raise scenarios.ScenarioError(f"aucun programme de la session {self.session.desktop}")
            names = (self.session.screen, "XDG_SESSION_TYPE", "XDG_CURRENT_DESKTOP")
            facts = [f"{name}={variables.get(name, '')}" for name in names]
            facts.append(f"XAUTHORITY {'présente' if variables.get('XAUTHORITY') else 'absente'}")
            scenarios.say("INFO", " ; ".join(facts))
            # The panels and the wallpaper come after the first programs.
            time.sleep(scenarios.SETTLE * 2)
            # GNOME opens on its overview, which would keep the keyboard.
            self.host.keys("Escape")
            with self.log.open("w") as log:
                arcana = subprocess.Popen(
                    [COMMAND], env=variables, stdin=subprocess.DEVNULL, stdout=log, stderr=log
                )
            time.sleep(scenarios.SETTLE * 2)
            self.use(arcana, variables)
        except scenarios.ScenarioError as reason:
            self.report.check(False, str(reason))
        finally:
            if arcana and arcana.poll() is None:
                arcana.kill()
                arcana.wait()
        self.note_messages()
        scenarios.say(
            "JUDGE",
            "Arcana est au premier plan, lisible en clair puis en sombre ; chaque catégorie est choisie à "
            "son tour ; la fenêtre de l'outil pour la date est là ; sur Xfce, la barre de titre a une icône",
        )
        # Nothing here asks for a password.
        scenarios.say("WINDOWS", "0-0")
        scenarios.say("RESULT", self.report.result())

    def note_messages(self) -> None:
        """What Qt says about the files of Arcana is an error. The rest is only shown."""
        text = self.log.read_text(encoding="utf-8", errors="replace") if self.log.exists() else ""
        lines = [line for line in text.splitlines() if line]
        for line in lines[:5]:
            scenarios.say("INFO", f"Arcana a écrit : {line[:300]}")
        ours = " ".join(line for line in lines if ".qml" in line)
        self.report.check(not ours, f"erreur dans la fenêtre d'Arcana : {ours[:300]}")

    def use(self, arcana: subprocess.Popen[bytes], variables: dict[str, str]) -> None:
        """The categories, a tool, the dark mode, with the keys of the host only."""
        if arcana.poll() is not None:
            self.host.shot("no-window")
            raise scenarios.ScenarioError(f"Arcana s'est arrêté tout de suite, code {arcana.returncode}")
        self.host.shot("open")
        language = variables.get("LANGUAGE") or variables.get("LANG") or "en"
        translations = load_translations(scenarios.LOCALES, language.split(":"))
        desktops, settings = current_desktops(variables), settings_file(variables)
        center = ControlCenter(load_catalog(), translations, desktops, settings)
        for number, category in enumerate(center.categories()):
            self.host.keys("Down" if number else "Down Left")
            self.host.shot(category.id)

        entry = next(entry for entry in load_catalog().entries if entry.id == ENTRY)
        tool = choose(entry, desktops, preferred_tools(settings).get(ENTRY))
        if tool is None:
            raise scenarios.ScenarioError(f"{ENTRY} : aucun outil installé dans la VM")
        words = f"{translations.gettext(entry.name)} {translations.gettext(entry.keywords)}"
        self.host.keys("Escape")
        self.host.type(self.word_for(center, words))
        self.host.keys("Return")
        self.close(arcana, tool)

        if not self.report.check(arcana.poll() is None, "Arcana s'est fermé avec l'outil"):
            return
        said = subprocess.run(self.session.dark, env=variables, capture_output=True, text=True, check=False)
        self.report.check(said.returncode == 0, f"le mode sombre a été refusé : {said.stderr.strip()[:300]}")
        time.sleep(scenarios.SETTLE)
        self.host.shot("dark")
        self.host.keys("AltF4")
        ended = scenarios.wait_until(lambda: arcana.poll() is not None, 15) is not None
        self.report.check(ended, "Alt+F4 ne ferme pas Arcana")
        self.report.check(not arcana.returncode, f"Arcana s'est fermé avec le code {arcana.returncode}")

    @staticmethod
    def word_for(center: ControlCenter, words: str) -> str:
        """A word that finds the entry first, and that every keyboard types."""
        for word in simplify(words).replace(";", " ").split():
            if NEUTRAL.issuperset(word) and center.search(word)[0].id == ENTRY:
                return word
        raise scenarios.ScenarioError(f"aucun mot ne trouve {ENTRY} sur tous les claviers")

    def close(self, arcana: subprocess.Popen[bytes], tool: Alternative) -> None:
        """The tool must run, and go on for a while. Then Alt+F4."""

        def runs() -> bool:
            return any(tool.command[0] in command for command in commands_under(arcana.pid))

        started = scenarios.wait_until(runs, 30) is not None
        # A tool that cannot open its window ends at once.
        time.sleep(scenarios.SETTLE * 2)
        self.host.shot(ENTRY)
        # The first ones say enough: a tool can start many small programs.
        commands = " ; ".join(commands_under(arcana.pid)[:2]) or "aucun"
        scenarios.say("INFO", f"programmes lancés par Arcana : {commands[:300]}")
        if self.report.check(started and runs(), f"{tool.tool} ne tourne pas après Entrée"):
            self.host.keys("AltF4")
            closed = scenarios.wait_until(lambda: not runs(), 30) is not None
            self.report.check(closed, f"{tool.tool} ne se ferme pas avec Alt+F4")


def main(arguments: Sequence[str]) -> int:
    if len(arguments) != 4 or arguments[0] != "run" or arguments[1] not in SESSIONS:
        print(__doc__, file=sys.stderr)
        return 2
    _, name, folder, answers = arguments
    OtherDesktop(name, Path(folder), Path(answers)).play()
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
