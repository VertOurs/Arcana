#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-or-later
"""The scenarios "fresh" and "double-click" of the acceptance test: Arcana on a new Mageia.

Usage: fresh.py run SCENARIO FOLDER ACK_FOLDER

Started like scenarios.py, before anything else is installed than Arcana and what dnf brings with it.
Emporium, which a new Mageia does not have, is hidden by vm-acceptance-guest.sh for both.

* fresh: every entry of the catalog, opened for the first time. Then what a user does without Emporium:
  install a package, update the system, look at the sources, install a missing tool.
* double-click: Arcana removed, then its RPM installed with the window that a file manager opens.
"""

from __future__ import annotations

import gettext
import shlex
import subprocess
import sys
import time
from collections.abc import Callable, Sequence
from pathlib import Path
from typing import TYPE_CHECKING

from arcana.core.selection import exists, suggest

if TYPE_CHECKING:
    from scripts.acceptance import scenarios
    from scripts.acceptance.scenarios import Opened, Probe, Window, output, say, wait_until
else:
    # Next to this file, wherever it is started from.
    import scenarios
    from scenarios import Opened, Probe, Window, output, say, wait_until

# What is still missing on a new Mageia with Plasma, once dnf has installed Arcana: its RPM recommends no
# tool for a scanner (docs/adr/0012-tools-that-come-with-arcana.md).
MISSING = ["scanner"]
# A package that is there, for the search of rpmdrake: letters only, the host types them.
KNOWN_PACKAGE = "filelight"
# The services that the recommended packages bring, and the ones of printing.
UNITS = (
    *("avahi-daemon.service", "avahi-daemon.socket"),
    *("cups.service", "cups.socket", "cups.path", "cups-browsed.service"),
)

# All the keys below were tried with the real tools in a container of Mageia 10, on 2026-12-31.
# rpmdrake: its search field.
SEARCH = "CtrlF"
# Plasma: from the page of the date to its tab for the time zone.
TIME_ZONE = "Tab Tab Tab Right"
# Mageia Update asks if it may use the network: "Yes" has the keyboard, "No" comes after.
YES = "Return"
NO = "Tab Space"
# The list of the mirrors: "Cancel", then "Ok". The nearest mirror is already chosen.
CHOOSE_MIRROR = "Tab Tab Space"
# dnfdragora: the list has the keyboard first, then come "Offline", "Ok" and "Cancel" (2.99.7 with Qt).
# One "Tab" more is "Cancel": a mistake would install nothing.
ACCEPT = "Tab Tab Space"
# gurpmi writes this once its last question is accepted. "Return" is safe until then: it is never the
# button that stops the installation.
ACCEPTED = "=> ok"


def translated(domain: str, text: str) -> str:
    """A text as a tool shows it, in the language of the session."""
    languages = [scenarios.user_language()]
    return gettext.translation(domain, "/usr/share/locale", languages, fallback=True).gettext(text)


class Fresh(scenarios.Scenarios):
    def by_name(self) -> dict[str, Callable[[], None]]:
        return {
            "fresh": self.fresh,
            "double-click": self.double_click,
        }

    def titled(self, known: list[Window], title: str) -> Window | None:
        """The front window with this title, among those that opened since."""
        self.passwords.answer("type")
        found = [window for window in self.desktop.new(known) if title in window.caption]
        return found[-1] if found else None

    # A new system

    def fresh(self) -> None:
        self.show_services()
        self.check_missing()
        probe = self.open_probe()
        self.check_network()
        self.refuse_the_sources(probe)
        more: dict[str, Callable[[Opened], None]] = {
            "install-software": self.search_in_rpmdrake,
            "updates": self.accept_the_sources,
            "date-time": self.show_the_time_zone,
            "printers": lambda _: self.show_printing(probe),
            "logs": self.show_what_the_user_reads,
        }
        proved = [
            self.opening(item.id)
            for item in self.center.search("")
            if item.id not in MISSING and self.try_tool(probe, item.id, more.get(item.id))
        ]
        # At the end only: a scenario that was stopped proves nothing.
        self.proved.write_text("\n".join(proved), encoding="utf-8")
        self.report.judge(
            f"sur chaque capture, la page n'est ni vide ni en erreur ; rpmdrake-search montre "
            f"{KNOWN_PACKAGE}, updates-list les mises à jour (ou qu'il n'y en a pas), date-time-zone la "
            "carte du monde, et logs des lignes de journal"
        )
        (entry_id,) = MISSING
        self.install_with_dnfdragora(probe, entry_id, accept=False)
        self.install_while_rpmdrake_is_open(probe, entry_id)

    def check_missing(self) -> None:
        """Emporium is not there, and the other tools are those that the RPM recommends."""
        tool = self.tool("install-software")
        self.report.check(
            tool is not None and tool.command == ("drakrpm",),
            f"sans Emporium, « Installer » n'ouvre pas rpmdrake mais {tool.tool if tool else 'rien'}",
        )
        missing = self.missing()
        say("INFO", f"pas installés après « dnf install » : {self.names(missing)}")
        self.report.check(missing == MISSING, f"outils absents {missing} au lieu de {MISSING}")

    def missing(self) -> list[str]:
        return [item.id for item in self.center.search("") if self.tool(item.id) is None]

    def names(self, entry_ids: Sequence[str]) -> str:
        """Entries of the window, with the tool that would be installed for each."""
        tools = [suggest(self.entry(entry_id), self.desktops) for entry_id in entry_ids]
        items = {item.id: item.name for item in self.center.search("")}
        return ", ".join(
            f"{items[entry_id]} ({tool.package})" for entry_id, tool in zip(entry_ids, tools, strict=True)
        )

    def show_services(self) -> None:
        """What the installation of Arcana switched on: written by vm-acceptance-guest.sh around it."""
        before, after = (
            self.folder.with_name(f"services-{when}.txt").read_text(encoding="utf-8").splitlines()
            for when in ("before", "after")
        )
        for unit in UNITS:
            states = [
                next((line.removeprefix(f"{unit} ") for line in lines if line.startswith(f"{unit} ")), "?")
                for lines in (before, after)
            ]
            say("INFO", f"service {unit} : avant Arcana {states[0]} ; après {states[1]}")
        ports = [
            sorted({line.removeprefix("port ") for line in lines if line.startswith("port ")})
            for lines in (before, after)
        ]
        say("INFO", f"ports ouverts avant Arcana : {', '.join(ports[0]) or 'aucun'}")
        opened = [port for port in ports[1] if port not in ports[0]]
        say("INFO", f"ports ouverts en plus après : {', '.join(opened) or 'aucun'}")

    # What is looked at in the window of a tool, before it is closed

    def search_in_rpmdrake(self, opened: Opened) -> None:
        self.front(opened.windows[-1])
        self.host.keys(SEARCH)
        self.host.type(KNOWN_PACKAGE)
        self.host.keys("Return")
        time.sleep(scenarios.SETTLE)
        self.host.shot("rpmdrake-search")

    def show_the_time_zone(self, opened: Opened) -> None:
        tool = self.tool("date-time")
        if not self.report.check(
            tool is not None and tool.command[0] == "systemsettings",
            "« Date et heure » n'ouvre pas la page de Plasma",
        ):
            return
        self.front(opened.windows[-1])
        self.host.keys(TIME_ZONE)
        # The map is drawn a little later.
        time.sleep(scenarios.SETTLE)
        self.host.shot("date-time-zone")

    def show_printing(self, probe: Probe) -> None:
        states = [f"{unit} {output('systemctl', 'is-active', unit)}" for unit in UNITS if "cups" in unit]
        say("INFO", f"page « Imprimantes », service d'impression : {', '.join(states)}")
        entry = self.entry("printers")
        expected = "" if exists(entry.advice_without) else self.translations.gettext(entry.advice)
        said = probe.look()["message"]
        self.report.check(said == expected, f"« Imprimantes » : conseil d'Arcana « {said} »")

    @staticmethod
    def show_what_the_user_reads(_opened: Opened) -> None:
        count = ("journalctl", "--boot", "--quiet", "--output=cat", "--no-pager")
        read, written = (
            len(subprocess.run(command, capture_output=True, check=False).stdout.splitlines())
            for command in (count, ("sudo", "-n", *count))
        )
        say(
            "INFO",
            f"journaux : {read} lignes lisibles par l'utilisateur sur {written} depuis le démarrage ; ses "
            f"groupes : {output('id', '--name', '--groups')}",
        )

    # The updates: Mageia Update asks for the sources first

    def question(self, known: list[Window]) -> Window | None:
        return self.titled(known, translated("rpmdrake", "Mirror choice"))

    def refuse_the_sources(self, probe: Probe) -> None:
        """No to the question about the network: Arcana only reminds that nothing was opened."""
        opened = self.open_tool(probe, "updates")
        question = self.question(opened.known)
        self.host.shot("updates-question")
        if question is None:
            say("INFO", "Mageia Update n'a rien demandé : ce système a déjà des sources de mise à jour")
        else:
            self.front(question)
            self.host.keys(NO)
            title = translated("rpmdrake", "How to choose manually your mirror")
            explained = wait_until(lambda: self.titled(opened.known, title))
            self.host.shot("updates-refused")
            self.report.check(explained is not None, "« Non » : Mageia Update n'explique rien")
            if explained:
                self.front(explained)
                self.host.keys("Return")
                wait_until(lambda: len(probe.look()["ended"]) > opened.ended_before)
        self.close_tool(opened.known, lambda: len(probe.look()["ended"]) > opened.ended_before)
        if question is None:
            return
        said = wait_until(lambda: self.said(probe), 5)
        state = probe.look()
        statuses = [status for _, status in state["ended"][opened.ended_before :]]
        say("INFO", f"Mageia Update refusé : code de sortie {statuses}, Arcana dit « {said} »")
        self.report.check(statuses == [255], f"Mageia Update refusé : code {statuses} au lieu de 255")
        self.report.check(not state["message"], f"Mageia Update refusé : erreur « {state['message']} »")
        # The reminder goes away by itself: it is not about the next tool.
        wait_until(lambda: not self.said(probe))

    def accept_the_sources(self, opened: Opened) -> None:
        """Yes, then the nearest mirror, as a new user does: up to the list of the updates."""
        question = self.question(opened.known)
        if question:
            self.front(question)
            self.host.keys(YES)

            def list_of_mirrors() -> Window | None:
                # Another window with the same title.
                found = self.question(opened.known)
                return found if found and found.id != question.id else None

            # Without a network, the tool may just end.
            wait_until(lambda: list_of_mirrors() or not self.desktop.new(opened.known))
            mirrors = list_of_mirrors()
            self.host.shot("updates-mirrors")
            if mirrors is None:
                self.not_verified("la liste des miroirs n'est pas venue", opened)
                return
            self.front(mirrors)
            self.host.keys(CHOOSE_MIRROR)
        ready = self.is_ready(opened)
        self.host.shot("updates-list")
        if not ready:
            self.not_verified("le miroir n'a pas donné ses listes", opened)

    def is_ready(self, opened: Opened) -> bool:
        """Mageia Update has read the lists: nothing but its main window, for a while."""
        since = time.monotonic()
        deadline = since + scenarios.DOWNLOAD
        error = translated("rpmdrake", "Error")
        while time.monotonic() < deadline:
            windows = self.desktop.new(opened.known)
            if any(window.caption == error for window in windows):
                return False
            if len(windows) != 1:
                since = time.monotonic()
            elif time.monotonic() - since > scenarios.SETTLE * 3:
                return True
            time.sleep(0.3)
        return False

    def not_verified(self, reason: str, opened: Opened) -> None:
        """The network did not answer: nothing is wrong with Arcana, and nothing is proved."""
        windows = ", ".join(map(str, self.desktop.new(opened.known))) or "aucune"
        self.report.judge(f"PAS VÉRIFIÉ, {reason} (réseau ?). Fenêtres : {windows}")

    # A missing tool

    def install_with_dnfdragora(self, probe: Probe, entry_id: str, accept: bool) -> None:
        name = "accepted" if accept else "cancelled"
        wanted = self.press_install(probe, entry_id)
        title = translated("dnfdragora", "Transaction result")

        def question() -> Window | None:
            # Its main window has the same title as long as the question is open. The front one is the last.
            return self.titled(wanted.known, title)

        # It reads the repositories first.
        wait_until(lambda: question() or self.has_ended(probe, wanted), scenarios.DOWNLOAD)
        # The main window takes the title a little before the question opens.
        time.sleep(scenarios.SETTLE)
        asked = question()
        self.host.shot(f"dnfdragora-{name}-question")
        windows = ", ".join(map(str, self.desktop.new(wanted.known))) or "aucune"
        answered = self.report.check(asked is not None, f"dnfdragora n'a rien demandé, fenêtres : {windows}")
        if asked:
            self.front(asked)
            self.host.keys(ACCEPT if accept else "Escape")
            answered = self.report.check(
                wait_until(lambda: question() is None, 15) is not None,
                "la question de dnfdragora reste ouverte",
            )
        self.finish_install(probe, wanted, answered, accept)

    def install_while_rpmdrake_is_open(self, probe: Probe, entry_id: str) -> None:
        """Two installers at once: nothing waits without a word."""
        rpmdrake = self.open_tool(probe, "install-software")
        self.report.check(bool(rpmdrake.windows), "rpmdrake ne s'est pas ouvert une seconde fois")
        self.install_with_dnfdragora(probe, entry_id, accept=True)
        self.report.check(bool(self.desktop.new(rpmdrake.known)), "rpmdrake s'est fermé pendant ce temps")
        closed = self.close_tool(rpmdrake.known, lambda: ("drakrpm", 0) in self.closed_since(probe, rpmdrake))
        self.report.check(closed, "rpmdrake ne se ferme pas bien après l'installation par dnfdragora")

    @staticmethod
    def closed_since(probe: Probe, opened: Opened) -> list[tuple[str, int]]:
        return [(command, status) for command, status in probe.look()["ended"][opened.ended_before :]]

    # The RPM opened from a file manager

    def double_click(self) -> None:
        packages = list(self.folder.parent.glob("rpmbuild/RPMS/noarch/arcana-*.rpm"))
        if len(packages) != 1:
            raise scenarios.ScenarioError(f"le RPM d'Arcana n'est pas là : {packages}")
        sources = output("urpmq", "--list-media", "active")
        if not sources:
            self.report.judge(
                "PAS VÉRIFIÉ : urpmi n'a aucune source, gurpmi n'aurait rien pu installer. Le scénario "
                "« fresh », joué juste avant, en ajoute"
            )
            return
        said = output("sudo", "-n", "dnf", "-y", "remove", "arcana")
        if not self.report.check(
            not self.has_package("arcana"), f"dnf n'a pas retiré Arcana : {said[-300:]}"
        ):
            return
        status = self.open_package(packages[0])
        self.report.check(status == 0, f"gurpmi s'est terminé avec le code {status}")
        if not self.report.check(self.has_package("arcana"), "gurpmi n'a pas installé Arcana"):
            return
        differences = output("rpm", "--verify", "arcana")
        self.report.check(not differences, f"rpm -V arcana : {differences[:300]}")
        window = self.start_installed()
        self.front(window)
        self.host.shot("arcana-after-double-click")
        self.close_arcana(window)
        missing = self.missing()
        say("INFO", f"pas installés après un double-clic sur le RPM : {self.names(missing) or 'aucun'}")

    def open_package(self, package: Path) -> int | None:
        """What a double-click on an RPM starts, with "Return" at each of its questions."""
        known = self.desktop.windows()
        log = self.folder / "gurpmi.log"
        # On a terminal, gurpmi writes what it does at once, and not at its end: script(1) gives it one.
        gurpmi = subprocess.Popen(
            [
                *("script", "--quiet", "--flush", "--return"),
                *("--command", shlex.join(["gurpmi", str(package)]), str(log)),
            ],
            stdin=subprocess.DEVNULL,
            stdout=subprocess.DEVNULL,
        )

        def is_over() -> bool:
            return gurpmi.poll() is not None

        # The question about the file, a package to choose, then the list of the packages.
        for number in range(1, 8):
            windows = self.settle(known, "type", is_over)
            if not windows or is_over() or ACCEPTED in log.read_text(encoding="utf-8", errors="replace"):
                break
            self.host.shot(f"gurpmi-{number}")
            self.front(windows[-1])
            self.host.keys("Return")
        if not wait_until(is_over, scenarios.DOWNLOAD):
            self.host.shot("gurpmi-stays")
            self.close_tool(known, is_over)
        return gurpmi.poll()


def main(arguments: Sequence[str]) -> int:
    if len(arguments) != 4 or arguments[0] != "run":
        print(__doc__, file=sys.stderr)
        return 2
    scenarios.play(Fresh, arguments)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
