# SPDX-License-Identifier: GPL-2.0-or-later
"""Arcana on GNOME (Wayland) and on Xfce (X11), without a screen: the look, the keyboard, the tools.

The keys are real: GNOME Shell and the X server give them to the window that has the keyboard.
The buses are private, so nothing here touches the session of the person who runs the tests.
"""

from __future__ import annotations

import ast
import json
import os
import re
import shutil
import signal
import subprocess
import sys
from abc import ABC, abstractmethod
from collections.abc import Callable, Iterator, Mapping
from functools import partial
from pathlib import Path
from typing import TYPE_CHECKING, Any, ClassVar, cast

import pytest

from arcana.core.catalog import load_catalog
from arcana.core.selection import is_shown
from arcana.ui.application import APPLICATION_ID, ICON

if TYPE_CHECKING:
    from scripts.acceptance.measure import hidden_icons, parts_of, texts_drawn
    from tests.ui.conftest import Arcana
else:
    # pytest.ini has the folder "scripts" in its path.
    from acceptance.measure import hidden_icons, parts_of, texts_drawn

CATALOG = load_catalog()
PACKAGING = Path(__file__).resolve().parents[2] / "packaging"
# The least contrast of a small text, and of an icon (WCAG 2.2, 1.4.3 and 1.4.11).
READABLE, VISIBLE = 4.5, 3
# The keys of these tests, as X11 and GNOME number them (keysymdef.h).
KEYS = {
    **{"Tab": 0xFF09, "Return": 0xFF0D, "Escape": 0xFF1B, "Left": 0xFF51, "Up": 0xFF52, "Down": 0xFF54},
    **{
        "Right": 0xFF53,
        "Home": 0xFF50,
        "End": 0xFF57,
        "alt": 0xFFE9,
        "F4": 0xFFC1,
        "F10": 0xFFC7,
        "Shift": 0xFFE1,
    },
}
SCENARIOS = Path(__file__).resolve().parents[2] / "scripts" / "acceptance" / "other_desktops.py"
# A window that stays until it is closed, in the place of the tool.
TOOL = """
from PySide6.QtWidgets import QApplication, QLabel
app = QApplication([])
label = QLabel("The clock")
label.show()
app.exec()
"""

WINDOWS = """
JSON.stringify(global.get_window_actors().map(actor => actor.meta_window).map(window => ({
    name: window.get_wm_class(), title: window.title, active: window.has_focus(), pid: window.get_pid()})))
"""
# GNOME opens on its overview, which keeps the keyboard until it is closed. Not before the end of the
# start: GNOME Shell would then wait for ever for its animation.
CLOSE_OVERVIEW = """
Main.layoutManager._startingUp ? false : (Main.overview.hide(), !Main.overview.visible)
"""
PLUG_KEYBOARD = """
(() => {
    const Clutter = imports.gi.Clutter;
    global.keyboard = Clutter.get_default_backend().get_default_seat()
        .create_virtual_device(Clutter.InputDeviceType.KEYBOARD_DEVICE);
    return true;
})()
"""
PRESS = """
(() => {
    const Clutter = imports.gi.Clutter;
    const keys = %s;
    const press = (key, state) => global.keyboard.notify_keyval(global.get_current_time() * 1000, key, state);
    keys.forEach(key => press(key, Clutter.KeyState.PRESSED));
    keys.reverse().forEach(key => press(key, Clutter.KeyState.RELEASED));
    return true;
})()
"""


class Session(ABC):
    """A desktop without a screen, with its own buses, home and settings."""

    # What this desktop needs, next to the packages of Arcana.
    commands_needed: tuple[str, ...]
    variables: ClassVar[Mapping[str, str]]

    def __init__(self, folder: Path, wait_until: Callable[..., Any]) -> None:
        self.folder = folder
        self.wait_until = wait_until
        self.processes: list[subprocess.Popen[str]] = []
        for name in ("runtime", "home", "root", "commands"):
            (folder / name).mkdir(mode=0o700)
        (folder / "root" / "usr").symlink_to("/usr")
        self.commands = folder / "commands"
        kept = {
            name: value
            for name, value in os.environ.items()
            if not name.startswith(("XDG_", "QT_", "WAYLAND_", "DISPLAY", "XAUTHORITY"))
        }
        self.environment = kept | {
            "HOME": str(folder / "home"),
            "LANGUAGE": "en",
            "XDG_RUNTIME_DIR": str(folder / "runtime"),
            "PATH": f"{self.commands}:{os.environ['PATH']}",
            "ARCANA_TEST_ROOT": str(folder / "root"),
            "QT_FORCE_STDERR_LOGGING": "1",
            # OpenGL without a graphics card: the software renderer of Qt Quick does not colour the icons.
            "LIBGL_ALWAYS_SOFTWARE": "1",
            **self.variables,
        }
        # The desktop finds the application by its desktop file, and the file by its command.
        self.add_command("arcana")
        applications = folder / "home" / ".local" / "share" / "applications"
        applications.mkdir(parents=True)
        shutil.copy(PACKAGING / f"{APPLICATION_ID}.desktop.in", applications / f"{APPLICATION_ID}.desktop")
        for bus in ("SYSTEM", "SESSION"):
            process = self.start("dbus-daemon", "--session", "--nofork", "--print-address=1", read=True)
            assert process.stdout
            self.environment[f"DBUS_{bus}_BUS_ADDRESS"] = process.stdout.readline().strip()

    def start(self, *command: str, read: bool = False) -> subprocess.Popen[str]:
        """Start a part of the desktop. ``read``: keep its output for the caller."""
        with (self.folder / f"{Path(command[0]).name}.log").open("a") as log:
            process = subprocess.Popen(
                command,
                env=self.environment,
                stdout=subprocess.PIPE if read else log,
                stderr=log,
                text=True,
                start_new_session=True,
            )
        self.processes.append(process)
        return process

    def ask(self, *command: str) -> str | None:
        """The answer of a command, or None when it fails."""
        result = subprocess.run(
            command, env=self.environment, capture_output=True, text=True, timeout=30, check=False
        )
        return result.stdout.strip() if result.returncode == 0 else None

    def add_command(self, name: str, script: str = "exit 0") -> None:
        """Install a fake command, which does nothing without a script."""
        command = self.commands / name
        command.write_text(f"#!/bin/sh\n{script}\n", encoding="utf-8")
        command.chmod(0o755)

    def stop(self) -> None:
        for process in reversed(self.processes):
            # With what it started.
            os.killpg(process.pid, signal.SIGKILL)
            process.communicate()

    def open(self) -> None:
        """Start the desktop, and wait until it can be used."""
        self.start_desktop()
        # It runs since the login in a real session. Qt complains when it starts with Arcana.
        portal = ("org.freedesktop.portal.Desktop", "/org/freedesktop/portal/desktop")
        ping = ("--method", "org.freedesktop.DBus.Peer.Ping")
        target = ("--dest", portal[0], "--object-path", portal[1])
        self.wait_until("the portal", lambda: self.ask("gdbus", "call", "--session", *target, *ping))

    @abstractmethod
    def start_desktop(self) -> None: ...

    @abstractmethod
    def set_dark(self, dark: bool) -> None: ...

    @abstractmethod
    def active(self) -> tuple[str, str]:
        """The name and the title of the window that has the keyboard."""

    @abstractmethod
    def press(self, key: str) -> None:
        """Press a key: a name of KEYS, or a letter. With "+" between them, several at once."""


class Gnome(Session):
    commands_needed = ("gnome-shell", "gsettings", "gnome-control-center")
    variables: ClassVar[Mapping[str, str]] = {
        "XDG_CURRENT_DESKTOP": "GNOME",
        "XDG_SESSION_TYPE": "wayland",
        "WAYLAND_DISPLAY": "arcana-test-gnome",
    }

    def start_desktop(self) -> None:
        screen = ("--virtual-monitor", "1280x800", "--wayland-display", self.variables["WAYLAND_DISPLAY"])
        self.start("gnome-shell", "--headless", "--unsafe-mode", *screen)
        self.wait_until("the start of GNOME Shell", lambda: self.evaluate(CLOSE_OVERVIEW))
        assert self.evaluate(PLUG_KEYBOARD)

    def evaluate(self, script: str) -> Any:
        """Run a script in GNOME Shell. None when it does not answer yet."""
        target = ("--dest", "org.gnome.Shell", "--object-path", "/org/gnome/Shell")
        answer = self.ask("gdbus", "call", "--session", *target, "--method", "org.gnome.Shell.Eval", script)
        # The answer looks like "(true, '[1, 2]')": whether the script ran, and its value in JSON.
        if not answer or not answer.startswith("(true, "):
            return None
        value = ast.literal_eval(answer.removeprefix("(true, ").removesuffix(")"))
        return json.loads(value) if value else None

    def set_dark(self, dark: bool) -> None:
        mode = "prefer-dark" if dark else "default"
        assert self.ask("gsettings", "set", "org.gnome.desktop.interface", "color-scheme", mode) is not None

    def active(self) -> tuple[str, str]:
        self.evaluate(CLOSE_OVERVIEW)
        found = [(window["name"], window["title"]) for window in self.windows() if window["active"]]
        return found[0] if found else ("", "")

    def windows(self) -> list[dict[str, Any]]:
        return cast(list[dict[str, Any]], json.loads(self.evaluate(WINDOWS) or "[]"))

    def press(self, key: str) -> None:
        assert self.evaluate(PRESS % [KEYS.get(name) or ord(name) for name in key.split("+")])


class Xfce(Session):
    commands_needed = ("Xvfb", "xfsettingsd", "xfwm4", "xfconf-query", "xdotool", "xprop")
    variables: ClassVar[Mapping[str, str]] = {"XDG_CURRENT_DESKTOP": "XFCE", "XDG_SESSION_TYPE": "x11"}

    def start_desktop(self) -> None:
        # The server chooses a free number, and says which one. Without "-noreset", it starts again when
        # its last client leaves, and refuses the window manager if it comes at that moment.
        size = ("-screen", "0", "1280x800x24")
        server = self.start("Xvfb", "-displayfd", "1", *size, "-nolisten", "tcp", "-noreset", read=True)
        assert server.stdout
        self.environment["DISPLAY"] = f":{server.stdout.readline().strip()}"
        # For the programs that the bus starts, the portal for example.
        assert self.ask("dbus-update-activation-environment", "DISPLAY") is not None
        self.set_theme("IconThemeName", "elementary-xfce")
        # Alt+F4 comes from mageia-xfce-config, which brings the whole desktop: the same choice here.
        keys = ("xfconf-query", "--channel", "xfce4-keyboard-shortcuts", "--create", "--property")
        close = ("/xfwm4/custom/<Alt>F4", "--type", "string", "--set", "close_window_key")
        assert self.ask(*keys, *close) is not None
        assert self.ask(*keys, "/xfwm4/custom/override", "--type", "bool", "--set", "true") is not None
        self.start("xfsettingsd")
        self.start("xfwm4", "--compositor=off")
        # An answer to a request, not only its first signs of life: the window of a program that opens
        # before the end of its start does not get the keyboard.
        self.wait_until("the window manager", self.has_two_workspaces)

    def has_two_workspaces(self) -> bool:
        self.ask("xdotool", "set_num_desktops", "2")
        return self.ask("xdotool", "get_num_desktops") == "2"

    def set_theme(self, name: str, value: str) -> None:
        command = ("xfconf-query", "--channel", "xsettings", "--property", f"/Net/{name}")
        assert self.ask(*command, "--create", "--type", "string", "--set", value) is not None

    def set_dark(self, dark: bool) -> None:
        self.set_theme("ThemeName", "Adwaita-dark" if dark else "Adwaita")

    def active(self) -> tuple[str, str]:
        window = self.ask("xdotool", "getactivewindow") or ""
        # Looks like: WM_CLASS(STRING) = "arcana", "arcana"
        found = self.ask("xprop", "-id", window, "WM_CLASS") if window else None
        return (found or '"').split('"')[-2], self.ask("xdotool", "getwindowname", window) or ""

    def press(self, key: str) -> None:
        assert self.ask("xdotool", "key", key.replace("Shift", "shift")) is not None


# The name that each desktop gives to the window of Arcana.
NAMES = {Gnome: APPLICATION_ID, Xfce: "arcana"}


@pytest.fixture
def open_session(
    kirigami: None,
    require: Callable[[bool, str], None],
    wait_until: Callable[..., Any],
    tmp_path_factory: pytest.TempPathFactory,
) -> Iterator[Callable[[type[Session]], Session]]:
    """A function that opens a desktop."""
    opened: list[Session] = []

    def start(kind: type[Session]) -> Session:
        for command in ("dbus-daemon", "gdbus", *kind.commands_needed):
            require(shutil.which(command) is not None, f"other desktops: {command} is not installed")
        # A short name: the path of a socket has 107 characters at most.
        session = kind(tmp_path_factory.mktemp("desktop"), wait_until)
        opened.append(session)
        session.open()
        return session

    try:
        yield start
    finally:
        for session in opened:
            session.stop()


def background_of(state: dict[str, Any]) -> str:
    """The colour behind a line that is not selected."""
    return cast(str, state["categories"][-1]["drawn"][0][1])


def open_plasma_before(session: Session, scheme: str) -> None:
    """Leave the colours that Plasma writes by itself in the settings of an account that opened it once."""
    colors = Path("/usr/share/color-schemes", f"{scheme}.colors").read_text(encoding="utf-8")
    groups = colors[colors.index("[Colors:") :].partition("[General]")[0]
    settings = session.folder / "home" / ".config"
    settings.mkdir(exist_ok=True)
    text = f"[General]\nColorScheme={scheme}\n\n{groups}"
    settings.joinpath("kdeglobals").write_text(text, encoding="utf-8")


@pytest.mark.parametrize(
    ("dark", "plasma_before"),
    [(False, ""), (True, ""), (False, "BreezeLight"), (True, "BreezeLight"), (False, "BreezeDark")],
    ids=["light", "dark", "light-after-plasma", "dark-after-plasma", "light-after-dark-plasma"],
)
@pytest.mark.parametrize("kind", [Gnome, Xfce])
def test_arcana_on_another_desktop(
    open_session: Callable[[type[Session]], Session],
    run_arcana: Callable[[Session], Arcana],
    contrast: Callable[[str, str], float],
    luminance: Callable[[str], float],
    kind: type[Session],
    dark: bool,
    plasma_before: str,
) -> None:
    session = open_session(kind)
    session.set_dark(dark)
    if plasma_before:
        open_plasma_before(session, plasma_before)
    # Every tool is there, so that every line fits in the window, except the ones for the software. The
    # button of the message about them opens the program that installs.
    session.add_command("dnfdragora")
    for tool in {tool for entry in CATALOG.entries for tool in entry.alternatives}:
        if tool.command[0] not in ("emporium", "drakrpm", "gnome-control-center"):
            session.add_command(tool.command[0])
    clock = session.folder / "clock"
    session.add_command("drakclock", f"echo started >> '{clock}'")
    arcana = run_arcana(session)

    def wait_for(what: str, is_there: Callable[[dict[str, Any]], bool]) -> None:
        session.wait_until(what, lambda: is_there(arcana.press("look")))

    session.wait_until("Arcana with the keyboard", lambda: session.active() == (NAMES[kind], "Arcana"))

    def shows(entries: list[str], state: dict[str, Any]) -> bool:
        return bool(state["entries"] == entries)

    def can_be_read(state: dict[str, Any]) -> None:
        """Every text, every symbolic icon, and every drawing."""
        assert (luminance(background_of(state)) < 0.2) is dark
        assert state["overlaps"] == []
        for text, colors in texts_drawn(state):
            assert contrast(*colors) >= READABLE, (text, *colors)
        for part in (*state["categories"], *state["tools"], state["band"], state["brand"]):
            assert part["cut"] == []
        assert hidden_icons(state) == []
        icons = [icon for part in (*state["categories"], state["band"]) for icon in part["icon_drawn"]]
        assert len(icons) >= len(CATALOG.categories) + 4
        for color, behind in icons:
            assert contrast(color, behind) >= VISIBLE, (color, behind)

    def look_at_the_categories(view: str) -> None:
        """The six categories, with real keys, from the search field."""
        assert arcana.press("look")["view"] == view
        for key in ("Down", "Home", "Left"):
            session.press(key)
        wait_for("the list of the categories", lambda state: state["focus"] == "categoryList")
        for _ in CATALOG.categories[1:]:
            # From the last one, where the other view left it.
            if arcana.press("look")["entries"] != shown_in(CATALOG.categories[0].id):
                turn_page("Up")
        for number, category in enumerate(CATALOG.categories):
            if number:
                session.press("Down")
            wait_for(category.name, partial(shows, shown_in(category.id)))
            state = arcana.press("measure")
            assert state["categories"][number]["selected"]
            can_be_read(state)

    def shown_in(category: str) -> list[str]:
        desktops = session.environment["XDG_CURRENT_DESKTOP"].split(":")
        return [
            entry.id for entry in CATALOG.entries if entry.category == category and is_shown(entry, desktops)
        ]

    def fonts_of(state: dict[str, Any]) -> set[str]:
        return {font for part in parts_of(state) for font in part.get("fonts", [])}

    def turn_page(key: str) -> dict[str, Any]:
        """Press a key that leads to another category, and wait for its lines."""
        before = arcana.press("look")["entries"]
        session.press(key)
        wait_for("another category", lambda state: not shows(before, state))
        return arcana.press("look")

    def is_dark(expected: bool) -> bool:
        return (luminance(background_of(arcana.press("measure"))) < 0.2) is expected

    def look_at_the_menu_and_the_list() -> None:
        """The general menu, the window of the tools, the one about Arcana, then the other view."""
        session.press("F10")
        wait_for("the general menu", lambda state: len(state["menu"]) == 4)
        state = arcana.press("measure")
        assert len(state["menu_drawn"]) == 4
        can_be_read(state)
        session.press("Return")
        wait_for("the window of the tools", lambda state: bool(state["dialog"]))
        # The first line, with its tools.
        session.press("Down")
        session.press("Return")
        wait_for("the tools of a line", lambda state: len(state["dialog"]["choices"]) > 1)
        state = arcana.press("measure")
        choosing = texts_drawn(state)
        assert len(choosing) > 8
        for text, colors in choosing:
            assert contrast(*colors) >= READABLE, (text, *colors)
        assert hidden_icons(state) == []
        dialog = state["dialog"]
        drawn = zip(dialog["icons"], dialog["icon_drawn"], strict=True)
        circles = [colors for name, colors in drawn if name == "round-button" and colors]
        assert len(circles) > 1
        for color, behind in circles:
            assert contrast(color, behind) >= VISIBLE, (color, behind)
        session.press("Escape")
        wait_for("its end", lambda state: state["keyboard"] == "General menu")
        session.press("F10")
        wait_for("the general menu", lambda state: bool(state["menu"]))
        session.press("Up")
        session.press("Return")
        wait_for("the window about Arcana", lambda state: bool(state["dialog"]))
        about = texts_drawn(arcana.press("measure"))
        assert len(about) > 6
        for text, colors in about:
            assert contrast(*colors) >= READABLE, (text, *colors)
        session.press("Escape")
        wait_for("its end", lambda state: state["keyboard"] == "General menu")

        # The other view, with its button.
        session.press("Shift+Tab")
        session.press("Return")
        wait_for("the list", lambda state: state["view"] == "list")
        session.press("Escape")
        wait_for("the search field", lambda state: state["focus"] == "searchField")
        look_at_the_categories("list")

    look_at_the_categories("icons")
    fonts = fonts_of(arcana.press("look"))
    assert len(fonts) == 1

    def search(text: str, first: str) -> None:
        """From anywhere, look for a text."""
        session.press("Escape")
        wait_for("the search field", lambda state: state["focus"] == "searchField" and not state["search"])
        for letter in text:
            session.press(letter)
        wait_for(
            text, lambda state: state["search"] == text and state["entries"][:1] == [first][: bool(first)]
        )

    def change_of_mode() -> Iterator[None]:
        """The mode of the desktop changes while Arcana is open, and comes back."""
        for mode in (not dark, dark):
            session.set_dark(mode)
            session.wait_until(f"dark: {mode}", partial(is_dark, mode))
            # No icon and no text stays in the colour of the mode before.
            session.wait_until("the icons", lambda: hidden_icons(arcana.press("measure")) == [])
            state = arcana.press("measure")
            for text, colors in texts_drawn(state):
                assert contrast(*colors) >= READABLE, (mode, text, *colors)
            assert fonts_of(state) == fonts
            yield

    def look_at_the_icons_of_the_theme() -> None:
        """Those that are not symbolic: the one of an empty search, and of "Install"."""
        search("zzz", "")
        assert len(arcana.press("measure")["placeholder_zone"]["icon_drawn"]) == 1
        for _ in change_of_mode():
            pass
        search("rpmdrake", "install-software")
        session.press("Return")
        wait_for("the message", lambda state: state["keyboard"] == "Install")
        (button,) = arcana.press("measure")["message_zone"]["buttons_drawn"]
        assert button["icon"]
        for _ in change_of_mode():
            pass
        session.press("Escape")
        wait_for("the end of the message", lambda state: state["focus"] == "entryList")

    if not plasma_before:
        # Once for each mode is enough: the colours of the account come before all of this.
        look_at_the_menu_and_the_list()

    # The lines made after the change have the font of the first ones.
    for _ in change_of_mode():
        for key in ("Up", "Down"):
            assert fonts_of(turn_page(key)) == fonts
            session.wait_until("the icons", lambda: hidden_icons(arcana.press("measure")) == [])

    if not plasma_before:
        look_at_the_icons_of_the_theme()

    # "Date and time", from the search. In the band: the magnifying glass, the button that clears the
    # search, the two views and the menu.
    search("clock", "date-time")
    icons = arcana.press("measure")["band"]["icon_drawn"]
    assert len(icons) == 5
    for color, behind in icons:
        assert contrast(color, behind) >= VISIBLE, (color, behind)
    session.press("Return")
    if isinstance(session, Gnome):
        # The real settings of GNOME. Their window has the same title on every page: its program was
        # started for the right one.
        session.wait_until("GNOME Settings", lambda: session.active()[0] == "org.gnome.Settings")
        (front,) = [window for window in session.windows() if window["active"]]
        command = Path("/proc", str(front["pid"]), "cmdline").read_text(encoding="utf-8")
        assert command.split("\0")[:-1] == ["/usr/bin/gnome-control-center", "system", "datetime"]
    else:
        session.wait_until("the start of drakclock", clock.is_file)
        assert clock.read_text(encoding="utf-8") == "started\n"
    state = arcana.press("look")
    assert state["message"] == ""

    # Qt and Kirigami have nothing to say.
    assert arcana.errors.read_text(encoding="utf-8") == ""


def test_the_title_bar_of_xfce_has_the_icon(
    open_session: Callable[[type[Session]], Session], run_arcana: Callable[[Session], Arcana]
) -> None:
    session = open_session(Xfce)
    run_arcana(session)
    session.wait_until("Arcana with the keyboard", lambda: session.active() == ("arcana", "Arcana"))
    window = session.ask("xdotool", "getactivewindow") or ""
    # The sizes of the pictures that Arcana gave to the window: "Icon (22 x 22):" for example.
    found = session.ask("xprop", "-id", window, "_NET_WM_ICON") or ""
    assert "Icon (" in found, found
    # The same as in the menu of the desktop.
    desktop_file = (PACKAGING / f"{APPLICATION_ID}.desktop.in").read_text(encoding="utf-8")
    assert f"Icon={ICON}\n" in desktop_file


@pytest.mark.parametrize("kind", [Gnome, Xfce])
def test_the_scenario_of_the_acceptance_test(
    open_session: Callable[[type[Session]], Session],
    locale_dir: Path,
    picture_name: re.Pattern[str],
    kind: type[Session],
) -> None:
    """scripts/acceptance/other_desktops.py, with the host played here: real keys, and no picture."""
    session = open_session(kind)
    session.add_command("arcana", f"exec {sys.executable} -m arcana")
    # Not "exec": the scenario looks for the name of the tool among the programs.
    session.add_command("drakclock", f"{sys.executable} -c '{TOOL}'")
    for name in ("scenario", "answers"):
        (session.folder / name).mkdir()
    variables = {
        "ARCANA_VM_COMMAND": str(session.commands / "arcana"),
        "ARCANA_VM_LOCALES": str(locale_dir),
        "ARCANA_VM_PATIENCE": "30",
        # Long enough for the real settings of GNOME to show their window on a slow machine.
        "ARCANA_VM_SETTLE": "3" if kind is Gnome else "1",
    }
    session.environment |= variables
    name = kind.__name__.lower()
    folders = (str(session.folder / "scenario"), str(session.folder / "answers"))
    scenario = session.start(sys.executable, str(SCENARIOS), "run", name, *folders, read=True)
    assert scenario.stdout
    said, pictures = [], []
    requests = 0
    for line in scenario.stdout:
        verb, _, argument = line.removeprefix("vm: ").strip().partition(": ")
        said.append(f"{verb}: {argument}")
        if verb not in ("SHOT", "KEYS", "TYPE"):
            continue
        if verb == "SHOT":
            assert picture_name.search(argument), f"the host refuses {argument}"
            pictures.append(argument)
        for key in argument.split() if verb == "KEYS" else argument if verb == "TYPE" else ():
            session.press(key.replace("AltF4", "alt+F4"))
        requests += 1
        draft = session.folder / "answer"
        draft.write_text("ok", encoding="utf-8")
        draft.rename(session.folder / "answers" / str(requests))
    # Every check passed: the tool ran and closed, the mode changed, Arcana closed by itself. Then, for
    # each of the three accounts, the two modes and the two measures.
    assert said[-1].startswith("RESULT: PASS (19 "), said
    # What a person must look at is told apart.
    assert said[-1].endswith("et 1 à juger à l'œil, non comptée(s))")
    measured = [line.partition("mesuré, ")[2].partition(" : ")[0] for line in said if "mesuré, " in line]
    accounts = ("compte sans Plasma", "compte où Plasma a laissé ")
    assert measured == [
        *(f"{accounts[0]}, {mode}" for mode in ("clair", "sombre")),
        *(f"{accounts[1]}BreezeLight, {mode}" for mode in ("sombre", "clair")),
        *(f"{accounts[1]}BreezeDark, {mode}" for mode in ("clair", "sombre")),
    ]
    assert pictures == [
        *("open", *(category.id for category in CATALOG.categories), "date-time", "dark"),
        *("measured-new", "measured-breezelight", "measured-breezedark"),
    ]
    # The settings of the account are as before.
    assert not (session.folder / "home" / ".config" / "kdeglobals").exists()
