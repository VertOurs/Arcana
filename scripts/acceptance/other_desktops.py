#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-or-later
"""The scenarios "gnome" and "xfce" of the acceptance test: Arcana in the session of another desktop.

Usage: other_desktops.py run SCENARIO FOLDER ACK_FOLDER

Started like scenarios.py, once vm-acceptance-guest.sh has opened the session. KWin is not there to list
the windows: the keys and the pictures of the host do the work, and the checks look at the programs that
run. Then the same window opens again with something that reads it from the inside (window_probe.py), to
measure its colours: in an account that never opened Plasma, and in one that did.
"""

from __future__ import annotations

import os
import subprocess
import sys
import time
from collections.abc import Iterator, Mapping, Sequence
from dataclasses import dataclass
from functools import partial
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
    from scripts.acceptance.measure import is_dark, measure_window
else:
    # Next to this file, wherever it is started from.
    import scenarios
    from measure import is_dark, measure_window

# Another command in the tests.
COMMAND = os.environ.get("ARCANA_VM_COMMAND", scenarios.COMMAND)
ENTRY = "date-time"
# The letters that are at the same place on a French keyboard and on a US one: the keyboard of the new
# session may not be the one of Plasma.
NEUTRAL = frozenset("bcdefghijklnoprstuvxy")
# The colour schemes of KDE. Plasma copies one of them in the settings of the account.
SCHEMES = Path("/usr/share/color-schemes")
# The accounts to measure: the scheme that Plasma left there, if any, and the first mode of the desktop.
# The mode changes while Arcana is open, so each account is seen in both.
ACCOUNTS = (("", False), ("BreezeLight", True), ("BreezeDark", False))


@dataclass(frozen=True)
class Session:
    """What tells a session, and what makes it light or dark."""

    # Its name in XDG_CURRENT_DESKTOP, and the variable that names its screen.
    desktop: str
    screen: str
    light: tuple[str, ...]
    dark: tuple[str, ...]


MODE = ("gsettings", "set", "org.gnome.desktop.interface", "color-scheme")
THEME = ("xfconf-query", "--channel", "xsettings", "--property", "/Net/ThemeName", "--create")
STYLE = (*THEME, "--type", "string", "--set")
SESSIONS = {
    "gnome": Session("GNOME", "WAYLAND_DISPLAY", (*MODE, "default"), (*MODE, "prefer-dark")),
    "xfce": Session("XFCE", "DISPLAY", (*STYLE, "Adwaita"), (*STYLE, "Adwaita-dark")),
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


def account(folder: Path, variables: Mapping[str, str], scheme: str) -> dict[str, str]:
    """The variables of the session, for the same account with the colours that Plasma leaves there.

    The settings of the account do not change: the copy leads to them, except for the file of the
    colours. Without a scheme, the account never opened Plasma: no such file.
    """
    settings = Path(variables.get("XDG_CONFIG_HOME") or Path(variables["HOME"], ".config"))
    copy = folder / f"settings-{scheme or 'new'}"
    copy.mkdir()
    for item in settings.iterdir() if settings.is_dir() else ():
        if item.name != "kdeglobals":
            (copy / item.name).symlink_to(item)
    if scheme:
        file = SCHEMES / f"{scheme}.colors"
        if not file.is_file():
            raise scenarios.ScenarioError(f"{file} n'existe pas : le paquet breeze-common est absent")
        text = file.read_text(encoding="utf-8")
        colors = text[text.index("[Colors:") :].partition("[General]")[0]
        (copy / "kdeglobals").write_text(f"[General]\nColorScheme={scheme}\n\n{colors}", encoding="utf-8")
    return dict(variables) | {"XDG_CONFIG_HOME": str(copy)}


class OtherDesktop:
    def __init__(self, name: str, folder: Path, answers: Path) -> None:
        self.session = SESSIONS[name]
        self.report = scenarios.Report()
        self.host = scenarios.Host(answers)
        self.folder = folder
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
            for scheme, dark in ACCOUNTS:
                self.measure(variables, scheme, dark)
        except scenarios.ScenarioError as reason:
            self.report.check(False, str(reason))
        finally:
            if arcana and arcana.poll() is None:
                arcana.kill()
                arcana.wait()
        self.note_messages()
        self.report.judge(
            "Arcana est au premier plan ; la fenêtre de l'outil pour la date est là ; les icônes se voient ; "
            "sur Xfce, la barre de titre a une icône"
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
        self.set_mode(variables, dark=True)
        time.sleep(scenarios.SETTLE)
        self.host.shot("dark")
        self.host.keys("AltF4")
        ended = scenarios.wait_until(lambda: arcana.poll() is not None, 15) is not None
        self.report.check(ended, "Alt+F4 ne ferme pas Arcana")
        self.report.check(not arcana.returncode, f"Arcana s'est fermé avec le code {arcana.returncode}")

    def set_mode(self, variables: Mapping[str, str], dark: bool) -> None:
        """Ask the desktop for its light or its dark mode."""
        command = self.session.dark if dark else self.session.light
        said = subprocess.run(command, env=variables, capture_output=True, text=True, check=False)
        name = "sombre" if dark else "clair"
        self.report.check(said.returncode == 0, f"le mode {name} a été refusé : {said.stderr.strip()[:300]}")

    def measure(self, variables: Mapping[str, str], scheme: str, dark: bool) -> None:
        """The background and the texts of each category, in one mode, then after a change to the other."""
        name = f"compte où Plasma a laissé {scheme}" if scheme else "compte sans Plasma"
        self.set_mode(variables, dark)
        time.sleep(scenarios.SETTLE)
        language = (variables.get("LANGUAGE") or variables.get("LANG") or "en").split(":")[0]
        probe = scenarios.Probe(self.folder, language, account(self.folder, variables, scheme))
        try:
            for mode in (dark, not dark):
                if mode is not dark:
                    self.set_mode(variables, mode)
                    # When it never comes, the measure says so.
                    scenarios.wait_until(partial(self.has_mode, probe, mode), 30)
                measure = measure_window(probe.press, mode)
                when = f"{name}, {'sombre' if mode else 'clair'}"
                scenarios.say("INFO", f"mesuré, {when} : {measure}")
                problems = " ; ".join(measure.problems)[: scenarios.LONGEST]
                self.report.check(not problems, f"{when} : {problems}")
            # The host refuses a capital letter in the name of a picture.
            self.host.shot(f"measured-{scheme.lower() or 'new'}")
        finally:
            probe.quit()

    @staticmethod
    def has_mode(probe: scenarios.Probe, dark: bool) -> bool:
        return is_dark(probe.press("measure")) is dark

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
