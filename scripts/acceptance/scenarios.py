#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-or-later
"""The scenarios of the acceptance test, played inside the Mageia 10 VM, in the Plasma session.

Usage: scenarios.py run SCENARIO FOLDER ACK_FOLDER
       scenarios.py missing-packages
       scenarios.py packages ENTRY...

Started by vm-acceptance-guest.sh, next to the installed RPM: it imports the installed ``arcana``.
It only opens tools and closes them: it changes nothing in them, except that "install-button"
installs a package with Emporium. The scenarios of a new Mageia are in fresh.py.

What it needs from the computer that hosts the VM (a picture, the password, real keys) is asked with
a line "vm: VERB: ..." on the standard output, and the answer comes as a file in ACK_FOLDER. The
verbs are described in vm-acceptance.sh, which reads these lines. The other lines "vm: ..." end up
in the report, which is in French.
"""

from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import sys
import time
import tomllib
from collections.abc import Callable, Iterable, Mapping, Sequence
from dataclasses import dataclass, field
from pathlib import Path
from typing import IO, TYPE_CHECKING, Any

from arcana import __version__
from arcana.core import selection
from arcana.core.catalog import Alternative, Entry, load_catalog
from arcana.core.control_center import ControlCenter, Item
from arcana.core.i18n import load_translations, locale_directory
from arcana.core.search import simplify
from arcana.core.selection import (
    choose,
    current_desktops,
    installation,
    is_installed,
    is_shown,
    offered,
    suggest,
)
from arcana.core.settings import preferred_tools, settings_file

if TYPE_CHECKING:
    from scripts.acceptance.measure import Measure, measure_window
    from scripts.acceptance.screen_reader import ScreenReader, change, settings, turn_on
else:
    # Next to this file, wherever it is started from.
    from measure import Measure, measure_window
    from screen_reader import ScreenReader, change, settings, turn_on

ROOT = Path(__file__).resolve().parents[2]
PROBE = ROOT / "tests" / "ui" / "window_probe.py"
TABLE = Path(__file__).with_name("windows.toml")
# Class of the window of Arcana, and name of its desktop file.
ARCANA = "io.github.vertours.Arcana"
# The same name as in vm-acceptance-guest.sh, which stops it.
ARCANA_UNIT = "arcana-vm-acceptance-app"
COMMAND = "/usr/bin/arcana"
BUS_INTERFACE = f"{ARCANA}.Acceptance"
# drakx-net-text 2.65 gives the same name to two actions, and polkitd keeps the wrong one
# (docs/INVENTORY.md, "Facts to keep in mind").
FIREWALL_ACTION = "org.mageia.drakfirewall.pkexec.run"
FIREWALL_PROGRAM = "/usr/libexec/drakfirewall"

# The scenario "other-tool": an entry that has two tools on a new Mageia with Plasma, and the one
# that is not the default tool. drakclock asks for no password.
OTHER_ENTRY = "date-time"
OTHER_TOOL = "drakclock"

# The word that the scenario "screen-reader" types: it finds OTHER_ENTRY first.
SPOKEN_SEARCH = "date"
# How much one line of the protocol may hold, with some room left.
LONGEST = 1800

# The icon of an entry whose tool asks for a password (Padlock.qml).
PADLOCK = "changes-prevent-symbolic"

DNFDRAGORA = "org.mageia.dnfdragora"
# The keys that press the button "Install" of a page of Emporium. "Escape" closes the message that it may
# show first (Emporium 1.0.0, tried with real keys in a container on 2026-12-31).
EMPORIUM_INSTALL = "Escape Tab Tab Tab Tab Tab Tab Tab Tab Space"

# Where the translations of the installed package are. Another place in the tests.
LOCALES = Path(os.environ.get("ARCANA_VM_LOCALES") or locale_directory())

# Where Arcana looks for the files that a tool needs. Another place in the tests.
selection.ROOT = Path(os.environ.get("ARCANA_TEST_ROOT", "/"))

# How long a tool may take to open or to close, in seconds.
PATIENCE = float(os.environ.get("ARCANA_VM_PATIENCE", "90"))
# A window is there for good when nothing changed for this time: some tools show another one first.
SETTLE = float(os.environ.get("ARCANA_VM_SETTLE", "3"))
# The same when the cause of a missing window is already known: a longer wait would prove nothing more.
SHORT = PATIENCE / 6
# How long dnfdragora may take to read the repositories, or to download and install, in seconds.
DOWNLOAD = PATIENCE * 6
# How long Emporium may take to show a page: nothing tells from outside that it is there.
PAGE = SETTLE * 10
# The host answers after a picture or a password: it reads the requests once a second.
HOST_PATIENCE = 600.0

LIST = """
const windows = workspace.stackingOrder
    .filter(window => window.normalWindow || window.dialog)
    .map(window => ({id: String(window.internalId), name: String(window.resourceClass),
        caption: String(window.caption), active: window.active, pid: window.pid}));
callDBus("%s", "/", "%s", "%s", JSON.stringify(windows));
"""
CLOSE = """
const ids = %s;
workspace.stackingOrder.filter(window => ids.includes(String(window.internalId)))
    .forEach(window => window.closeWindow());
"""
ACTIVATE = """
workspace.activeWindow = workspace.stackingOrder.find(window => String(window.internalId) === "%s");
"""


class ScenarioError(Exception):
    """The scenario cannot go on. The text, in French, goes to the report."""


def say(verb: str, text: str) -> None:
    """One line for the host. A text that comes from a tool never makes two lines."""
    print(f"vm: {verb}: {' '.join(text.split())}", flush=True)


def wait_until[T](ask: Callable[[], T | None], patience: float = PATIENCE) -> T | None:
    """Ask again until the answer is true. None when it never is."""
    deadline = time.monotonic() + patience
    while not (answer := ask()):
        if time.monotonic() > deadline:
            return None
        time.sleep(0.1)
    return answer


def output(*command: str) -> str:
    """What a command says, on one line."""
    result = subprocess.run(command, capture_output=True, text=True, check=False)
    return " ".join((result.stdout + result.stderr).split())


def is_running(pid: int) -> bool:
    """Tell whether a program still runs. One that nobody waited for (state Z) is over."""
    try:
        status = Path(f"/proc/{pid}/stat").read_text(encoding="utf-8", errors="replace")
    except OSError:
        return False
    return status.rpartition(") ")[2][:1] != "Z"


@dataclass
class Report:
    """What the scenario proves, and what it only shows."""

    checks: int = 0
    failures: list[str] = field(default_factory=list)
    # What a person must look at on the pictures. Never a check that passed.
    to_judge: int = 0

    def check(self, passed: bool, text: str) -> bool:
        """Note a check. The text says what went wrong."""
        self.checks += 1
        if not passed:
            self.failures.append(text)
        say("ok" if passed else "MISMATCH", text if not passed else f"vérifié ({self.checks})")
        return passed

    def judge(self, text: str) -> None:
        """Note what nothing here can measure."""
        self.to_judge += 1
        say("JUDGE", text)

    def result(self) -> str:
        if not self.failures:
            left = f", et {self.to_judge} à juger à l'œil, non comptée(s)" if self.to_judge else ""
            return f"PASS ({self.checks} vérifications mesurées{left})"
        return f"{len(self.failures)} échec(s) sur {self.checks} vérifications : " + " ; ".join(self.failures)


class Host:
    """The computer that hosts the VM: it sees the screen and has the keyboard."""

    def __init__(self, answers: Path) -> None:
        self.answers = answers
        self.requests = 0

    def ask(self, verb: str, argument: str) -> str:
        self.requests += 1
        say(verb, argument)
        file = self.answers / str(self.requests)
        if not wait_until(file.exists, HOST_PATIENCE):
            raise ScenarioError(f"l'ordinateur hôte n'a pas répondu à la demande {verb} {argument}")
        return file.read_text(encoding="utf-8").strip()

    def shot(self, name: str) -> None:
        self.ask("SHOT", name)

    def keys(self, names: str) -> None:
        if self.ask("KEYS", names) != "ok":
            raise ScenarioError(f"les touches {names} n'ont pas pu être envoyées")

    def type(self, letters: str) -> None:
        if self.ask("TYPE", letters) != "ok":
            raise ScenarioError(f"les lettres « {letters} » n'ont pas pu être tapées")


@dataclass(frozen=True)
class Window:
    id: str
    name: str
    caption: str
    active: bool
    pid: int

    @property
    def is_password(self) -> bool:
        """Tell whether polkit asks for the password in this window."""
        try:
            program = Path(f"/proc/{self.pid}/comm").read_text(encoding="utf-8")
        except OSError:
            program = ""
        return "polkit" in f"{self.name} {program}".lower()

    def __str__(self) -> str:
        return f"« {self.caption} » ({self.name})"


class Desktop:
    """The windows of the session, as KWin knows them.

    KWin has no command that lists the windows: a small script of KWin sends the list on the session
    bus, to nobody, and "busctl monitor" reads it there.
    """

    def __init__(self, folder: Path) -> None:
        self.folder = folder
        self.scripts = 0
        self.log = folder / "kwin.jsonl"
        match = f"--match=type='method_call',interface='{BUS_INTERFACE}'"
        with self.log.open("w") as log:
            self.monitor = subprocess.Popen(
                ["busctl", "--user", "monitor", "--json=short", match], stdout=log, stderr=subprocess.DEVNULL
            )
        self.windows()

    def stop(self) -> None:
        self.monitor.terminate()
        self.monitor.wait()

    @staticmethod
    def call(path: str, method: str, *arguments: str) -> str:
        target = ["org.kde.KWin", path, *method.rsplit(".", 1)]
        signature = ["s" * len(arguments), *arguments] if arguments else []
        return output("busctl", "--user", "call", *target, *signature)

    def run_script(self, text: str) -> None:
        self.scripts += 1
        name = f"arcana-acceptance-{os.getpid()}-{self.scripts}"
        file = self.folder / "kwin-script.js"
        file.write_text(text, encoding="utf-8")
        # The answer is "i 3": the number of the script.
        loaded = self.call("/Scripting", "org.kde.kwin.Scripting.loadScript", str(file), name)
        if not re.fullmatch(r"i \d+", loaded):
            raise ScenarioError(f"KWin a refusé un script : {loaded}")
        self.call(f"/Scripting/Script{loaded[2:]}", "org.kde.kwin.Script.run")
        self.call("/Scripting", "org.kde.kwin.Scripting.unloadScript", name)

    def answer(self) -> tuple[list[Window]] | None:
        """Ask KWin once. None when the answer did not come: the monitor may not be ready yet."""
        member = f"Windows{self.scripts + 1}"
        self.run_script(LIST % (BUS_INTERFACE, BUS_INTERFACE, member))

        def read() -> tuple[list[Window]] | None:
            for line in self.log.read_text(encoding="utf-8", errors="replace").splitlines(keepends=True):
                if f'"{member}"' in line and line.endswith("\n"):
                    (listing,) = json.loads(line)["payload"]["data"]
                    # In a tuple: an empty list is an answer too.
                    return ([Window(**values) for values in json.loads(listing)],)
            return None

        return wait_until(read, 3)

    def windows(self) -> list[Window]:
        """The windows, the front one last."""
        answer = wait_until(self.answer, 30)
        if answer is None:
            raise ScenarioError("KWin ne donne pas la liste des fenêtres (busctl monitor)")
        return answer[0]

    def new(self, known: Iterable[Window]) -> list[Window]:
        """The windows of the tools: neither known already, nor Arcana, nor a password window."""
        ids = {window.id for window in known}
        return [
            window
            for window in self.windows()
            # KWin sometimes lists one with neither name nor title: there is nothing to see in it.
            if (window.name or window.caption)
            and window.id not in ids
            and window.name != ARCANA
            and not window.is_password
        ]

    def arcana(self) -> Window | None:
        return next((window for window in self.windows() if window.name == ARCANA), None)

    def close(self, windows: Iterable[Window]) -> None:
        """Close windows as their close button does."""
        self.run_script(CLOSE % json.dumps([window.id for window in windows]))

    def activate(self, window: Window) -> None:
        self.run_script(ACTIVATE % window.id)


class Passwords:
    """The password windows.

    polkit may keep an answer for a few minutes, but only for the program that asked. The tools of Mageia
    start with a new one each time, so each opening asks again.
    """

    def __init__(self, desktop: Desktop, host: Host, report: Report, log: Path) -> None:
        self.desktop = desktop
        self.host = host
        self.report = report
        # Written by "busctl monitor" on the system bus (vm-acceptance-guest.sh).
        self.log = log
        self.handled = 0

    def opened(self) -> int:
        try:
            return self.log.read_text(encoding="utf-8", errors="replace").count("Member=BeginAuthentication")
        except OSError:
            return 0

    def front(self) -> Window | None:
        """The password window, once it has the keyboard."""
        window = next((window for window in self.desktop.windows() if window.is_password), None)
        if window and not window.active:
            # Asked again at the next look.
            self.desktop.activate(window)
            return None
        return window

    def answer(self, word: str) -> None:
        """Answer every window that is open: "type" the password, or "cancel"."""
        while self.opened() > self.handled:
            in_front = wait_until(self.front, 15)
            if word == "type" and not in_front:
                # Never type the password without knowing where it goes: another window would show it.
                windows = ", ".join(map(str, self.desktop.windows()))
                self.report.check(
                    False, f"fenêtre de mot de passe demandée par polkit mais pas reconnue parmi : {windows}"
                )
                word = "cancel"
            self.host.ask("PASSWORD", word)
            self.handled += 1
            gone = wait_until(lambda: not any(window.is_password for window in self.desktop.windows()), 30)
            if not gone and self.opened() == self.handled:
                self.report.check(
                    False, "la fenêtre de mot de passe est restée ouverte (mot de passe refusé ?)"
                )
                self.host.keys("Escape")


class Probe:
    """The window of the installed Arcana, with something that reads it from the inside.

    tests/ui/window_probe.py adds the reading and the clicks, the rest is the installed package: a
    message, or the exit status of a tool, cannot be read from outside.
    """

    def __init__(self, folder: Path, language: str, environment: Mapping[str, str] = os.environ) -> None:
        import arcana

        package = Path(arcana.__file__).parent
        self.errors = folder / "arcana.log"
        with self.errors.open("a") as errors:
            self.process = subprocess.Popen(
                [
                    *(sys.executable, str(PROBE), str(LOCALES), language),
                    *(str(package / "ui" / "qml" / "Main.qml"), "stdin"),
                ],
                env=environment,
                stdin=subprocess.PIPE,
                stdout=subprocess.PIPE,
                stderr=errors,
                text=True,
            )
        self.state()

    @staticmethod
    def pipe(pipe: IO[str] | None) -> IO[str]:
        if pipe is None:
            raise ScenarioError("le tuyau vers Arcana est fermé")
        return pipe

    def state(self) -> dict[str, Any]:
        line = self.pipe(self.process.stdout).readline()
        if not line:
            said = " ".join(self.errors.read_text(encoding="utf-8").split())
            raise ScenarioError(f"Arcana s'est arrêté : {said[-600:]}")
        state: dict[str, Any] = json.loads(line)
        return state

    def press(self, step: str) -> dict[str, Any]:
        keyboard = self.pipe(self.process.stdin)
        keyboard.write(f"{step}\n")
        keyboard.flush()
        return self.state()

    def look(self) -> dict[str, Any]:
        return self.press("look")

    def quit(self) -> None:
        self.pipe(self.process.stdin).close()
        try:
            self.process.wait(timeout=15)
        except subprocess.TimeoutExpired:
            self.process.kill()
            self.process.wait()


@dataclass
class Opened:
    """A tool that was opened from Arcana."""

    known: list[Window]
    windows: list[Window]
    # How many tools had ended before this one.
    ended_before: int


@dataclass(frozen=True)
class Wanted:
    """A missing tool, once the button "Install" was pressed."""

    entry_id: str
    tool: Alternative
    installer: Alternative
    # The classes of the windows of the installer.
    classes: list[str]
    known: list[Window]
    ended_before: int


def expected_classes(entry_id: str, command: str) -> list[str]:
    """The classes of window that windows.toml gives for a tool. Empty when it is not known yet."""
    with TABLE.open("rb") as file:
        rows = tomllib.load(file)["tool"]
    for row in rows:
        if (row["entry"], row["command"]) == (entry_id, command):
            return row["class"] if isinstance(row["class"], list) else [row["class"]]
    return []


def known_cause(command: str) -> str:
    """Why a tool has no window, when the cause is a known defect of Mageia. Empty otherwise."""
    if command != "drakfirewall":
        return ""
    action = output("pkaction", "--verbose", "--action-id", FIREWALL_ACTION)
    path = re.search(r"org\.freedesktop\.policykit\.exec\.path -> (\S+)", action)
    if path is None or path[1] == FIREWALL_PROGRAM:
        return ""
    return (
        f"bogue de Mageia, l'action polkit {FIREWALL_ACTION} désigne {path[1]} au lieu de "
        f"{FIREWALL_PROGRAM}, et pkexec retire DISPLAY"
    )


def user_language() -> str:
    """The language that the window has: the first one that gettext would read."""
    names = ("LANGUAGE", "LC_ALL", "LC_MESSAGES", "LANG")
    return next((os.environ[name].split(":")[0] for name in names if os.environ.get(name)), "en")


def missing_packages(entries: Sequence[Entry], desktops: Sequence[str]) -> list[str]:
    """The Mageia packages to install so that each entry opens the tool meant for this desktop."""
    return sorted(
        {
            tool.package
            for tool in (suggest(entry, desktops) for entry in entries if is_shown(entry, desktops))
            if tool.package and not is_installed(tool)
        }
    )


def packages_of(entries: Iterable[Entry], names: Sequence[str]) -> list[str]:
    """The Mageia packages of every tool of these entries, for any desktop."""
    tools = (tool for entry in entries if entry.id in names for tool in entry.alternatives)
    return sorted({tool.package for tool in tools if tool.package})


class Scenarios:
    def __init__(self, folder: Path, answers: Path) -> None:
        self.folder = folder
        self.report = Report()
        self.host = Host(answers)
        self.desktop = Desktop(folder)
        self.passwords = Passwords(self.desktop, self.host, self.report, folder / "windows.log")
        self.catalog = load_catalog()
        self.desktops = current_desktops(os.environ)
        self.language = user_language()
        self.translations = load_translations(LOCALES, [self.language])
        # The same file as the window of Arcana: both see the tool that the user prefers.
        self.settings = settings_file(os.environ)
        self.center = ControlCenter(self.catalog, self.translations, self.desktops, self.settings)
        self.probe: Probe | None = None
        # How many sentences of the screen reader were already looked at.
        self.heard = 0
        # The entries that opened as they should on a new Mageia (fresh.py), each with its tool: the
        # scenario "tools" does not open them again. "install" of vm-acceptance-guest.sh forgets them.
        self.proved = folder.with_name("proved-on-a-new-system.txt")

    # What the scenarios share

    def entry(self, entry_id: str) -> Entry:
        return next(entry for entry in self.catalog.entries if entry.id == entry_id)

    def tool(self, entry_id: str) -> Alternative | None:
        return choose(self.entry(entry_id), self.desktops, preferred_tools(self.settings).get(entry_id))

    def name_of(self, tool: Alternative) -> str:
        """The name of a tool in the window of Arcana. The report has the one of the catalog."""
        return self.translations.gettext(tool.tool)

    def sentences(self, *texts: str) -> str:
        """A message of Arcana, which is made of several sentences."""
        return " ".join(self.translations.gettext(text) for text in texts)

    def open_probe(self) -> Probe:
        self.probe = Probe(self.folder, self.language)
        if not wait_until(self.desktop.arcana, 30):
            raise ScenarioError("la fenêtre d'Arcana n'est pas apparue")
        return self.probe

    def close_probe(self) -> None:
        if self.probe:
            self.probe.quit()
            self.probe = None

    def click(self, probe: Probe, entry_id: str) -> None:
        """Open an entry as with the mouse: its category, then its card or its line."""
        entry = self.entry(entry_id)
        category = next(found for found in self.center.categories() if found.id == entry.category)
        item = next(found for found in self.center.entries(entry.category) if found.id == entry_id)
        probe.press(f"click:{category.name}")
        probe.press(f"click:{item.name}")

    def open_tool(
        self, probe: Probe, entry_id: str, answer: str = "type", patience: float = PATIENCE
    ) -> Opened:
        """Open an entry, answer polkit, and wait for the window of the tool."""
        known = self.desktop.windows()
        ended = len(probe.look()["ended"])
        self.click(probe, entry_id)
        windows = self.settle(known, answer, lambda: len(probe.look()["ended"]) > ended, patience)
        return Opened(known, windows, ended)

    def settle(
        self, known: list[Window], answer: str, is_over: Callable[[], bool], patience: float = PATIENCE
    ) -> list[Window]:
        """The windows of a tool, once they no longer change. Empty when the tool ended without one."""
        deadline = time.monotonic() + patience
        seen: list[str] = []
        over = False
        since = time.monotonic()
        while time.monotonic() < deadline:
            before = self.passwords.handled
            self.passwords.answer(answer)
            windows = self.desktop.new(known)
            now_over = is_over()
            if (
                [window.id for window in windows] != seen
                or now_over != over
                or self.passwords.handled > before
            ):
                seen, over, since = [window.id for window in windows], now_over, time.monotonic()
            elif (windows or over) and time.monotonic() - since >= SETTLE:
                return windows
            time.sleep(0.3)
        return self.desktop.new(known)

    def close_tool(
        self,
        known: list[Window],
        is_over: Callable[[], bool],
        answer: str = "type",
        patience: float = PATIENCE,
    ) -> bool:
        """Close the windows of a tool, as many times as it takes. False when it does not want to."""

        def close_and_look() -> bool:
            self.passwords.answer(answer)
            windows = self.desktop.new(known)
            if windows:
                self.desktop.close(windows)
                wait_until(lambda: not self.desktop.new(known), 4)
            return not self.desktop.new(known) and is_over()

        if wait_until(close_and_look, patience):
            return True
        self.host.shot("not-closed")
        for window in self.desktop.new(known):
            say("INFO", f"fenêtre fermée de force : {window}, processus {window.pid}")
            if window.pid > 1:
                output("sudo", "-n", "kill", str(window.pid))
        return False

    def said(self, probe: Probe) -> str:
        """What Arcana says, except that it opens a tool, and the advice of the catalog about it."""
        state = probe.look()
        advice = {self.translations.gettext(entry.advice) for entry in self.catalog.entries if entry.advice}
        message = "" if state["message"] in advice else state["message"]
        opening = self.translations.gettext("Opening {tool}...").partition("{tool}")[0]
        reminders = [text for text in state["notifications"] if not text.startswith(opening)]
        return " / ".join(filter(None, [message, *reminders]))

    def try_tool(self, probe: Probe, entry_id: str, look: Callable[[Opened], None] | None = None) -> bool:
        """One entry of the catalog: open, recognise, take a picture, close, nothing said.

        ``look`` does something more in the window of the tool, before it is closed.
        """
        item = next(
            found for found in self.center.entries(self.entry(entry_id).category) if found.id == entry_id
        )
        tool = self.tool(entry_id)
        if tool is None:
            self.report.check(False, f"{item.name} : aucun outil installé dans la VM")
            say("TOOL", f"{item.name} | {item.notice} | - | - | - | - | - | - | KO : pas installé")
            return False
        cause = known_cause(tool.command[0])
        patience = SHORT if cause else PATIENCE
        asked = self.passwords.opened()
        opened = self.open_tool(probe, entry_id, patience=patience)
        asked = self.passwords.opened() - asked
        self.host.shot(entry_id)
        shown = next(line for line in probe.look()["tools"] if line["texts"][0] == item.name)
        if look and opened.windows:
            look(opened)
        padlock = any(names[0] == PADLOCK for names in shown["icons"])

        def ended() -> list[int]:
            return [status for _, status in probe.look()["ended"][opened.ended_before :]]

        closed = self.close_tool(opened.known, lambda: bool(ended()), patience=patience)
        # Arcana speaks when it sees the end of a tool, which "ended" shows too: no long wait here.
        message = wait_until(lambda: self.said(probe), 0.5) or ""
        statuses = ended()
        problems = []
        if not opened.windows:
            problems.append(f"aucune fenêtre ({cause})" if cause else "aucune fenêtre")
        if not closed:
            problems.append("ne se ferme pas")
        # A tool with a status of its own for "never mind": Arcana only reminds that it closed.
        given_up = tool.cancel_status is not None and statuses == [tool.cancel_status]
        reminder = self.translations.gettext("{tool} closed before the end.").format(tool=self.name_of(tool))
        if message and not (given_up and message == reminder):
            problems.append("Arcana a affiché un message")
        elif any(statuses) and not message:
            problems.append("code de sortie sans message")
        if given_up:
            # The reminder goes away by itself: it is not about the next tool.
            wait_until(lambda: not self.said(probe))
        if asked and not padlock:
            problems.append("mot de passe demandé sans cadenas")
        elif padlock and not asked and opened.windows:
            problems.append("cadenas, mais aucun mot de passe demandé")
        password = ("cadenas, " if padlock else "") + ("demandé" if asked else "pas demandé")
        expected = expected_classes(entry_id, tool.command[0])
        names = sorted({window.name for window in opened.windows})
        if not expected:
            verdict = "à compléter : classe à écrire dans windows.toml"
        else:
            verdict = "OK"
            if opened.windows and not set(expected) & set(names):
                problems.append("autre fenêtre que prévu")
        self.report.check(not problems, f"{item.name} ({tool.tool}) : {', '.join(problems)}")
        if problems:
            verdict = f"KO : {', '.join(problems)}"
        captions = ", ".join(window.caption for window in opened.windows)
        cells = [
            item.name,
            tool.tool,
            " ou ".join(expected) or "pas encore connue",
            ", ".join(names),
            captions,
            password,
            ", ".join(map(str, statuses)) or "encore ouvert",
            message,
            verdict,
        ]
        say("TOOL", " | ".join(cell.replace("|", "/") or "-" for cell in cells))
        return not problems

    def start_installed(self, *command: str) -> Window:
        """Start the installed command as a service of the session, and wait for its window."""
        # ExitType=cgroup: otherwise systemd ends the open tools when Arcana closes (systemd.service(5)).
        options = [f"--unit={ARCANA_UNIT}", "--collect", "--quiet", "--property=ExitType=cgroup"]
        said = output("systemd-run", "--user", *options, "--", *(command or (COMMAND,)))
        return self.wait_for_arcana(lambda: said)

    def wait_for_arcana(self, said: Callable[[], str]) -> Window:
        window = wait_until(self.desktop.arcana, 45)
        if window is None:
            self.host.shot("no-window")
            raise ScenarioError(f"la fenêtre d'Arcana n'est pas apparue. {said()}")
        return window

    def front(self, window: Window) -> None:
        """Real keys go to the front window: make sure of it."""

        def is_front() -> bool:
            found = next((found for found in self.desktop.windows() if found.id == window.id), None)
            if found and not found.active:
                self.desktop.activate(found)
            return bool(found and found.active)

        if not wait_until(is_front, 15):
            raise ScenarioError(f"la fenêtre {window} n'est pas au premier plan : aucune touche envoyée")

    def is_gone(self, window: Window) -> bool:
        return all(found.id != window.id for found in self.desktop.windows())

    def close_arcana(self, window: Window) -> None:
        self.desktop.close([window])
        self.report.check(
            wait_until(lambda: self.is_gone(window), 15) is not None, "la fenêtre d'Arcana ne se ferme pas"
        )

    def browse(self, window: Window) -> None:
        """A picture of each category, reached with real keys."""
        self.front(window)
        categories = self.center.categories()
        for number, category in enumerate(categories):
            self.host.keys("Down" if number else "Down Left")
            self.host.shot(category.id)
        say("INFO", f"catégories parcourues avec les flèches : {len(categories)}")

    def word_for(self, entry_id: str) -> str:
        """A word that finds this entry first, in letters that a keyboard has."""
        item = next(
            found for found in self.center.entries(self.entry(entry_id).category) if found.id == entry_id
        )
        for word in re.findall("[a-z]{4,}", simplify(f"{item.name} {item.description}")):
            if self.center.search(word)[0].id == entry_id:
                return str(word)
        raise ScenarioError(f"aucun mot ne trouve l'entrée {item.name} en premier")

    # The scenarios

    def start(self, dark: bool) -> None:
        """From the desktop file, as the menu of Plasma does. Then the colours, measured from the inside."""
        log = self.folder / "kstart.log"
        with log.open("w") as file:
            # Not waited for: it could last as long as Arcana.
            subprocess.Popen(["kstart", "--application", ARCANA], stdout=file, stderr=file)
        window = self.wait_for_arcana(lambda: f"kstart a dit : {log.read_text(encoding='utf-8')}")
        self.browse(window)
        self.close_arcana(window)
        # The buttons of the window write in the settings of the user.
        before = self.settings.read_bytes() if self.settings.exists() else None
        try:
            self.look_at_both_views(self.open_probe(), "sombre" if dark else "clair", dark)
        finally:
            # Even after a failure, the view is the one that the user chose.
            self.close_probe()
            if before is not None:
                self.settings.write_bytes(before)
            elif self.settings.exists():
                self.settings.unlink()
        self.report.judge(
            "sur chaque capture, les dessins et les icônes se voient, et rien n'est coupé ; en liste, sur le "
            "menu, dans la fenêtre « Choisir les outils » et sur « À propos d'Arcana » aussi"
        )

    def look_at_both_views(self, probe: Probe, mode: str, dark: bool) -> None:
        """The colours of the cards and of the list, then the general menu and two of its small windows."""
        translate = self.translations.gettext
        views = (("icons", "View as icons", "icônes"), ("list", "View as a list", "liste"))
        for view, button, name in views:
            state = probe.press(f"click:{translate(button)}")
            self.report.check(state["view"] == view, f"la vue n'est pas {view} mais {state['view']}")
            self.report.check(not state["message"], f"vue {view} : message « {state['message']} »")
            measure = measure_window(probe.press, dark)
            say("INFO", f"mesuré, {mode}, vue en {name} : {measure}")
            problems = " ; ".join(measure.problems)[:LONGEST]
            self.report.check(not problems, f"vue en {name} : {problems}")
        self.host.shot("list-view")
        state = probe.press("F10")
        self.report.check(len(state["menu"]) == 4, f"F10 ouvre un menu de {len(state['menu'])} ligne(s)")
        self.host.shot("general-menu")
        self.look_at_the_tools(probe, mode, dark)
        # The last line of the menu.
        probe.press("F10")
        probe.press("Up")
        state = probe.press("Return")
        about = " ".join(state["dialog"].get("texts", []))
        self.report.check(f"Arcana {__version__}" in about, f"« À propos » ne dit pas la version : {about}")
        self.host.shot("about")
        probe.press("Escape")

    def look_at_the_tools(self, probe: Probe, mode: str, dark: bool) -> None:
        """The first line of the general menu: the window of the tools, with one of its lines open."""
        # The menu, the first line of the window, then its tools.
        for key in ("Return", "Down", "Return"):
            probe.press(key)
        state = probe.press("measure")
        self.host.shot("tools-window")
        opened = state["dialog"]
        self.report.check(
            opened.get("name") == "toolsDialog" and len(opened.get("choices", [])) > 1,
            f"la fenêtre des outils ne montre pas les outils d'une ligne : {opened.get('texts')}",
        )
        measure = Measure(dark)
        measure.look(state)
        say(
            "INFO",
            f"mesuré, {mode}, fenêtre des outils : {len(measure.texts)} textes, contraste le plus faible "
            f"{measure.lowest:.1f}",
        )
        problems = " ; ".join(measure.problems)[:LONGEST]
        self.report.check(not problems, f"fenêtre des outils : {problems}")
        probe.press("Escape")

    def tools(self) -> None:
        """Every entry of the catalog, but those that "fresh" proved in the same run."""
        probe = self.open_probe()
        self.check_network()
        proved = self.proved.read_text(encoding="utf-8").splitlines() if self.proved.exists() else []
        entries = self.center.search("")
        left = [item.id for item in entries if self.opening(item.id) not in proved]
        say("INFO", f"entrées déjà vérifiées par « fresh », avec le même outil : {len(entries) - len(left)}")
        for entry_id in left:
            self.try_tool(probe, entry_id)

    def opening(self, entry_id: str) -> str:
        """An entry and the command that it starts, on one line."""
        tool = self.tool(entry_id)
        return " ".join([entry_id, *(tool.command if tool else ())])

    def check_network(self) -> None:
        """What systemd says of NetworkManager, and the tool that Arcana chooses, must agree."""
        state = output("systemctl", "is-active", "NetworkManager")
        expected = "systemsettings" if state == "active" else "draknetcenter"
        tool = self.tool("network-connections")
        chosen = tool.command[0] if tool else "aucun outil"
        say("INFO", f"NetworkManager : {state} ; « Connexions réseau » ouvre {chosen}")
        self.report.check(
            chosen == expected, f"« Connexions réseau » ouvre {chosen} au lieu de {expected} ({state})"
        )

    def cancelled(self) -> None:
        """The password window closed with Escape."""
        probe = self.open_probe()
        self.cancel(probe, "hardware", known_behaviour=True)
        self.cancel(probe, "disks", known_behaviour=False)

    def cancel(self, probe: Probe, entry_id: str, known_behaviour: bool) -> None:
        tool = self.tool(entry_id)
        if tool is None:
            self.report.check(False, f"{entry_id} : aucun outil installé dans la VM")
            return
        asked = self.passwords.handled
        opened = self.open_tool(probe, entry_id, "cancel")
        state = probe.look()
        said = self.said(probe)
        self.host.shot(f"cancelled-{entry_id}")
        windows = ", ".join(map(str, opened.windows)) or "aucune"
        say(
            "INFO",
            f"{tool.tool} après Échap : fenêtres {windows} ; "
            f"message rouge : {state['message'] or 'aucun'} ; rappel : {said or 'aucun'}",
        )
        self.report.check(
            self.passwords.handled > asked, f"{tool.tool} : aucune fenêtre de mot de passe à annuler"
        )
        if known_behaviour:
            self.report.check(not opened.windows, f"{tool.tool} s'est ouvert sans mot de passe : {windows}")
            self.report.check(not state["message"], f"{tool.tool} : erreur rouge « {state['message']} »")
        else:
            self.report.judge(f"{tool.tool} sans mot de passe : ce qu'il montre est acceptable")
        self.close_tool(
            opened.known, lambda: len(probe.look()["ended"]) > opened.ended_before, answer="cancel"
        )
        message = wait_until(lambda: self.said(probe), 0.5) or "aucun"
        statuses = [status for _, status in probe.look()["ended"][opened.ended_before :]]
        say("INFO", f"{tool.tool} : code de sortie {statuses or 'inconnu'}, message à la fin : {message}")

    def keyboard(self) -> None:
        """Real keys, in the window of the installed command."""
        window = self.start_installed()
        self.front(window)
        self.host.type("date")
        self.host.shot("search-date")
        first = self.center.search("date")[0]
        self.report.check(first.id == "date-time", f"« date » trouve d'abord {first.name}")
        self.open_with_keys(window, first.id)
        self.front(window)
        self.host.keys("Escape Down Left")
        self.host.shot("arrows-categories")
        self.host.keys("Down Right")
        self.host.shot("arrows-entries")
        self.report.judge("la recherche « date », puis l'entrée choisie avec les flèches, sont bien visibles")
        # Second category, first entry: what these keys must have chosen.
        category = self.center.categories()[1]
        self.open_with_keys(window, self.center.entries(category.id)[0].id)
        self.front(window)
        self.host.keys("AltF4")
        self.report.check(
            wait_until(lambda: self.is_gone(window), 15) is not None, "Alt+F4 ne ferme pas Arcana"
        )

    def open_with_keys(self, window: Window, entry_id: str) -> None:
        """Enter, the window of the tool, then Alt+F4 and Arcana again."""
        tool = self.tool(entry_id)
        if tool is None:
            raise ScenarioError(f"{entry_id} : aucun outil installé dans la VM")
        known = self.desktop.windows()
        self.host.keys("Return")
        windows = self.settle(known, "type", lambda: False)
        self.host.shot(f"keys-{entry_id}")
        names = {found.name for found in windows}
        expected = expected_classes(entry_id, tool.command[0])
        if not self.report.check(bool(windows), f"Entrée n'a pas ouvert {tool.tool}"):
            return
        say("INFO", f"Entrée a ouvert {', '.join(map(str, windows))}")
        self.report.check(
            not expected or bool(names & set(expected)),
            f"{tool.tool} : fenêtre {names} au lieu de {' ou '.join(expected)}",
        )
        self.front(windows[-1])
        self.host.keys("AltF4")
        if not wait_until(lambda: not self.desktop.new(known), 15):
            say("INFO", f"Alt+F4 n'a pas suffi pour {tool.tool}, fermé autrement")
            self.close_tool(known, lambda: True)
        self.report.check(not self.is_gone(window), "Arcana s'est fermé avec l'outil")

    def other_tool(self) -> None:
        """Prefer another tool for an entry, find the choice again, then go back to the default tool."""
        entry = self.entry(OTHER_ENTRY)
        tools = offered(entry, self.desktops)
        other = next((tool for tool in tools[1:] if tool.command[0] == OTHER_TOOL), None)
        if other is None:
            names = ", ".join(tool.tool for tool in tools) or "aucun"
            raise ScenarioError(f"{OTHER_TOOL} n'est pas proposé pour « {entry.name} » (outils : {names})")
        try:
            self.prefer_in_the_window(tools[0], other)
            self.window_with_keys()
        finally:
            # Even after a failure, the entry opens its default tool again.
            said = self.center.prefer(OTHER_ENTRY, tools[0].command[0])
            left = preferred_tools(self.settings).get(OTHER_ENTRY)
            self.report.check(
                not said and left is None, f"le choix par défaut n'est pas revenu : {said or left}"
            )

    def prefer_in_the_window(self, default: Alternative, other: Alternative) -> None:
        probe = self.open_probe()
        self.check_choice(self.open_choices(probe), default, "avant le choix")
        self.host.shot("choices")
        self.take(probe, other)
        self.open_preferred(probe, other, default, "chosen")
        # Arcana closed, then open again: the choice is in the settings of the user.
        self.close_probe()
        probe = self.open_probe()
        self.check_choice(self.open_choices(probe), other, "après un nouveau démarrage")
        self.host.shot("choices-after-restart")
        self.take(probe, default)
        self.open_preferred(probe, default, other, "default")
        self.close_probe()

    def open_choices(self, probe: Probe) -> dict[str, Any]:
        """Click on the entry with the right button of the mouse: the window of the tools opens on it."""
        entry = self.entry(OTHER_ENTRY)
        category = next(found for found in self.center.categories() if found.id == entry.category)
        item = next(found for found in self.center.entries(entry.category) if found.id == entry.id)
        probe.press(f"click:{category.name}")
        return probe.press(f"right-click:{item.name}")

    def take(self, probe: Probe, tool: Alternative) -> None:
        """Choose a tool in the window of the tools, then close the window."""
        name = self.name_of(tool)
        state = probe.press(f"click:{name}")
        self.check_choice(state, tool, f"après un clic sur {name}")
        self.report.check(not state["message"], f"{name} choisi : message « {state['message']} »")
        self.report.check(not state["watching"], f"choisir {name} l'a ouvert")
        state = probe.press("Escape")
        self.report.check(not state["dialog"], "la fenêtre des outils reste ouverte après Échap")

    def check_choice(self, state: dict[str, Any], expected: Alternative, when: str) -> None:
        """The mark of the window must be on this tool."""
        marked = [name for name, _, checked in state["dialog"].get("choices", []) if checked]
        name = self.name_of(expected)
        self.report.check(marked == [name], f"{when}, la fenêtre coche {marked} au lieu de {name}")

    def open_preferred(self, probe: Probe, expected: Alternative, other: Alternative, name: str) -> None:
        """Open the entry, and tell which of its two tools came: by its window, and by what Arcana started."""
        # This scenario reads the settings of the user as the window does.
        read = self.tool(OTHER_ENTRY)
        self.report.check(
            read == expected, f"le scénario lit {read.tool if read else 'aucun outil'} dans les réglages"
        )
        opened = self.open_tool(probe, OTHER_ENTRY)
        self.host.shot(f"other-tool-{name}")
        names = {window.name for window in opened.windows}
        self.report.check(bool(opened.windows), f"{expected.tool} : aucune fenêtre")
        unwanted = set(expected_classes(OTHER_ENTRY, other.command[0]))
        self.report.check(not names & unwanted, f"la fenêtre est celle de {other.tool} : {names}")
        wanted = set(expected_classes(OTHER_ENTRY, expected.command[0]))
        if wanted:
            self.report.check(bool(names & wanted), f"{expected.tool} : fenêtre {names} au lieu de {wanted}")
        else:
            say("INFO", f"{expected.tool} : fenêtre {names or 'aucune'}, classe à écrire dans windows.toml")

        def ended() -> list[list[Any]]:
            found: list[list[Any]] = probe.look()["ended"][opened.ended_before :]
            return found

        self.report.check(
            self.close_tool(opened.known, lambda: bool(ended())), f"{expected.tool} ne se ferme pas"
        )
        commands = [command for command, _ in ended()]
        self.report.check(
            commands == [expected.command[0]], f"Arcana a lancé {commands} au lieu de {expected.command[0]}"
        )
        say("INFO", f"« {self.entry(OTHER_ENTRY).name} » a ouvert {expected.tool} : {ended()}")

    def window_with_keys(self) -> None:
        """The same window with real keys, in the installed command."""
        window = self.start_installed()
        self.front(window)
        self.host.type("date")
        first = self.center.search("date")[0]
        self.report.check(first.id == OTHER_ENTRY, f"« date » trouve d'abord {first.name}")
        self.host.keys("Down ShiftF10")
        self.host.shot("choices-shift-f10")
        self.host.keys("Escape Menu")
        self.host.shot("choices-key")
        self.host.keys("Escape")
        self.report.judge(
            "sur les deux dernières images, la fenêtre « Choisir les outils » est ouverte sur la bonne ligne"
        )
        self.close_arcana(window)

    def screen_reader(self) -> None:
        """What Orca says, in the order, of the installed command used with real keys."""
        if shutil.which("orca") is None:
            raise ScenarioError("Orca n'est pas installé dans la VM")
        before = settings(os.environ)
        turn_on(os.environ)
        try:
            orca = ScreenReader(os.environ, self.folder / "orca.log")
            try:
                # Its first words say that it is ready. Before, it would miss the window of Arcana.
                if not wait_until(orca.said):
                    raise ScenarioError("Orca ne dit rien, même à son démarrage")
                self.speak_of_the_tools(orca)
                self.speak_of_a_missing_tool(orca)
            finally:
                orca.stop()
        finally:
            # Even after a failure, the session is as before.
            change(before, os.environ)
            after = settings(os.environ)
            say("INFO", f"réglages d'accessibilité, avant : {before} ; après : {after}")
            self.report.check(after == before, "les réglages du lecteur d'écran ne sont pas revenus")

    def listen(self, orca: ScreenReader, when: str, *expected: str) -> None:
        """Wait until Orca has said these texts, and write all that it said in the report."""

        def left() -> list[str]:
            said = orca.said()[self.heard :]
            return [text for text in expected if not any(text in sentence for sentence in said)]

        wait_until(lambda: not left() or orca.process.poll() is not None, 30)
        never_said = left()
        said = orca.said()[self.heard :]
        self.heard += len(said)
        quoted = (" ; ".join(f"« {sentence} »" for sentence in said) or "rien")[:LONGEST]
        say("INFO", f"Orca, {when} : {quoted}")
        self.report.check(not never_said, f"Orca, {when} : jamais dit {never_said}")

    def search_aloud(self, orca: ScreenReader, *command: str) -> tuple[Window, Item]:
        """Start Arcana, type a word and go to its first result."""
        translate = self.translations.gettext
        window = self.start_installed(*command)
        self.front(window)
        self.listen(orca, "à l'ouverture", translate("Search"))
        self.host.type(SPOKEN_SEARCH)
        found = self.center.search(SPOKEN_SEARCH)
        results = translate("Results: {count}").format(count=len(found))
        self.listen(orca, f"après la recherche « {SPOKEN_SEARCH} »", results)
        self.host.keys("Down")
        return window, found[0]

    def speak_of_the_tools(self, orca: ScreenReader) -> None:
        window, item = self.search_aloud(orca)
        translate = self.translations.gettext
        if not item.can_change:
            raise ScenarioError(f"« {item.name} » n'a pas d'autre outil à choisir")
        task = next(task for task in self.center.tasks() if task.id == item.id)
        menu_key = translate("Menu key: other tools.")
        self.listen(orca, "sur l'entrée", item.name, f"{item.description} {menu_key}")
        # Twice: the second time, the window must speak as the first one.
        for turn_name in ("première", "seconde"):
            self.host.keys("ShiftF10")
            line = f"{task.current}. {translate('Expanded')}"
            self.listen(
                orca, f"dans la fenêtre, la {turn_name} fois", translate("Choose the tools"), item.name, line
            )
            for tool in task.tools[:2]:
                self.host.keys("Down")
                self.listen(orca, "plus bas dans la fenêtre", tool.name)
            self.host.keys("Escape")
            self.listen(orca, "au retour sur l'entrée", item.name)
        self.close_arcana(window)
        # The next one has the same service.
        wait_until(lambda: not is_running(window.pid), 15)

    def speak_of_a_missing_tool(self, orca: ScreenReader) -> None:
        # Without any tool in the PATH, as in the scenario "missing-tools".
        window, item = self.search_aloud(orca, "/usr/bin/env", "PATH=/", COMMAND)
        self.listen(orca, "sur l'entrée d'un outil absent", item.name, item.description)
        self.host.keys("Return")
        tool = suggest(self.entry(item.id), self.desktops)
        message = self.sentences("{tool} is not installed.", "The Mageia package to install is: {package}")
        self.listen(orca, "après Entrée", message.format(tool=self.name_of(tool), package=tool.package))
        self.close_arcana(window)

    def left_open(self) -> None:
        """Arcana closes at once, its tool stays."""
        window = self.start_installed()
        self.front(window)
        self.host.type(self.word_for("hardware"))
        known = self.desktop.windows()
        self.host.keys("Return")
        tools = self.settle(known, "type", lambda: False)
        self.host.shot("tool-open")
        if not self.report.check(bool(tools), "HardDrake ne s'est pas ouvert"):
            self.close_arcana(window)
            return
        started = time.monotonic()
        self.desktop.close([window])
        gone = wait_until(lambda: self.is_gone(window) and not is_running(window.pid), 15)
        seconds = time.monotonic() - started
        self.report.check(gone is not None and seconds < 5, f"Arcana a mis {seconds:.0f} s à se fermer")
        # Long enough for systemd to end what it would end.
        time.sleep(SETTLE * 2)
        left = self.desktop.new(known)
        self.host.shot("arcana-closed")
        self.report.check(bool(left), "HardDrake s'est fermé avec Arcana")
        unit = output(
            "systemctl", "--user", "show", ARCANA_UNIT, "--property=ExitType,ActiveState,SubState,Result"
        )
        say("INFO", f"Arcana fermé en {seconds:.1f} s ; service : {unit}")
        self.report.check(self.close_tool(known, lambda: True), "HardDrake ne se ferme plus ensuite")

    def software(self) -> None:
        """The updates and the sources in Emporium: closed, then open on another page. "fresh" opens the
        tools that replace it when it is not there."""
        if not self.has_emporium():
            return
        probe = self.open_probe()
        for entry_id, picture in (
            ("updates", "updates-emporium"),
            ("software-sources", "sources-emporium-closed"),
        ):
            opened = self.open_tool(probe, entry_id)
            # Emporium may look for the updates first.
            time.sleep(PAGE if entry_id == "updates" else 0)
            self.host.shot(picture)
            names = {window.name for window in opened.windows}
            self.report.check(
                bool(names & set(expected_classes("install-software", "emporium"))),
                f"Emporium fermé : « {self.entry(entry_id).name} » a ouvert {names or 'rien'}",
            )
            self.end_emporium(probe, opened)

        # Emporium starts on its first page, then is asked for the sources.
        opened = self.open_tool(probe, "install-software")
        self.host.shot("emporium-other-page")
        before = len(probe.look()["ended"])
        self.click(probe, "software-sources")
        # The second Emporium hands over to the first one, and ends.
        handed_over = wait_until(lambda: len(probe.look()["ended"]) > before, 30)
        time.sleep(SETTLE)
        self.host.shot("sources-emporium-open")
        statuses = [status for _, status in probe.look()["ended"][before:]]
        say("INFO", f"Emporium déjà ouvert : code de sortie du second {statuses or 'aucun (encore là)'}")
        self.report.check(handed_over is not None and not any(statuses), "le second Emporium a mal fini")
        self.end_emporium(probe, opened)
        self.report.judge(
            "la page des mises à jour s'affiche sur updates-emporium, et la page Sources sur "
            "sources-emporium-closed et sur sources-emporium-open"
        )

    def has_emporium(self) -> bool:
        return self.report.check(
            shutil.which("emporium") is not None,
            "Emporium n'est pas installé dans l'instantané : l'installer, puis refaire l'instantané",
        )

    def end_emporium(self, probe: Probe, opened: Opened) -> None:
        closed = self.close_tool(opened.known, lambda: not probe.look()["watching"])
        self.report.check(closed, "Emporium ne se ferme pas")
        message = wait_until(lambda: self.said(probe), 0.5)
        self.report.check(not message, f"Emporium : message dans Arcana « {message} »")

    def install_button(self) -> None:
        """A missing tool and Emporium: its page, then its own button. Once the tool is installed, Arcana
        opens it by itself. The same with dnfdragora is in fresh.py."""
        tool = self.tool("disks")
        if tool:
            raise ScenarioError(f"{tool.tool} est encore installé : le bouton ne peut pas être essayé")
        if not self.has_emporium():
            return
        probe = self.open_probe()
        wanted = self.press_install(probe, "disks")
        windows = self.settle(wanted.known, "type", lambda: self.has_ended(probe, wanted))
        names = {window.name for window in windows}
        # packagekit may be slow at its first start.
        time.sleep(PAGE)
        self.host.shot("emporium-page")
        self.report.judge(f"Emporium montre la fiche de {wanted.tool.tool}, pas une page d'erreur")
        answered = self.report.check(
            bool(names & set(wanted.classes)), f"le bouton n'a pas ouvert Emporium : {names or 'rien'}"
        )
        if answered:
            asked = self.passwords.opened()
            self.front(windows[-1])
            self.host.keys(EMPORIUM_INSTALL)
            answered = self.report.check(
                wait_until(lambda: self.passwords.opened() > asked, SHORT) is not None,
                "le bouton d'Emporium n'a pas demandé le mot de passe",
            )
        self.finish_install(probe, wanted, answered, accept=True)

    def press_install(self, probe: Probe, entry_id: str) -> Wanted:
        """Open a missing entry, then the button "Install" of its message."""
        known = self.desktop.windows()
        ended = len(probe.look()["ended"])
        tool = suggest(self.entry(entry_id), self.desktops)
        installer = installation(self.catalog.installers, tool)
        self.click(probe, entry_id)
        button = self.translations.gettext("Install")
        if installer is None or button not in [name for name, _ in probe.look()["buttons"]]:
            raise ScenarioError(f"{entry_id} : pas de bouton « {button} » dans le message")
        self.host.shot(f"button-{entry_id}")
        probe.press(f"click:{button}")
        classes = expected_classes("install-software", installer.command[0]) or [DNFDRAGORA]
        return Wanted(entry_id, tool, installer, classes, known, ended)

    @staticmethod
    def ended_since(probe: Probe, wanted: Wanted) -> list[tuple[str, int]]:
        """What ended since the button was pressed: the command, and its status."""
        return [(command, status) for command, status in probe.look()["ended"][wanted.ended_before :]]

    def has_ended(self, probe: Probe, wanted: Wanted) -> bool:
        return bool(self.ended_since(probe, wanted))

    def arrived(self, wanted: Wanted) -> list[Window]:
        """The windows of the tool, which Arcana opens by itself."""
        self.passwords.answer("type")
        return [window for window in self.desktop.new(wanted.known) if window.name not in wanted.classes]

    def is_there(self, wanted: Wanted) -> bool:
        """Tell whether the tool is installed: for Arcana, and for rpm."""
        self.passwords.answer("type")
        return self.tool(wanted.entry_id) == wanted.tool and self.has_package(wanted.tool.package)

    def finish_install(self, probe: Probe, wanted: Wanted, answered: bool, accept: bool) -> None:
        """Once the installer has its answer: the tool opens by itself, or nothing does. Then all closes."""
        tool, installer = wanted.tool, wanted.installer
        name = f"{installer.command[0]}-{'accepted' if accept else 'cancelled'}"
        if answered and accept:
            # Without an answer, nothing will be installed: no wait.
            wait_until(lambda: self.is_there(wanted), DOWNLOAD)
            # The package is there, and the installer still has to say it: closed now, it would cancel.
            time.sleep(SETTLE * 3)
            wait_until(lambda: self.arrived(wanted), PATIENCE)
            time.sleep(SETTLE)
        elif answered:
            # Several looks of Arcana, while the installer is still open.
            time.sleep(SETTLE * 2)
        came = self.arrived(wanted)
        self.host.shot(f"{name}-end")
        if accept:
            self.report.check(bool(came), f"{tool.tool} ne s'est pas ouvert tout seul après son installation")
        else:
            self.report.check(not came, f"annulé, mais une fenêtre s'est ouverte : {came}")
        for window in came:
            say("INFO", f"{tool.tool} s'est ouvert tout seul : {window}")
        if came and not any(window.active for window in came):
            front = next((window for window in self.desktop.windows() if window.active), None)
            self.report.judge(f"{tool.tool} s'est ouvert derrière {front} : est-ce assez visible ?")
        programs = {installer.command[0], *([tool.command[0]] if came else [])}

        def over() -> bool:
            # Another tool may be open since before the button.
            return programs <= {command for command, _ in self.ended_since(probe, wanted)}

        closed = self.close_tool(wanted.known, over, "type" if accept else "cancel")
        self.report.check(closed, f"{installer.tool} ne se ferme pas")
        if not accept:
            # Neither once it is closed.
            time.sleep(SETTLE)
            self.report.check(not self.arrived(wanted), f"{tool.tool} s'est ouvert après l'annulation")
        message = wait_until(lambda: self.said(probe), 0.5) or ""
        password = ["A password may be asked for."] if tool.asks_password else []
        expected = self.sentences("{tool} is installed and opens.", *password, "You can close {installer}.")
        expected = expected.format(tool=self.name_of(tool), installer=self.name_of(installer))
        self.report.check(
            message == (expected if came else ""), f"{name} : message dans Arcana « {message} »"
        )
        ended = self.ended_since(probe, wanted)
        say("INFO", f"{name} : fermés, avec leur code de sortie : {ended} ; {self.version(tool.package)}")
        self.report.check(
            sorted(command for command, _ in ended) == sorted(programs),
            f"Arcana a lancé {ended} au lieu de {sorted(programs)}",
        )
        self.report.check(
            self.is_there(wanted) is accept,
            f"{tool.tool} " + ("n'est pas installé" if accept else "a été installé malgré l'annulation"),
        )
        # The entry says "Not installed" in a third text.
        item = next(found for found in self.center.search("") if found.id == wanted.entry_id)
        texts = next(line["texts"] for line in probe.look()["tools"] if line["texts"][0] == item.name)
        self.report.check(
            (len(texts) == 2) is accept, f"l'entrée d'Arcana n'est pas à jour : « {' / '.join(texts)} »"
        )

    @staticmethod
    def version(package: str | None) -> str:
        """What rpm says of a package: its version, or that it is not installed."""
        return output("rpm", "-q", str(package))

    def has_package(self, package: str | None) -> bool:
        return self.version(package).startswith(f"{package}-")

    def missing_tools(self) -> None:
        """No tool in the PATH: every entry says which package to install."""
        window = self.start_installed("/usr/bin/env", "PATH=/", COMMAND)
        self.browse(window)
        self.host.keys("Right Return")
        self.host.shot("message")
        self.report.judge(
            "chaque entrée dit « Pas installé », et la dernière capture montre le message : une information, "
            "pas une erreur en rouge"
        )
        self.close_arcana(window)

    def by_name(self) -> dict[str, Callable[[], None]]:
        return {
            "start-light": lambda: self.start(dark=False),
            "start-dark": lambda: self.start(dark=True),
            "cancelled": self.cancelled,
            "keyboard": self.keyboard,
            "other-tool": self.other_tool,
            "screen-reader": self.screen_reader,
            "tools": self.tools,
            "left-open": self.left_open,
            "missing-tools": self.missing_tools,
            "install-button": self.install_button,
            "software": self.software,
        }

    def play(self, name: str) -> None:
        scenarios = self.by_name()
        try:
            if name not in scenarios:
                raise ScenarioError(f"scénario inconnu : {name}")
            scenarios[name]()
        except ScenarioError as reason:
            self.report.check(False, str(reason))
        finally:
            self.close_probe()
            self.note_qml_errors()
            self.desktop.stop()
        say("WINDOWS", f"{self.passwords.handled}-{self.passwords.handled}")
        say("RESULT", self.report.result())

    def note_qml_errors(self) -> None:
        """What Qt says about the files of Arcana is an error. The rest is only shown."""
        log = self.folder / "arcana.log"
        lines = log.read_text(encoding="utf-8", errors="replace").splitlines() if log.exists() else []
        for line in [line for line in lines if ".qml" in line][:5]:
            say("INFO", f"message de Qt : {line[:300]}")
        ours = [line for line in lines if "arcana/ui/qml/" in line]
        self.report.check(not ours, f"erreur dans la fenêtre d'Arcana : {' '.join(ours)[:300]}")


def play(kind: type[Scenarios], arguments: Sequence[str]) -> None:
    """Play the scenario that these arguments ask for: "run", its name, and two folders."""
    _, name, folder, answers = arguments
    try:
        scenarios = kind(Path(folder), Path(answers))
    except ScenarioError as reason:
        say("RESULT", f"arrêt avant le scénario : {reason}")
        return
    scenarios.play(name)


def main(arguments: Sequence[str]) -> int:
    if list(arguments) == ["missing-packages"]:
        for package in missing_packages(load_catalog().entries, current_desktops(os.environ)):
            print(package)
        return 0
    if arguments and arguments[0] == "packages":
        for package in packages_of(load_catalog().entries, arguments[1:]):
            print(package)
        return 0
    if len(arguments) != 4 or arguments[0] != "run":
        print(__doc__, file=sys.stderr)
        return 2
    play(Scenarios, arguments)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
