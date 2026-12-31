# SPDX-License-Identifier: GPL-2.0-or-later
"""Tests of the window. They need Kirigami, which only exists as a system package (ADR 0007).

The tools are fake commands, alone in the PATH of the application.
"""

from __future__ import annotations

import json
import os
import re
import subprocess
import sys
import time
from collections.abc import Callable, Iterable, Mapping
from pathlib import Path
from typing import TYPE_CHECKING, Any, cast

import pytest
from PySide6.QtCore import QLibraryInfo

from arcana import __version__
from arcana.core import selection
from arcana.core.catalog import load_catalog
from arcana.core.control_center import ControlCenter
from arcana.core.i18n import load_translations
from arcana.core.selection import is_shown
from arcana.ui.application import MAIN_QML

if TYPE_CHECKING:
    from scripts.acceptance.measure import texts_drawn
    from tests.ui.conftest import Desktop
else:
    # pytest.ini has the folder "scripts" in its path.
    from acceptance.measure import texts_drawn

CATALOG = load_catalog()
# The entries of a category on Plasma, in the order of the catalog.
SOFTWARE, NETWORK, SYSTEM = (
    [entry.id for entry in CATALOG.entries if entry.category == category and is_shown(entry, ["KDE"])]
    for category in ("software", "network", "system")
)
PROBE = Path(__file__).with_name("window_probe.py")
# Said by the system of the CI to every Qt program. Everything else is a warning about Arcana.
HARMLESS = {
    # No graphics card.
    "Warning: fallback to QtQuick software backend.",
    # KColorScheme of KDE: a new account has chosen no colours yet.
    'Could not find color scheme "Breeze" falling back to BreezeLight',
}
# The least contrast of a small text with what is behind it, and of an icon (WCAG 2.2, 1.4.3 and 1.4.11).
READABLE, VISIBLE = 4.5, 3
# The key that goes from the first entry to the second one, in each view.
NEXT = {"icons": "Right", "list": "Down"}
# From any entry to the list of the categories, in both views.
TO_CATEGORIES = ("Home", "Left")
# The message of a missing tool, with dnfdragora.
MISSING = (
    '{0} is not installed. "Install" opens dnfdragora: click Ok, then type the administrator password. '
    "The tool will then open by itself."
)
BUTTONS = ["View as icons", "View as a list", "General menu"]
# The icon of ui/qml/Padlock.qml.
PADLOCK = "changes-prevent-symbolic"


@pytest.fixture(params=["icons", "list"])
def view(request: pytest.FixtureRequest, monkeypatch: pytest.MonkeyPatch) -> str:
    """The view of the entries: the test is played in both."""
    name = str(request.param)
    monkeypatch.setenv("ARCANA_TEST_VIEW", name)
    return name


@pytest.fixture
def plasma(
    kirigami: None, require: Callable[[bool, str], None], qml_module: Callable[[str], bool]
) -> dict[str, str]:
    """What Plasma changes for a Qt program: its platform theme, with the Breeze style installed."""
    plugins = Path(QLibraryInfo.path(QLibraryInfo.LibraryPath.PluginsPath))
    theme = plugins / "platformthemes" / "KDEPlasmaPlatformTheme6.so"
    require(theme.is_file(), "window test: plasma-integration is not installed")
    require(qml_module("org.kde.breeze"), "window test: qqc2-breeze-style is not installed")
    return {"QT_QPA_PLATFORMTHEME": "kde", "XDG_CURRENT_DESKTOP": "KDE"}


def with_theme(plasma: dict[str, str], home: Path, theme: str, icons: str = "breeze") -> dict[str, str]:
    """What Plasma changes, for a user who chose the colours of Breeze: "Light", "Dark" or "Classic"."""
    colors = Path(f"/usr/share/color-schemes/Breeze{theme}.colors").read_text(encoding="utf-8")
    if icons == "breeze" and theme == "Dark":
        icons = "breeze-dark"
    chosen = f"[General]\nColorScheme=Breeze{theme}\n[Icons]\nTheme={icons}\n"
    settings = home / ".config"
    settings.mkdir(parents=True, exist_ok=True)
    settings.joinpath("kdeglobals").write_text(chosen + colors, encoding="utf-8")
    return plasma | {"HOME": str(home), "XDG_CONFIG_HOME": str(settings), "QT_QUICK_BACKEND": "software"}


def with_letters(plasma: dict[str, str], home: Path, size: int) -> dict[str, str]:
    """The same in light, for a user who chose the size of the letters, in points."""
    variables = with_theme(plasma, home, "Light")
    fonts = f"font=Noto Sans,{size}\nsmallestReadableFont=Noto Sans,{size - 2}\n"
    file = home / ".config" / "kdeglobals"
    file.write_text(file.read_text(encoding="utf-8").replace("[General]\n", f"[General]\n{fonts}", 1))
    return variables


@pytest.fixture
def tools(tmp_path: Path) -> Path:
    """An empty folder for the fake tools: with nothing in it, no tool is installed."""
    directory = tmp_path / "bin"
    directory.mkdir()
    return directory


def add_tool(tools: Path, name: str, script: str) -> Path:
    """Add a fake tool, and return the file where it writes when it starts."""
    started = tools.parent / f"{name}.started"
    (tools / name).write_text(f"#!/bin/sh\necho x >> '{started}'\n{script}\n", encoding="utf-8")
    (tools / name).chmod(0o755)
    return started


def add_every_tool(tools: Path) -> None:
    """Add a fake command for every tool of the catalog, with what it needs. No service runs."""
    for tool in {tool for entry in CATALOG.entries for tool in entry.alternatives}:
        add_tool(tools, tool.command[0], "exit 0")
        for path in tool.needs:
            if not path.startswith("/sys/"):
                add_module(tools, path)


def add_module(tools: Path, path: str) -> None:
    """Add what a tool needs next to its command, by its path in the catalog."""
    file = tools.parent / "root" / path.removeprefix("/").replace("*", "64")
    file.parent.mkdir(parents=True, exist_ok=True)
    file.touch()


def starts(started: Path) -> int:
    """How many times a fake tool was started, once it was."""
    deadline = time.monotonic() + 10
    while not started.exists():
        assert time.monotonic() < deadline, "the tool was not started"
        time.sleep(0.01)
    return started.read_text(encoding="utf-8").count("x")


def lines(state: dict[str, object], name: str) -> list[dict[str, object]]:
    """The lines of a list, "categories" or "tools"."""
    return cast(list[dict[str, object]], state[name])


def assert_selected(state: dict[str, object], name: str, *numbers: int) -> None:
    """Check which lines look selected: they say so, and they have a coloured background."""
    found = lines(state, name)
    assert [number for number, line in enumerate(found) if line["selected"]] == list(numbers)
    backgrounds = [cast(list[bool], line["background"]) for line in found]
    assert [number for number, (coloured, _) in enumerate(backgrounds) if coloured] == list(numbers)


def with_border(state: dict[str, object]) -> list[tuple[str, int]]:
    """The lines with a border, in both lists: the list and the number of the line."""
    return [
        (name, number)
        for name in ("categories", "tools")
        for number, line in enumerate(lines(state, name))
        if cast(list[bool], line["background"])[1]
    ]


def zone(state: dict[str, object], name: str) -> dict[str, Any]:
    """A part of the window that is not a list: "band", "brand", "message_zone", "dialog"..."""
    return cast(dict[str, Any], state[name])


def opening(tool: str, asks_password: bool = False) -> str:
    """What the window says when a tool opens."""
    return f"Opening {tool}..." + (" A password may be asked for." if asks_password else "")


def cut_texts(found: Iterable[dict[str, object]]) -> list[str]:
    """Every text that is cut in these states, wherever it is."""
    names = ("band", "brand", "message_zone", "dialog")
    return [
        text
        for state in found
        for part in lines(state, "categories") + lines(state, "tools") + [zone(state, name) for name in names]
        if part
        for text in cast(list[str], part["cut"])
    ] + [text for state in found for text in cast(list[str], state["menu_cut"])]


def probe(
    locale_dir: Path,
    tools: Path,
    language: str,
    *steps: str,
    qml: Path = MAIN_QML,
    variables: Mapping[str, str] | None = None,
) -> subprocess.CompletedProcess[str]:
    environment = os.environ | {
        "PATH": str(tools),
        "QT_QPA_PLATFORM": "offscreen",
        "QT_FORCE_STDERR_LOGGING": "1",
        "XDG_CURRENT_DESKTOP": "KDE",
        # The files that a tool needs are looked for here (add_module).
        "ARCANA_TEST_ROOT": str(tools.parent / "root"),
        **(variables or {}),
    }
    command = [sys.executable, str(PROBE), str(locale_dir), language, str(qml), *steps]
    return subprocess.run(command, env=environment, capture_output=True, text=True, timeout=60, check=False)


def states(
    locale_dir: Path, tools: Path, language: str, *steps: str, variables: Mapping[str, str] | None = None
) -> list[dict[str, object]]:
    """The state of the window at its opening, then after each step. No warning is accepted."""
    result = probe(locale_dir, tools, language, *steps, variables=variables)
    assert result.returncode == 0, result.stderr
    assert set(result.stderr.splitlines()) <= HARMLESS, result.stderr
    found = [json.loads(line) for line in result.stdout.splitlines()]
    assert len(found) == len(steps) + 1
    return found


@pytest.mark.usefixtures("kirigami")
@pytest.mark.parametrize("language", ["en", "fr"])
def test_opens_with_the_cursor_in_the_search_field(locale_dir: Path, tools: Path, language: str) -> None:
    (state,) = states(locale_dir, tools, language)
    expected = {
        # The name of the application, in every language.
        "title": "Arcana",
        # The window manager shows the title: the window itself does not repeat it.
        "title_shown_again": False,
        "style": "org.kde.desktop",
        "view": "icons",
        "focus": "searchField",
        "search": "",
        "entries": SOFTWARE,
        "current": 0,
        "message": "",
        "notifications": [],
        "placeholder": [],
    }
    assert {name: state[name] for name in expected} == expected


def test_opens_with_the_style_of_arcana_on_plasma(
    locale_dir: Path, tools: Path, plasma: dict[str, str]
) -> None:
    # The Breeze style, which Plasma prefers for some programs, needs a module that nothing installs.
    found = states(locale_dir, tools, "en", "Down", "Up", "type:partition", variables=plasma)
    assert {state["style"] for state in found} == {"org.kde.desktop"}
    assert found[-1]["entries"] == ["disks"]


def places(found: list[dict[str, object]]) -> list[tuple[object, object]]:
    return [(state["focus"], state["current"]) for state in found]


@pytest.mark.usefixtures("kirigami")
def test_moves_with_the_arrows_in_the_list(
    locale_dir: Path, tools: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("ARCANA_TEST_VIEW", "list")
    steps = ("Down", "Down", "Right", "Left", "Down", "Right", "End", "Down", "Home", "Up")
    found = states(locale_dir, tools, "en", *steps)
    last = len(NETWORK) - 1
    assert places(found[1:]) == [
        *(("entryList", 0), ("entryList", 1)),
        # Nothing is at the right of a row.
        ("entryList", 1),
        # At the left of any row, the categories. The next one is chosen.
        *(("categoryList", 1), ("categoryList", 0), ("entryList", 0)),
        *(("entryList", last), ("entryList", last), ("entryList", 0), ("searchField", 0)),
    ]
    assert [state["entries"] for state in found] == [SOFTWARE] * 5 + [NETWORK] * 6


@pytest.mark.usefixtures("kirigami")
def test_moves_with_the_arrows_between_the_cards(locale_dir: Path, tools: Path) -> None:
    # Seven cards: a row of four, and a row of three.
    assert len(SYSTEM) == 7
    moves = [
        *(("Right", 0), ("Right", 1), ("Down", 5), ("Left", 4), ("Up", 0)),
        *(("End", 6), ("Down", 6), ("Right", 6), ("Up", 2)),
        # Nothing right under the last card of the first row: the last card.
        *(("Right", 3), ("Down", 6), ("Home", 0)),
    ]
    steps = ("click:System", "Right", *(key for key, _ in moves[1:]), "Left", "Right", "Up")
    found = states(locale_dir, tools, "en", *steps)[2:]
    assert places(found) == [
        *(("entryList", number) for _, number in moves),
        *(("categoryList", 0), ("entryList", 0), ("searchField", 0)),
    ]
    rows = [cast(list[float], line["place"])[1] for line in lines(found[0], "tools")]
    assert [rows.count(top) for top in sorted(set(rows))] == [4, 3]


@pytest.mark.usefixtures("kirigami")
def test_the_arrows_go_from_row_to_row_in_a_category_of_several(locale_dir: Path, tools: Path) -> None:
    """From the second row, Left goes to the categories too."""
    found = states(locale_dir, tools, "en", "click:System", "Right", "Down", "Left", "Right", "Right")
    assert places(found[2:]) == [
        *(("entryList", 0), ("entryList", 4), ("categoryList", 4)),
        *(("entryList", 4), ("entryList", 5)),
    ]


@pytest.mark.usefixtures("kirigami")
def test_the_cards_fit_their_texts_after_a_change_of_size(locale_dir: Path, tools: Path) -> None:
    steps = ("click:System", "smallest", "look", "size:1044x648", "look")
    _, first, _, small, _, last = states(locale_dir, tools, "en", *steps)

    def heights(state: dict[str, object]) -> set[float]:
        return {cast(list[float], line["place"])[3] for line in lines(state, "tools")}

    # One height for all the cards. It comes back with the size of the window.
    assert len(heights(first)) == len(heights(small)) == 1
    assert heights(last) == heights(first)
    # One card in a row in the smallest window, four in the first one.
    columns = [
        len({cast(list[float], line["place"])[0] for line in lines(state, "tools")})
        for state in (first, small, last)
    ]
    assert columns == [4, 1, 4]


@pytest.mark.usefixtures("kirigami")
def test_a_notice_stays_on_one_line_when_there_is_room(
    locale_dir: Path, tools: Path, tmp_path: Path, plasma: dict[str, str]
) -> None:
    # The letters of Plasma: the width of a text is never a round number of pixels.
    variables = with_letters(plasma, tmp_path / "home", 10) | {"ARCANA_TEST_VIEW": "list"}
    steps = ("size:1044x648", "Down", "Left", *["Down"] * (len(CATALOG.categories) - 1))
    found = states(locale_dir, tools, "fr", *steps, variables=variables)[3:]
    entries = [line for state in found for line in lines(state, "tools")]
    assert len(entries) == sum(is_shown(entry, ["KDE"]) for entry in CATALOG.entries)
    # The name, the description and the notice, which has the name of the package.
    assert [line["texts"] for line in entries if line["rows"] != [1, 1, 1]] == []


@pytest.mark.usefixtures("kirigami")
def test_searches_opens_and_clears_with_the_keyboard(locale_dir: Path, tools: Path) -> None:
    started = add_tool(tools, "drakboot", "exit 0")
    # Enter does nothing before a search. The accent of "démarrage" is left out.
    found = states(locale_dir, tools, "fr", "Return", "type:DEMARRAGE", "Return", "Escape", "type:xyz")
    assert [(state["search"], state["entries"]) for state in found[1:]] == [
        ("", SOFTWARE),
        ("DEMARRAGE", ["startup", "login-screen"]),
        ("DEMARRAGE", ["startup", "login-screen"]),
        ("", SOFTWARE),
        ("xyz", []),
    ]
    assert {state["message"] for state in found} == {""}
    assert starts(started) == 1


@pytest.mark.usefixtures("kirigami")
def test_enter_does_nothing_in_an_empty_list(locale_dir: Path, tools: Path) -> None:
    found = states(locale_dir, tools, "en", "type:xyz", "Return", "Down", "Return")
    # The keyboard stays where it can be seen.
    assert [(state["focus"], state["entries"], state["message"]) for state in found[1:]] == [
        ("searchField", [], "")
    ] * 4


@pytest.mark.usefixtures("kirigami")
def test_a_click_on_a_missing_tool_names_its_package(locale_dir: Path, tools: Path, view: str) -> None:
    _, state = states(locale_dir, tools, "fr", "click:Installer et supprimer des logiciels")
    message = (
        "L’outil «\u00a0rpmdrake\u00a0» n’est pas installé. Le paquet Mageia à installer est\u00a0: rpmdrake"
    )
    assert state["message"] == message
    # An information, and not an error.
    assert state["error"] is False


@pytest.mark.usefixtures("kirigami")
def test_shows_the_error_of_a_tool(locale_dir: Path, tools: Path) -> None:
    add_tool(tools, "systemsettings", "exit 3")
    (clock,) = [entry for entry in CATALOG.entries if entry.id == "date-time"]
    for module in next(tool.needs for tool in clock.alternatives if tool.desktops == ("KDE",)):
        add_module(tools, module)
    found = states(locale_dir, tools, "en", "type:clock", "Return", "wait:stopped", "Escape")
    expected = "Plasma System Settings stopped with an error (status 3). "
    expected += "To see the details, run this command in a terminal: systemsettings kcm_clock"
    assert [state["message"] for state in found] == ["", "", expected, expected, ""]
    assert found[-2]["error"] is True


@pytest.mark.usefixtures("kirigami")
@pytest.mark.parametrize("status", [126, 127])
def test_a_closed_password_window_is_not_an_error(locale_dir: Path, tools: Path, status: int) -> None:
    add_tool(tools, "drakhardware", f"exit {status}")
    said = "L’outil «\u00a0HardDrake\u00a0» n’a pas été ouvert."
    found = states(locale_dir, tools, "fr", "type:périphériques", "Return", "wait:pas été ouvert")
    assert found[-1]["notifications"] == [
        "Ouverture\u00a0: HardDrake… Un mot de passe peut être demandé.",
        said,
    ]
    assert {state["message"] for state in found} == {""}


@pytest.mark.usefixtures("kirigami")
def test_shows_every_category(locale_dir: Path, tools: Path) -> None:
    (state,) = states(locale_dir, tools, "en")
    found = lines(state, "categories")
    assert [line["texts"] for line in found] == [[category.name] for category in CATALOG.categories]
    icons = [[names[0] for names in cast(list[list[str]], line["icons"])] for line in found]
    star = icons[0].pop()
    assert "/images/star.svg" in star
    assert icons == [[category.icon] for category in CATALOG.categories]


@pytest.mark.usefixtures("kirigami")
def test_the_star_is_on_the_category_that_the_window_shows(locale_dir: Path, tools: Path) -> None:
    found = states(locale_dir, tools, "en", "type:disk", "Escape", "click:System")
    stars = [
        [number for number, line in enumerate(lines(state, "categories")) if "star.svg" in str(line["icons"])]
        for state in found
    ]
    # A search looks in all of them.
    assert stars == [[0], [], [0], [3]]
    headings = [cast(list[str], zone(state, "band")["texts"])[-1] for state in found]
    assert headings == ["Software", "Search results", "Software", "System"]


@pytest.mark.parametrize("theme", ["breeze", "breeze-dark"])
def test_every_icon_is_in_breeze(require: Callable[[bool, str], None], theme: str) -> None:
    folder = Path("/usr/share/icons") / theme
    require(folder.is_dir(), "test of the icons: breeze-icons is not installed")
    files = {file.stem: file.resolve() for file in sorted(folder.glob("*/*/*.svg"))}
    # The exact names: Breeze replaces a missing "-symbolic" by the icon in colour.
    qml = "".join(file.read_text(encoding="utf-8") for file in sorted(MAIN_QML.parent.glob("*.qml")))
    buttons = set(re.findall(r'(?:symbol|icon\.name|source): (?:[^"\n]+ \? )?"([^"/]+)"', qml))
    assert {"edit-clear-symbolic", "system-software-install", "system-search-symbolic", PADLOCK} <= buttons
    icons = [category.icon for category in CATALOG.categories]
    assert buttons | set(icons) <= set(files)
    # Two names can be the same picture: no category may look like another one.
    assert len({files[icon] for icon in icons}) == len(icons)


@pytest.mark.usefixtures("kirigami")
def test_shows_what_an_entry_is(locale_dir: Path, tools: Path, view: str) -> None:
    add_tool(tools, "drakrpm-editmedia", "exit 0")
    (state,) = states(locale_dir, tools, "en")
    missing, _, installed = lines(state, "tools")
    first, _, second = CATALOG.entries[:3]
    # A card is narrow: the message names the package.
    notice = "Not installed" if view == "icons" else "Not installed (Mageia package: rpmdrake)"
    assert missing["texts"] == [first.name, first.description, notice]
    assert installed["texts"] == [second.name, second.description]
    ring = [["orbit-light.svg"]] if view == "icons" else []
    assert missing["icons"] == [*ring, ["medallion.svg"], [f"{first.id}.svg"]]
    # The tool that opens it asks for a password.
    assert installed["icons"] == [[PADLOCK, "unknown"], *ring, ["medallion.svg"], [f"{second.id}.svg"]]


def turns(state: dict[str, object]) -> list[float]:
    """How far the ring of each card has turned."""
    return [turn for line in lines(state, "tools") for turn in cast(list[float], line["turn"])]


@pytest.mark.usefixtures("kirigami")
def test_a_ring_turns_once_when_its_card_is_chosen(locale_dir: Path, tools: Path) -> None:
    waits = ["look"] * 25
    found = states(locale_dir, tools, "en", "look", "Down", "hover:Software sources", *waits)
    # Nothing moves by itself.
    assert [turns(state) for state in found[:2]] == [[0, 0, 0]] * 2
    keyboard, *_ = turns(found[2])
    *_, mouse = turns(found[3])
    assert 0 < keyboard < 360
    assert 0 < mouse < 360
    # A whole turn, then the end.
    assert turns(found[-1]) == [360, 0, 360]


def test_no_ring_turns_when_the_desktop_has_no_animations(
    locale_dir: Path, tools: Path, tmp_path: Path, plasma: dict[str, str]
) -> None:
    variables = with_theme(plasma, tmp_path / "home", "Light")
    with (tmp_path / "home" / ".config" / "kdeglobals").open("a", encoding="utf-8") as file:
        file.write("\n[KDE]\nAnimationDurationFactor=0\n")
    found = states(locale_dir, tools, "en", "Down", "hover:Software sources", variables=variables)
    # Where they were, or after a whole turn: the same picture.
    assert {turn for state in found for turn in turns(state)} <= {0, 360}


@pytest.mark.usefixtures("kirigami")
def test_the_selected_lines_can_be_seen(locale_dir: Path, tools: Path, view: str) -> None:
    steps = ("Down", NEXT[view], *TO_CATEGORIES, "Down", "Right", "Up", "type:s")
    found = states(locale_dir, tools, "en", *steps)
    # The current entry shows only in the list that has the keyboard, or during a search.
    expected: list[tuple[list[int], list[int]]] = [
        ([0], []),
        ([0], [0]),
        ([0], [1]),
        ([0], [0]),
        ([0], []),
        ([1], []),
        ([1], [0]),
        ([1], []),
        ([], [0]),
    ]
    for state, (categories, entries) in zip(found, expected, strict=True):
        assert_selected(state, "categories", *categories)
        assert_selected(state, "tools", *entries)


@pytest.mark.usefixtures("kirigami")
def test_the_border_shows_what_enter_opens(locale_dir: Path, tools: Path, view: str) -> None:
    add_disk_tools(tools)
    steps = ("Down", "Left", "Down", "Right", NEXT[view], "Tab", "type:partition", "Down", "Menu", "Escape")
    found = states(locale_dir, tools, "en", *steps)
    assert [with_border(state) for state in found] == [
        # In the search field, without any text, Enter opens nothing.
        [],
        [("tools", 0)],
        [("categories", 0)],
        [("categories", 1)],
        # The category stays in colour, without its border: the keyboard is in the tools.
        [("tools", 0)],
        [("tools", 1)],
        [],
        # During a search, Enter opens the first result from the search field.
        [("tools", 0)],
        [("tools", 0)],
        # The keyboard is in the menu.
        [],
        [("tools", 0)],
    ]


@pytest.mark.parametrize("theme", ["Light", "Dark", "Classic"])
def test_every_text_can_be_read(
    locale_dir: Path,
    tools: Path,
    tmp_path: Path,
    plasma: dict[str, str],
    contrast: Callable[[str, str], float],
    luminance: Callable[[str], float],
    view: str,
    theme: str,
) -> None:
    # One tool is installed. "Not installed" shows in all the other entries.
    add_tool(tools, "systemdgenie", "exit 0")
    # In each category, the first entry is selected too: its notice must stay readable.
    names = [category.name for category in CATALOG.categories]
    steps = [step for name in names for step in (f"click:{name}", "measure", "Right", "measure")]
    variables = with_theme(plasma, tmp_path / "home", theme)
    found = states(locale_dir, tools, "en", *steps, variables=variables)[2::2]
    unreadable = []
    entries = set()
    selected = set()
    for state in found:
        for line in lines(state, "categories") + lines(state, "tools"):
            texts, drawn = cast(list[str], line["texts"]), cast(list[tuple[str, str]], line["drawn"])
            entries.add(texts[0])
            if line["selected"]:
                selected.add(texts[0])
            for text, (color, behind) in zip(texts, drawn, strict=True):
                if not line["selected"]:
                    assert (luminance(behind) < 0.2) is (theme == "Dark"), f"{text}: {behind}"
                if contrast(color, behind) < READABLE:
                    unreadable.append((text, color, behind, round(contrast(color, behind), 2)))
        unreadable += [
            (text, *drawn, round(contrast(*drawn), 2))
            for text, drawn in texts_drawn(state)
            if contrast(*drawn) < READABLE
        ]
    assert not unreadable
    # All of them were looked at, and each one of the first lines was selected too.
    assert entries >= {entry.name for entry in CATALOG.entries}
    assert selected >= {category.name for category in CATALOG.categories}
    assert len(selected) == 2 * len(CATALOG.categories)


@pytest.mark.parametrize("theme", ["Light", "Dark"])
def test_every_text_outside_the_lists_can_be_read(
    locale_dir: Path,
    tools: Path,
    tmp_path: Path,
    plasma: dict[str, str],
    contrast: Callable[[str, str], float],
    theme: str,
) -> None:
    add_tool(tools, "dnfdragora", "exit 0")
    add_tool(tools, "drakhardware", "exit 3")
    add_tool(tools, "drakxservices", "exit 0")
    steps = [
        *("measure", "Down", "Return", "measure", "Escape"),
        *("Escape", "type:hardware", "Return", "wait:stopped", "measure"),
        *("type:xyz", "measure", "Escape"),
        *(
            "F10",
            "measure",
            "Down",
            "Return",
            "measure",
            "Escape",
            "F10",
            "Up",
            "Return",
            "measure",
            "Escape",
        ),
        # The window of the tools: its lines, then the one that has a warning.
        *("F10", "Return", "measure", "Escape", "click:System", "right-click:System services", "measure"),
        # The lines above and below the open one are out of the list: they hide nothing.
        *("Escape", "smallest", "F10", "Return", *["Down"] * 4, "Return", "measure"),
    ]
    variables = with_theme(plasma, tmp_path / "home", theme)
    # A choice, for the button that forgets it.
    settings = tmp_path / "home" / ".config" / "arcana" / "settings.json"
    settings.parent.mkdir()
    settings.write_text('{"tools": {"disks": "gparted"}}', encoding="utf-8")
    found = states(locale_dir, tools, "en", *steps, variables=variables)
    band, missing, error, nothing, menu, keys, about, tasks, choices, small = (
        dict(texts_drawn(state)) for step, state in zip(steps, found[1:], strict=True) if step == "measure"
    )
    seen = [band, missing, error, nothing, menu, keys, about, tasks, choices, small]
    read = [(text, *drawn) for part in seen for text, drawn in part.items()]
    assert [(text, *drawn) for text, *drawn in read if contrast(*drawn) < READABLE] == []
    # Each part was there.
    assert {"Search", "Software", "Arcana", "Alternative control center for Mageia"} <= set(band)
    assert {MISSING.format("rpmdrake"), "Install"} <= set(missing)
    assert any("stopped with an error" in text for text in error)
    assert "Nothing found" in nothing
    assert {"Choose the tools...", "Keyboard shortcuts", "Report a problem...", "About Arcana"} <= set(menu)
    assert {"Ctrl+F", "Open the general menu", "Close"} <= set(keys)
    assert {"License: GPL-2.0-or-later", "https://github.com/VertOurs/Arcana", "Close"} <= set(about)
    assert {"Choose the tools", "Date and time", "Not installed", RESET, "Close"} <= set(tasks)
    # The labels, a note and the button of a missing tool. The warning has two parts.
    assert {"Default", "Not installed", "Tool of Mageia", "Install"} <= set(choices)
    assert any("Stopping one at random" in text for text in choices)
    assert {"Choose the tools", "Close"} <= set(small)


@pytest.mark.parametrize(("scale", "size"), [("1", 10), ("2", 10), ("1", 18), ("2", 18)])
@pytest.mark.parametrize("language", ["en", "fr"])
def test_no_text_is_cut_in_the_smallest_window(
    locale_dir: Path,
    tools: Path,
    tmp_path: Path,
    plasma: dict[str, str],
    view: str,
    language: str,
    scale: str,
    size: int,
) -> None:
    add_tool(tools, "dnfdragora", "exit 0")
    categories = len(CATALOG.categories)
    # The categories, with the keyboard: with big letters, the last ones are out of sight at first. Then a
    # message with its button, the menu and its two small windows with a text.
    steps = [
        *("smallest", "Down", "Left", *["Down"] * (categories - 1)),
        *("Right", "Return", "Escape", "Up", "type:xyz", "Escape"),
        *("F10", "Down", "Return", "End", "Escape", "F10", "Up", "Return", "End"),
    ]
    variables = with_letters(plasma, tmp_path / "home", size) | {"QT_SCALE_FACTOR": scale}
    # No tool of the catalog is installed: every line has its longest form.
    found = states(locale_dir, tools, language, *steps, variables=variables)[3:]
    assert [state["size"] for state in found] == [[540, 360]] * len(found)
    assert cut_texts(found) == []
    assert [state["placeholder_cut"] for state in found if state["placeholder_cut"]] == []
    # Nothing is over something else either.
    assert [state["overlaps"] for state in found if state["overlaps"]] == []
    # All of them were looked at: each category once per state, and each entry once.
    by_category = found[:categories]
    assert [len(lines(state, "categories")) for state in by_category] == [categories] * categories
    assert sum(len(lines(state, "tools")) for state in by_category) == len(CATALOG.entries)
    assert sum(bool(state["message"]) for state in found) == 1
    # The small windows can be read to the end with the keyboard.
    dialogs = [zone(state, "dialog") for state in found if state["dialog"]]
    assert [dialog["name"] for dialog in dialogs] == ["shortcutsDialog"] * 2 + ["aboutDialog"] * 2
    for opened, end in (dialogs[:2], dialogs[2:]):
        assert opened["in_sight"][:2] == opened["texts"][:2]
        assert end["in_sight"][-1] == end["texts"][-1]
    # The name of Arcana leaves the place to the categories.
    assert [zone(state, "brand")["texts"] for state in found] == [[]] * len(found)


@pytest.mark.usefixtures("kirigami")
def test_a_click_opens_a_category(locale_dir: Path, tools: Path) -> None:
    state = states(locale_dir, tools, "en", "click:System")[-1]
    assert state["entries"] == SYSTEM
    assert_selected(state, "categories", 3)


@pytest.mark.usefixtures("kirigami")
@pytest.mark.parametrize("key", ["Return", "Enter"])
def test_both_enter_keys_open_a_tool(locale_dir: Path, tools: Path, view: str, key: str) -> None:
    from_list = add_tool(tools, "drakrpm-editmedia", "exit 0")
    from_search = add_tool(tools, "drakboot", "exit 0")
    steps = ("Down", *[NEXT[view]] * 2, key, "Escape", "type:startup", key)
    found = states(locale_dir, tools, "en", *steps)
    assert starts(from_list) == starts(from_search) == 1
    assert found[4]["notifications"] == [opening("drakrpm-editmedia", True)]
    assert found[-1]["notifications"] == [opening("drakrpm-editmedia", True), opening("drakboot", True)]


@pytest.mark.usefixtures("kirigami")
@pytest.mark.parametrize("key", ["Return", "Enter"])
def test_both_enter_keys_go_from_a_category_to_its_tools(locale_dir: Path, tools: Path, key: str) -> None:
    state = states(locale_dir, tools, "en", "Down", "Left", "Down", key)[-1]
    assert (state["focus"], state["entries"]) == ("entryList", NETWORK)


@pytest.mark.usefixtures("kirigami")
def test_the_tab_key_goes_through_the_window(locale_dir: Path, tools: Path, view: str) -> None:
    # Every tool, except the one of the first entry: each other entry with a choice has its menu.
    add_every_tool(tools)
    (tools / "drakrpm").unlink()
    (tools / "emporium").unlink()
    add_installer(tools, "dnfdragora")
    found = states(locale_dir, tools, "en", *["Tab"] * 6, "Down", "Return", *["Shift+Tab"] * 4, "Down")
    first = "Install and remove software"
    # One stop for each list, however long it is.
    stops = ["Search", *BUTTONS, "Software", first, "Search"]
    assert [state["keyboard"] for state in found[:7]] == stops
    # The buttons of a message come between the band and the lists.
    assert found[8]["message"]
    assert [state["keyboard"] for state in found[8:]] == [
        *("Install", *reversed(BUTTONS), "Search"),
        # From the search, the entries: not the message.
        first,
    ]


@pytest.mark.usefixtures("kirigami")
@pytest.mark.parametrize(
    ("steps", "entries"),
    [
        (("click:System",), SYSTEM),
        # The category that was already the current one.
        (("click:Software",), SOFTWARE),
        (("Down", "Left", "Down"), NETWORK),
    ],
)
def test_choosing_a_category_ends_the_search(
    locale_dir: Path, tools: Path, steps: tuple[str, ...], entries: list[str]
) -> None:
    found = states(locale_dir, tools, "en", "type:partition", *steps)
    assert (found[1]["search"], found[1]["entries"]) == ("partition", ["disks"])
    assert (found[-1]["search"], found[-1]["entries"]) == ("", entries)


@pytest.mark.usefixtures("kirigami")
def test_a_new_list_starts_at_its_top(locale_dir: Path, tools: Path) -> None:
    found = states(locale_dir, tools, "en", "Down", "End", "click:System")
    assert [state["current"] for state in found] == [0, 0, len(SOFTWARE) - 1, 0]


@pytest.mark.usefixtures("kirigami")
def test_an_old_message_goes_away_when_a_tool_opens(locale_dir: Path, tools: Path) -> None:
    add_tool(tools, "drakrpm-editmedia", "exit 0")
    add_tool(tools, "system-config-printer", "exit 0")
    steps = ("click:Install and remove software", "click:Software sources")
    printers = ("click:Hardware and disks", "click:Printers")
    _, missing, opened, _, advised = states(locale_dir, tools, "en", *steps, *printers)
    assert "is not installed" in str(missing["message"])
    assert missing["notifications"] == []
    assert opened["message"] == ""
    assert opened["notifications"] == [opening("drakrpm-editmedia", True)]
    # The advice of an entry stays beside the opening: the fake system has no print service that runs.
    assert opening("system-config-printer") in str(advised["notifications"])
    assert str(advised["message"]).startswith("Printing is off on this computer.")
    assert advised["error"] is False


@pytest.mark.usefixtures("kirigami")
def test_the_message_has_a_close_button(locale_dir: Path, tools: Path) -> None:
    _, shown, closed = states(locale_dir, tools, "en", "click:Software sources", "click:Close")
    assert shown["message"]
    assert closed["message"] == ""


def add_installer(tools: Path, name: str, *installs: str) -> Path:
    """Add a fake dnfdragora or Emporium that installs tools, and return the file with its arguments."""
    arguments = tools.parent / f"{name}.arguments"
    adds = [f"echo '#!/bin/sh' > '{tools / tool}'; /bin/chmod +x '{tools / tool}'" for tool in installs]
    add_tool(tools, name, "\n".join([f"echo \"$@\" > '{arguments}'", *adds]))
    return arguments


@pytest.mark.usefixtures("kirigami")
def test_no_install_button_without_an_installer(locale_dir: Path, tools: Path) -> None:
    state = states(locale_dir, tools, "en", "click:Software sources")[-1]
    assert [name for name, _ in cast(list[list[str]], state["buttons"])] == ["Close"]


@pytest.mark.usefixtures("kirigami")
@pytest.mark.parametrize(
    ("installer", "arguments"),
    [
        ("dnfdragora", "--install partitionmanager"),
        ("emporium", "--application appstream:org.kde.partitionmanager.desktop"),
    ],
)
def test_installs_a_missing_tool_with_the_keyboard(
    locale_dir: Path, tools: Path, view: str, installer: str, arguments: str
) -> None:
    said = add_installer(tools, installer, "partitionmanager")
    # Each key that presses a button, without one more test.
    key = "Space" if view == "list" else {"dnfdragora": "Return", "emporium": "Enter"}[installer]
    steps = ("type:partition", "Return", key, "wait-end", "wait:Vous pouvez fermer")
    _, searched, missing, started, installed, opened = states(locale_dir, tools, "fr", *steps)
    assert "Pas installé" in str(lines(searched, "tools")[0]["texts"])
    # The keyboard goes to the button.
    assert ["Installer", "Button"] in cast(list[list[str]], missing["buttons"])
    assert (missing["focus"], missing["button"], missing["keyboard"]) == ("", "Installer", "Installer")
    # Only dnfdragora has a question that the user must answer in its window.
    name, then = {
        "dnfdragora": (
            "dnfdragora",
            "\u00a0: cliquez sur Ok, puis tapez le mot de passe administrateur. L’outil s’ouvrira tout seul.",
        ),
        "emporium": ("Emporium", ", puis l’outil s’ouvrira tout seul."),
    }[installer]
    tool = "L’outil «\u00a0Gestionnaire de partitions de KDE\u00a0»"
    assert (missing["message"], missing["error"]) == (
        f"{tool} n’est pas installé. «\u00a0Installer\u00a0» ouvre {name}{then}",
        False,
    )
    # The button goes away: the keyboard is on the entry.
    assert (started["message"], started["focus"]) == ("", "entryList")
    # The entry is up to date without a new start of Arcana.
    assert "Pas installé" not in str(lines(installed, "tools")[0]["texts"])
    assert (installed["search"], opened["search"]) == ("partition", "partition")
    # It opens by itself. The message stays, the keyboard does not move, and Arcana looks no more.
    assert (opened["message"], opened["error"], opened["focus"]) == (
        f"{tool} est installé et s’ouvre. Un mot de passe peut être demandé. Vous pouvez fermer {name}.",
        False,
        "entryList",
    )
    assert (started["looking"], opened["looking"]) == (True, False)
    assert said.read_text(encoding="utf-8") == f"{arguments}\n"


@pytest.mark.usefixtures("kirigami")
def test_installs_the_entry_of_the_message(locale_dir: Path, tools: Path) -> None:
    said = add_installer(tools, "dnfdragora", "partitionmanager")
    # Not the first entry of the list.
    steps = ("click:Matériel et disques", "click:Disques et partitions", "click:Installer", "wait-end")
    states(locale_dir, tools, "fr", *steps, "wait:Vous pouvez fermer")
    assert said.read_text(encoding="utf-8") == "--install partitionmanager\n"


@pytest.mark.usefixtures("kirigami")
@pytest.mark.parametrize("key", ["Return", "Enter", "Space"])
def test_escape_leaves_the_button_of_the_message(locale_dir: Path, tools: Path, view: str, key: str) -> None:
    add_installer(tools, "dnfdragora")
    steps = ("type:partition", "Down", key, "Escape", key, "Tab", "Escape", "Escape")
    *_, asked, left, _, close, left_again, cleared = states(locale_dir, tools, "en", *steps)
    assert (asked["button"], close["button"]) == ("Install", "Close")
    # From both buttons of the message, back to the line. The search stays, until Escape again.
    for state in (left, left_again):
        assert (state["message"], state["focus"], state["search"]) == ("", "entryList", "partition")
        assert state["keyboard"] == "Disks and partitions"
    assert (cleared["focus"], cleared["search"]) == ("searchField", "")


@pytest.mark.usefixtures("kirigami")
def test_the_keyboard_only_follows_the_keyboard(locale_dir: Path, tools: Path, view: str) -> None:
    """After a click, and without a button "Install", the keyboard stays where it was."""
    steps = ("click:Maintenance", "click:Free up space")
    without = states(locale_dir, tools, "en", "type:partition", "Return")[-1]
    assert (without["button"], without["focus"]) == ("", "searchField")
    add_installer(tools, "dnfdragora")
    state = states(locale_dir, tools, "en", *steps)[-1]
    assert "Install" in str(state["buttons"])
    assert state["button"] == ""


@pytest.mark.usefixtures("kirigami")
def test_an_installation_that_is_cancelled_is_not_an_error(locale_dir: Path, tools: Path) -> None:
    add_installer(tools, "dnfdragora")
    steps = ("click:Maintenance", "click:Free up space", "click:Install", "wait-end")
    found = states(locale_dir, tools, "en", *steps)
    assert found[2]["message"]
    assert (found[-1]["message"], found[-1]["notifications"]) == ("", [opening("dnfdragora")])
    assert found[-1]["ended"] == [["dnfdragora", 0]]
    assert "Not installed" in str(lines(found[-1], "tools")[1]["texts"])
    # The installer may still be open for a user who has a doubt.
    assert found[-1]["looking"]


@pytest.mark.usefixtures("kirigami")
def test_the_list_keeps_its_place_when_a_tool_is_installed(locale_dir: Path, tools: Path, view: str) -> None:
    add_installer(tools, "dnfdragora", "drakboot")
    # A window where the list has more than it can show.
    steps = ("smallest", "click:System", "Right", *["Down"] * 2, "Return", "Space", "wait-end")
    found = states(locale_dir, tools, "en", *steps)
    before, asked, started, installed = found[-4:]
    assert [state["current"] for state in (before, asked, started, installed)] == [2] * 4
    assert (before["place"], asked["button"]) != (0, "")
    assert installed["place"] == before["place"]
    assert "Not installed" not in str(lines(installed, "tools")[2]["texts"])


@pytest.mark.usefixtures("kirigami")
@pytest.mark.parametrize(
    ("language", "placeholder"),
    [
        (
            "en",
            [
                "Nothing found",
                "Sound, appearance and accessibility are in the settings of your desktop.",
            ],
        ),
        (
            "fr",
            [
                "Aucun résultat",
                "Le son, l’apparence et l’accessibilité sont dans les réglages de votre bureau.",
            ],
        ),
    ],
)
def test_says_that_nothing_was_found(
    locale_dir: Path, tools: Path, language: str, placeholder: list[str]
) -> None:
    found = states(locale_dir, tools, language, "smallest", "type:xyz", "Escape")
    assert [state["placeholder"] for state in found] == [[], [], placeholder, []]
    assert found[2]["size"] == [540, 360]
    assert found[2]["placeholder_cut"] == []


@pytest.mark.usefixtures("kirigami")
def test_a_screen_reader_can_read_the_window(locale_dir: Path, tools: Path, view: str) -> None:
    add_tool(tools, "drakrpm-editmedia", "exit 0")
    (state,) = states(locale_dir, tools, "fr")
    readers = cast(dict[str, list[str]], state["readers"])
    assert {name: (reader[0], reader[2]) for name, reader in readers.items()} == {
        "searchField": ("Rechercher", "EditableText"),
        "categoryList": ("Catégories", "List"),
        "entryList": ("Outils", "List"),
    }
    assert lines(state, "categories")[1]["reader"] == ["Réseau et sécurité", ""]
    # What the line shows.
    notice = "Pas installé" if view == "icons" else "Pas installé (paquet Mageia\u00a0: rpmdrake)"
    assert [line["reader"] for line in lines(state, "tools")] == [
        [
            "Installer et supprimer des logiciels",
            f"Trouver, ajouter et supprimer des applications. {notice}",
        ],
        ["Mises à jour", f"Installer les nouvelles versions du système et des applications. {notice}"],
        # Its tool is installed, and has a padlock.
        [
            "Sources de logiciels",
            "Choisir d’où viennent les logiciels et les mises à jour. Demande un mot de passe.",
        ],
    ]


DISKS = "Disks and partitions"
KDE_DISKS, GPARTED, GNOME_DISKS = "KDE Partition Manager", "GParted", "GNOME Disks"
RESET = "Back to the default choices"
ABOUT = (
    f"Arcana {__version__}. Alternative control center for Mageia. Arcana is an unofficial project, not made "
    "by Mageia. Author: VertOurs. License: GPL-2.0-or-later"
)


def menu(state: dict[str, object]) -> list[str]:
    """The lines of the open menu: "(x)" before the tool that opens now, "-" before what cannot be chosen."""
    found = cast(list[tuple[str, bool, bool]], state["menu"])
    return [
        ("(x) " if checked else "") + ("" if enabled else "- ") + text for text, checked, enabled in found
    ]


def choices(state: dict[str, object]) -> list[str]:
    """The tools in the window "Choose the tools": "(x)" before the one that opens now."""
    found = cast(list[tuple[str, str, bool]], zone(state, "dialog").get("choices", []))
    return [("(x) " if checked else "") + name for name, _, checked in found]


def add_disk_tools(tools: Path) -> tuple[Path, Path]:
    """The tool of Plasma for the disks, and the neutral one."""
    return add_tool(tools, "partitionmanager", "exit 0"), add_tool(tools, "gparted", "exit 0")


def was_started(started: Path) -> bool:
    return started.exists()


def has_padlock(line: dict[str, object]) -> bool:
    return PADLOCK in [names[0] for names in cast(list[list[str]], line["icons"])]


@pytest.mark.usefixtures("kirigami")
def test_a_padlock_on_what_asks_for_a_password(locale_dir: Path, tools: Path, view: str) -> None:
    add_tool(tools, "drakxservices", "exit 0")
    add_tool(tools, "systemdgenie", "exit 0")
    services = "Services du système"
    steps = (
        *("click:Système", f"right-click:{services}"),
        *("click:SystemdGenie", "Escape", f"click:{services}", "wait-end"),
    )
    _, before, choosing, _, after, _, last = states(locale_dir, tools, "fr", *steps)

    def locked(state: dict[str, object]) -> list[str]:
        """The entries with a padlock: the screen reader says it of the same ones, once."""
        found = lines(state, "tools")
        times = [str(line["reader"]).count("Demande un mot de passe") for line in found]
        assert times == [int(has_padlock(line)) for line in found]
        return [cast(list[str], line["texts"])[0] for line in found if has_padlock(line)]

    # The other entries have no tool here, although theirs asks for a password too.
    assert locked(before) == [services]
    # In the window, on each tool that asks for one.
    dialog = zone(choosing, "dialog")
    asking = [name for name, about, _ in cast(list[list[str]], dialog["choices"]) if "mot de passe" in about]
    assert asking == ["drakxservices"]
    assert cast(list[str], dialog["icons"]).count(PADLOCK) == 1
    # It follows the choice.
    assert locked(after) == []
    assert last["notifications"] == ["Ouverture\u00a0: SystemdGenie…"]


@pytest.mark.usefixtures("kirigami")
def test_only_a_screen_reader_hears_of_the_menu_key(locale_dir: Path, tools: Path, view: str) -> None:
    add_disk_tools(tools)
    add_tool(tools, "drakhardware", "exit 0")
    _, state = states(locale_dir, tools, "fr", "click:Matériel et disques")
    hardware, disks, *_ = lines(state, "tools")
    # Only where there is a choice: one tool, or none, has no menu.
    assert disks["reader"] == [
        "Disques et partitions",
        "Créer, redimensionner et supprimer des partitions. Demande un mot de passe. "
        "Touche Menu\u00a0: autres outils.",
    ]
    assert disks["texts"] == [
        "Disques et partitions",
        "Créer, redimensionner et supprimer des partitions.",
    ]
    assert "Touche Menu" not in str(hardware["reader"])


@pytest.mark.usefixtures("kirigami")
def test_prefers_another_tool_with_the_mouse(
    locale_dir: Path, tools: Path, settings: Path, view: str
) -> None:
    default, other = add_disk_tools(tools)
    add_tool(tools, "drakhardware", "exit 0")
    steps = (
        *("click:Hardware and disks", "right-click:Hardware", f"right-click:{DISKS}"),
        *("click:GParted", "click:GNOME Disks", "click:Close"),
        *(f"click:{DISKS}", "wait-end", f"right-click:{DISKS}"),
    )
    found = states(locale_dir, tools, "en", *steps)[2:]
    without, opened, chosen, missing, closed, started, _, again = found
    # An entry with only one tool has nothing to choose, and the right button does not open it.
    assert (without["dialog"], without["notifications"]) == ({}, [])
    # The window opens on the entry, which stays in colour behind it.
    assert zone(opened, "dialog")["name"] == "toolsDialog"
    assert choices(opened) == [f"(x) {KDE_DISKS}", GPARTED, GNOME_DISKS]
    assert_selected(opened, "tools", 1)
    # A tool that is not installed cannot be chosen.
    assert choices(missing) == choices(chosen)
    # Choosing does something at once, and opens nothing.
    assert choices(chosen) == [KDE_DISKS, f"(x) {GPARTED}", GNOME_DISKS]
    assert [DISKS, f"{GPARTED}. Expanded"] in zone(chosen, "dialog")["tasks"]
    assert json.loads(settings.read_text(encoding="utf-8")) == {"tools": {"disks": "gparted"}}
    # The keyboard goes back to the entry.
    assert (closed["dialog"], closed["focus"], closed["current"]) == ({}, "entryList", 1)
    assert [state["notifications"] for state in found[:5]] == [[]] * 5
    # Without a new start of Arcana.
    assert started["notifications"] == [opening("GParted", True)]
    assert starts(other) == 1
    assert not was_started(default)
    assert choices(again) == choices(chosen)
    assert {state["message"] for state in found} == {""}


@pytest.mark.usefixtures("kirigami")
@pytest.mark.parametrize("key", ["Menu", "Shift+F10"])
def test_prefers_another_tool_with_the_keyboard_during_a_search(
    locale_dir: Path, tools: Path, settings: Path, view: str, key: str
) -> None:
    default, other = add_disk_tools(tools)
    steps = (
        *("type:partition", "Down", key, "Escape"),
        *(key, "Down", "Down", "Return", "Escape", "Return", "wait-end"),
        *(key, "Down", "Space", "Escape", "Return", "wait-end"),
    )
    found = states(locale_dir, tools, "en", *steps)
    opened, closed = found[3:5]
    assert choices(opened) == [f"(x) {KDE_DISKS}", GPARTED, GNOME_DISKS]
    assert_selected(opened, "tools", 0)
    # The keyboard is on the line of the entry. Escape closes the window only: the search stays, and the
    # keyboard goes back to the entry.
    assert opened["keyboard"] == DISKS
    for state in (closed, found[9], found[15]):
        assert state["dialog"] == {}
        assert [state[name] for name in ("search", "focus", "current")] == ["partition", "entryList", 0]
        assert state["entries"] == ["disks"]
    # The second tool, then Enter on the entry.
    assert (choices(found[8]), found[8]["keyboard"]) == (
        [KDE_DISKS, f"(x) {GPARTED}", GNOME_DISKS],
        GPARTED,
    )
    assert found[10]["notifications"] == [opening("GParted", True)]
    # The first one again: it is the default one, and the choice is forgotten.
    assert choices(found[12]) == choices(found[8])
    assert choices(found[14]) == choices(opened)
    assert json.loads(settings.read_text(encoding="utf-8")) == {"tools": {}}
    assert found[-1]["notifications"] == [opening("GParted", True), opening("KDE Partition Manager", True)]
    assert starts(default) == starts(other) == 1
    assert {state["message"] for state in found} == {""}


@pytest.mark.usefixtures("kirigami")
def test_the_keyboard_reaches_everything_in_the_window_of_the_tools(
    locale_dir: Path, tools: Path, settings: Path
) -> None:
    """The arrows go to the same places as the Tab key, in the same order, and all around."""
    add_disk_tools(tools)
    add_installer(tools, "dnfdragora")
    settings.parent.mkdir(parents=True)
    settings.write_text('{"tools": {"disks": "gparted"}, "view": "list"}', encoding="utf-8")
    steps = ("type:partition", "Down", "Menu")
    names = [name for name, _ in zone(states(locale_dir, tools, "en", *steps)[-1], "dialog")["tasks"]]
    assert len(names) == 11
    line = names.index(DISKS)
    about = "Changing the tool is safe. Changing a disk can erase data: make a backup first."
    intro = "For each task, Arcana opens the tool chosen for your desktop. You can take another one here."
    stops = [
        # After the line that is open: its tools, the button of the one that is missing, what to know.
        *(KDE_DISKS, GPARTED, GNOME_DISKS, "Install", about, *names[line + 1 :]),
        *(RESET, "Close", intro, *names[: line + 1]),
    ]
    around = [*["Down"] * len(stops), *["Tab"] * len(stops), *["Up"] * len(stops)]
    after = ["Escape", "F10", "Return", "Down", "Return", "Return"]
    found = states(locale_dir, tools, "en", *steps, *around, *after)[4:]
    visited = [state["keyboard"] for state in found[: len(around)]]
    assert visited == [*stops, *stops, *stops[-2::-1], stops[-1]]
    # From the general menu, every line is closed. Enter opens one, and closes it.
    left, _, opened, first, unfolded, folded = found[len(around) :]
    assert (left["focus"], opened["keyboard"], first["keyboard"]) == ("entryList", intro, names[0])
    assert (choices(opened), choices(folded)) == ([], [])
    assert len(choices(unfolded)) > 1


@pytest.mark.usefixtures("kirigami")
def test_goes_back_to_the_default_choices(locale_dir: Path, tools: Path, settings: Path) -> None:
    add_disk_tools(tools)
    settings.parent.mkdir(parents=True)
    settings.write_text('{"tools": {"disks": "gparted"}, "view": "list"}', encoding="utf-8")
    steps = ("F10", "Return", f"click:{DISKS}", f"click:{RESET}", "Return", "Return", "Return")
    found = states(locale_dir, tools, "en", *steps)
    before, after, closed, _, again = found[3], found[4], *found[5:]
    assert choices(before) == [KDE_DISKS, f"(x) {GPARTED}", GNOME_DISKS]
    assert zone(before, "dialog")["actions"] == [[RESET, True], ["Close", True]]
    assert choices(after) == [f"(x) {KDE_DISKS}", GPARTED, GNOME_DISKS]
    # Nothing is left to forget: the keyboard is on the next button.
    assert (zone(after, "dialog")["actions"], after["keyboard"]) == (
        [[RESET, False], ["Close", True]],
        "Close",
    )
    assert json.loads(settings.read_text(encoding="utf-8")) == {"tools": {}, "view": "list"}
    # Closed with this button: back to the general menu, and the window has no open line.
    assert (closed["dialog"], closed["keyboard"]) == ({}, "General menu")
    assert (zone(again, "dialog")["name"], choices(again)) == ("toolsDialog", [])


@pytest.mark.usefixtures("kirigami")
@pytest.mark.parametrize("key", ["click:Install", "Space", "Return"])
def test_installs_the_tool_that_the_user_would_like(
    locale_dir: Path, tools: Path, settings: Path, key: str
) -> None:
    baobab = add_tool(tools, "baobab", "exit 0")
    said = add_installer(tools, "dnfdragora", "filelight")
    steps = ("type:clean", "Down", "Menu", "Down", "Tab", key, "look", "wait:is installed", "Escape")
    found = states(locale_dir, tools, "en", *steps)
    asked, _, arrived, closed = found[-4:]
    assert found[5]["keyboard"] == "Install"
    names = ["Filelight", "Disk Usage Analyzer", "BleachBit"]
    assert choices(found[5]) == [names[0], f"(x) {names[1]}", names[2]]
    # The button is about to go away: the keyboard is on the tool.
    assert (asked["keyboard"], asked["notifications"]) == ("Filelight", [opening("dnfdragora")])
    # It is the tool of the entry now. It does not open: the user is choosing.
    message = 'Filelight is installed. It now opens "Free up space".'
    assert (arrived["message"], arrived["error"], arrived["keyboard"]) == (message, False, "Filelight")
    assert choices(arrived) == [f"(x) {names[0]}", *names[1:]]
    assert zone(arrived, "dialog")["choices"][0][1] == "Tool of your desktop. Default"
    assert arrived["ended"] == [["dnfdragora", 0]]
    assert said.read_text(encoding="utf-8") == "--install filelight\n"
    assert not was_started(baobab)
    # The best tool of the desktop is no choice to keep.
    assert json.loads(settings.read_text(encoding="utf-8")) == {"tools": {}}
    assert (closed["message"], closed["looking"]) == ("", False)


@pytest.mark.usefixtures("kirigami")
def test_names_the_package_of_a_missing_tool_without_an_installer(locale_dir: Path, tools: Path) -> None:
    add_tool(tools, "gparted", "exit 0")
    state = states(locale_dir, tools, "fr", "type:partition", "Down", "Menu")[-1]
    dialog = zone(state, "dialog")
    assert [(name, said) for name, said, _ in dialog["choices"]] == [
        (
            "Gestionnaire de partitions de KDE",
            "Outil de votre bureau. Demande un mot de passe. "
            "Pas installé (paquet Mageia\u00a0: partitionmanager)",
        ),
        ("GParted", "Marche sur tous les bureaux. Par défaut. Demande un mot de passe"),
        (
            "Disques (GNOME)",
            "Marche sur tous les bureaux. Pas installé (paquet Mageia\u00a0: gnome-disk-utility)",
        ),
    ]
    assert dialog["actions"] == [["Revenir aux choix par défaut", False], ["Fermer", True]]


@pytest.mark.usefixtures("kirigami")
def test_the_keyboard_is_always_on_something_that_shows(locale_dir: Path, tools: Path, view: str) -> None:
    """A whole visit without a mouse. After each action, the keyboard is where the user expects it."""
    add_disk_tools(tools)
    add_tool(tools, "drakrpm-editmedia", "exit 3")
    add_installer(tools, "dnfdragora", "drakboot")
    missing, disks, sources = "Computer startup", "Disks and partitions", "Software sources"
    updates = "Updates"
    icons, as_list, general = BUTTONS
    visit = [
        # The buttons of the band: the other view and back, the menu and one of its small windows.
        *(("Tab", icons), ("Tab", as_list), ("Return", as_list), ("Shift+Tab", icons), ("Space", icons)),
        *((("Tab", as_list), ("Space", as_list)) if view == "list" else (("Tab", as_list),)),
        *(
            ("Tab", general),
            ("Return", "Choose the tools..."),
            ("Escape", general),
            ("F10", "Choose the tools..."),
        ),
        *(("Up", "About Arcana"), ("Return", ABOUT), ("Escape", general)),
        # Choose a category, open a tool, close its message.
        *(("Tab", "Software"), ("Return", "Install and remove software"), (NEXT[view], updates)),
        (NEXT[view], sources),
        *(("Return", sources), ("wait:stopped", sources)),
        *(("Shift+Tab", "Software"), ("Shift+Tab", "Close"), ("Space", sources)),
        # Search, go to the categories although they do not show the results, and come back.
        *(("Home", "Install and remove software"), ("Up", "Search"), ("type:startup", "Search")),
        *(("Down", missing), ("Left", "Software"), ("Right", missing)),
        # Install a missing tool with the button of its message.
        *(("Return", "Install"), ("Tab", "Close"), ("Escape", missing), ("Return", "Install")),
        *(("Space", missing), ("wait-end", missing)),
        # The window of the tools, a choice, then the window closed.
        *(("Escape", "Search"), ("type:partition", "Search"), ("Down", disks)),
        *(("Menu", disks), ("Down", KDE_DISKS), ("Down", GPARTED), ("Return", GPARTED), ("Escape", disks)),
        *(("Shift+F10", disks), ("Escape", disks)),
        # Enter on a category shows its tools, even during a search.
        *(("Left", "Software"), ("Return", "Install and remove software"), ("Escape", "Search")),
    ]
    found = states(locale_dir, tools, "en", *(step for step, _ in visit))
    assert [(step, state["keyboard"]) for (step, _), state in zip(visit, found[1:], strict=True)] == visit
    assert found[-2]["entries"] == SOFTWARE


@pytest.mark.usefixtures("kirigami")
@pytest.mark.parametrize(
    "way", [("click:View as a list",), ("Tab", "Tab", "Return"), ("Tab", "Tab", "Space")]
)
def test_the_view_is_kept_at_the_next_start(
    locale_dir: Path, tools: Path, settings: Path, way: tuple[str, ...]
) -> None:
    def looks(state: dict[str, object]) -> tuple[object, int]:
        """The view, and how many entries its first row has."""
        tops = [cast(list[float], line["place"])[1] for line in lines(state, "tools")]
        return state["view"], tops.count(min(tops))

    found = states(locale_dir, tools, "en", *way)
    assert looks(found[0]) == ("icons", len(SOFTWARE))
    # At once, and without going through the settings.
    assert looks(found[-1]) == ("list", 1)
    assert json.loads(settings.read_text(encoding="utf-8")) == {"view": "list"}
    # Arcana was closed. The same settings, a new window, and back to the cards.
    again = states(locale_dir, tools, "en", "click:View as icons")
    assert [looks(state) for state in again] == [("list", 1), ("icons", 3)]
    assert [looks(state) for state in states(locale_dir, tools, "en")] == [("icons", 3)]


@pytest.mark.usefixtures("kirigami")
def test_a_change_of_view_keeps_the_entry_and_the_search(locale_dir: Path, tools: Path) -> None:
    steps = ("type:s", "Down", "End", "click:View as a list", "Down", "click:View as icons")
    found = states(locale_dir, tools, "en", *steps)[3:]
    assert [state["search"] for state in found] == ["s"] * 4
    # The last result. The keyboard stays on it.
    last = len(cast(list[str], found[0]["entries"])) - 1
    assert last > 4
    assert places(found) == [("entryList", last)] * 4
    # In a small window, the entry is brought back in sight.
    steps = ("smallest", "click:System", "Right", "End", "click:View as a list", "look")
    state = states(locale_dir, tools, "en", *steps)[-1]
    top, height = cast(list[float], lines(state, "tools")[-1]["place"])[1::2]
    assert cast(float, state["place"]) <= top
    # Whole, under the band at the top.
    assert top + height <= cast(float, state["place"]) + 360


@pytest.mark.usefixtures("kirigami")
def test_the_general_menu_opens_in_every_way(locale_dir: Path, tools: Path) -> None:
    names = ["Choose the tools...", "Keyboard shortcuts", "Report a problem...", "About Arcana"]
    ways = [
        ("F10",),
        ("click:General menu",),
        ("Tab", "Tab", "Tab", "Return"),
        ("Tab", "Tab", "Tab", "Space"),
    ]
    for way in ways:
        *_, opened, second, closed = states(locale_dir, tools, "en", *way, "Down", "Escape")
        assert menu(opened) == names
        assert (opened["keyboard"], second["keyboard"]) == tuple(names[:2])
        assert opened["menu_cut"] == []
        # Escape gives the keyboard to the button, and closes nothing else.
        assert (menu(closed), closed["keyboard"]) == ([], "General menu")


@pytest.mark.usefixtures("kirigami")
def test_the_general_menu_leaves_the_search_and_the_tools(locale_dir: Path, tools: Path) -> None:
    add_disk_tools(tools)
    # F10 during a search, then Shift+F10 on an entry: not the menu, the tools of the entry.
    steps = ("type:partition", "F10", "Escape", "Shift+Tab", "Shift+Tab", "Shift+Tab", "Down", "Shift+F10")
    found = states(locale_dir, tools, "en", *steps)
    assert menu(found[2])[0] == "Choose the tools..."
    assert {state["search"] for state in found[1:]} == {"partition"}
    assert menu(found[-1]) == []
    assert choices(found[-1]) == [f"(x) {KDE_DISKS}", GPARTED, GNOME_DISKS]


@pytest.mark.usefixtures("kirigami")
def test_reports_a_problem_in_the_browser(locale_dir: Path, tools: Path) -> None:
    state = states(locale_dir, tools, "en", "F10", "Down", "Down", "Return")[-1]
    assert state["pages"] == ["https://github.com/VertOurs/Arcana/issues"]
    assert (state["message"], state["keyboard"]) == ("", "General menu")


@pytest.mark.usefixtures("kirigami")
def test_says_that_no_browser_opened(locale_dir: Path, tools: Path) -> None:
    # Not states(): this Qt, without a desktop, also says that it opens nothing.
    result = probe(locale_dir, tools, "en", "no-browser", "F10", "Down", "Down", "Return")
    state = json.loads(result.stdout.splitlines()[-1])
    address = "https://github.com/VertOurs/Arcana/issues"
    assert (state["message"], state["error"]) == (f"No browser could open this page: {address}", True)


@pytest.mark.usefixtures("kirigami")
@pytest.mark.parametrize(
    ("language", "about"),
    [
        (
            "en",
            [
                "Alternative control center for Mageia",
                "Arcana is an unofficial project, not made by Mageia.",
                "Author: VertOurs",
                "License: GPL-2.0-or-later",
            ],
        ),
        (
            "fr",
            [
                "Centre de contrôle alternatif pour Mageia",
                "Arcana est un projet non officiel, qui n’est pas réalisé par Mageia.",
                "Auteur\u00a0: VertOurs",
                "Licence\u00a0: GPL-2.0-or-later",
            ],
        ),
    ],
)
def test_says_what_arcana_is(locale_dir: Path, tools: Path, language: str, about: list[str]) -> None:
    steps = ("F10", "Up", "Return", "Tab", "Return", "Tab", "Return")
    *_, opened, address, page, close, closed = states(locale_dir, tools, language, *steps)
    # The version that "arcana --version" gives.
    assert zone(opened, "dialog")["texts"][1:] == [f"Arcana {__version__}", *about]
    # What a screen reader says of it: the same, and nothing else.
    spoken = str(opened["keyboard"])
    assert [text for text in about if text.removesuffix(".") not in spoken] == []
    assert address["keyboard"] == "https://github.com/VertOurs/Arcana"
    assert page["pages"] == ["https://github.com/VertOurs/Arcana"]
    assert close["dialog"]
    assert (closed["dialog"], close["keyboard"] in ("Close", "Fermer")) == ({}, True)


@pytest.mark.usefixtures("kirigami")
def test_the_name_of_arcana_is_under_the_categories_when_there_is_room(locale_dir: Path, tools: Path) -> None:
    # Fewer and fewer rows of pixels: the name goes away before a category has to move.
    sizes = [f"size:1044x{height}" for height in range(640, 360, -40)]
    found = states(locale_dir, tools, "en", *sizes)
    shown = [zone(state, "brand")["texts"] for state in found]
    assert shown[0] == ["Arcana", "Alternative control center for Mageia"]
    assert shown[-1] == []
    assert [state["overlaps"] for state in found] == [[]] * len(found)
    assert cut_texts(found) == []


@pytest.mark.usefixtures("kirigami")
def test_the_choice_is_still_there_at_the_next_start(locale_dir: Path, tools: Path, settings: Path) -> None:
    _, other = add_disk_tools(tools)
    states(locale_dir, tools, "en", "click:Hardware and disks", f"right-click:{DISKS}", "click:GParted")
    # Arcana was closed. The same settings, a new window.
    steps = ("type:partition", "Down", "Menu", "Escape", "Return", "wait-end")
    found = states(locale_dir, tools, "en", *steps)
    assert choices(found[3]) == [KDE_DISKS, f"(x) {GPARTED}", GNOME_DISKS]
    assert found[-1]["notifications"] == [opening("GParted", True)]
    assert starts(other) == 1


@pytest.mark.usefixtures("kirigami")
def test_a_preferred_tool_that_was_removed_leaves_the_default_one(
    locale_dir: Path, tools: Path, settings: Path
) -> None:
    default = add_tool(tools, "partitionmanager", "exit 0")
    add_tool(tools, "gnome-disks", "exit 0")
    settings.parent.mkdir(parents=True)
    written = '{"tools": {"disks": "gparted"}}'
    settings.write_text(written, encoding="utf-8")
    steps = ("type:partition", "Down", "Menu", "Escape", "Return", "wait-end")
    found = states(locale_dir, tools, "en", *steps)
    # GParted is not there, and the user can still forget it.
    assert choices(found[3]) == [f"(x) {KDE_DISKS}", GPARTED, GNOME_DISKS]
    assert zone(found[3], "dialog")["actions"][0] == [RESET, True]
    assert found[-1]["notifications"] == [opening("KDE Partition Manager", True)]
    assert starts(default) == 1
    assert {state["message"] for state in found} == {""}
    # The choice stays written: it serves again when GParted comes back.
    assert settings.read_text(encoding="utf-8") == written


@pytest.mark.usefixtures("kirigami")
@pytest.mark.parametrize("content", [b"{", b"\xff", b"[1, 2]", b'{"tools": {"disks": ["gparted"]}}'])
def test_a_damaged_file_of_settings_is_not_an_error(
    locale_dir: Path, tools: Path, settings: Path, content: bytes
) -> None:
    _, other = add_disk_tools(tools)
    settings.parent.mkdir(parents=True)
    settings.write_bytes(content)
    steps = ("type:partition", "Down", "Menu", "Escape", "Return", "wait-end")
    found = states(locale_dir, tools, "en", *steps)
    assert choices(found[3]) == [f"(x) {KDE_DISKS}", GPARTED, GNOME_DISKS]
    assert found[-1]["notifications"] == [opening("KDE Partition Manager", True)]
    assert {state["message"] for state in found} == {""}
    assert not was_started(other)
    assert settings.read_bytes() == content


def test_says_why_a_choice_was_not_saved(
    locale_dir: Path, tools: Path, settings: Path, kirigami: None, require: Callable[[bool, str], None]
) -> None:
    require(os.geteuid() != 0, "test of a folder that cannot be written: the administrator writes everywhere")
    default, other = add_disk_tools(tools)
    settings.parent.parent.mkdir()
    settings.parent.parent.chmod(0o500)
    steps = ("type:partition", "Down", "Menu", "Down", "Down", "Return", "Escape", "Return", "wait-end")
    try:
        found = states(locale_dir, tools, "fr", *steps)
    finally:
        settings.parent.parent.chmod(0o700)
    # Said in the window of the tools. The mark is still on the default tool, which opens.
    reason = "Votre choix n’a pas pu être enregistré. Raison donnée par le système\u00a0: Permission denied"
    assert [state["message"] for state in found] == [""] * 6 + [reason] + [""] * 3
    assert found[6]["error"]
    names = ["(x) Gestionnaire de partitions de KDE", "GParted", "Disques (GNOME)"]
    assert choices(found[5]) == choices(found[6]) == names
    assert found[-1]["notifications"] == [
        "Ouverture\u00a0: Gestionnaire de partitions de KDE… Un mot de passe peut être demandé."
    ]
    assert starts(default) == 1
    assert not was_started(other)
    assert not settings.parent.exists()


@pytest.mark.parametrize("theme", ["Light", "Dark"])
def test_the_icons_of_the_band_have_the_colour_of_the_text(
    locale_dir: Path,
    tools: Path,
    tmp_path: Path,
    plasma: dict[str, str],
    contrast: Callable[[str, str], float],
    theme: str,
) -> None:
    variables = with_theme(plasma, tmp_path / "home", theme)
    state = states(locale_dir, tools, "en", "Down", "measure", variables=variables)[-1]
    band = zone(state, "band")
    text, _ = cast(list[tuple[str, str]], band["drawn"])[-1]
    # After the magnifying glass: the two views, the first one is down, and the menu.
    icons = cast(list[tuple[str, str]], band["icon_drawn"])[-3:]
    for icon, behind in icons:
        # Dark on the blue of the button that is down could not be read.
        assert contrast(icon, text) < 1.1, (icon, text)
        assert contrast(icon, behind) > VISIBLE


@pytest.mark.parametrize("theme", ["Light", "Dark"])
# The symbolic icons of Adwaita keep the grey of their file when nobody gives them a colour.
@pytest.mark.parametrize("icons", ["breeze", "Adwaita"])
def test_every_symbolic_icon_has_the_colour_of_the_text(
    locale_dir: Path,
    tools: Path,
    desktop: Desktop,
    require: Callable[[bool, str], None],
    contrast: Callable[[str, str], float],
    theme: str,
    icons: str,
) -> None:
    require(Path("/usr/share/icons", icons).is_dir(), f"test of the icons: {icons} is not installed")
    # Kirigami colours a mask in a shader, which the software backend of Qt Quick does not run: this
    # test needs OpenGL, the one of Mesa without a graphics card, and so a real window.
    kept = {name: value for name, value in desktop.environment.items() if name != "QT_QUICK_BACKEND"}
    variables = with_theme(kept, tools.parent / "colours", theme, icons)
    variables.pop("QT_QUICK_BACKEND")
    variables |= {"LIBGL_ALWAYS_SOFTWARE": "1", "PATH": str(tools)}
    result = probe(locale_dir, tools, "en", "measure", "F10", "Return", "measure", variables=variables)
    assert result.returncode == 0, result.stderr
    _, state, _, _, choosing = map(json.loads, result.stdout.splitlines())
    # The three buttons of the band.
    band = zone(state, "band")
    text, _ = cast(list[tuple[str, str]], band["drawn"])[-1]
    buttons = cast(list[tuple[str, str]], band["icon_drawn"])[-3:]
    assert [icon for icon, _ in buttons if contrast(icon, text) >= 1.1] == []
    # The first line is selected and has its star, the others are not.
    for number, line in enumerate(lines(state, "categories")):
        ((text, behind),) = cast(list[tuple[str, str]], line["drawn"])
        icons_drawn = cast(list[tuple[str, str]], line["icon_drawn"])
        assert len(icons_drawn) == (2 if number == 0 else 1)
        for icon, behind_icon in icons_drawn:
            assert behind_icon == behind
            assert contrast(icon, text) < 1.1, (line["texts"], icon, text)
    # The arrows of the window of the tools, the ones that are in sight.
    dialog = zone(choosing, "dialog")
    text, _ = dialog["drawn"][0]
    arrows = [
        drawn
        for name, drawn in zip(dialog["icons"], dialog["icon_drawn"], strict=True)
        if name == "go-down-symbolic" and drawn
    ]
    assert len(arrows) > 3
    # Thin lines: a little of what is behind stays in their colour.
    assert [icon for icon, _ in arrows if contrast(icon, text) >= 1.4] == []


@pytest.mark.parametrize(
    ("language", "scale", "size", "installer"),
    [
        ("en", "1", 10, "dnfdragora"),
        ("fr", "1", 18, "dnfdragora"),
        # Without an installer, a missing tool has a longer label, and no button.
        ("en", "2", 18, ""),
        ("fr", "2", 10, ""),
    ],
)
def test_nothing_is_cut_in_the_window_of_the_tools(
    locale_dir: Path,
    tools: Path,
    tmp_path: Path,
    plasma: dict[str, str],
    settings: Path,
    monkeypatch: pytest.MonkeyPatch,
    language: str,
    scale: str,
    size: int,
    installer: str,
) -> None:
    if installer:
        add_installer(tools, installer)
    # In each entry the last tool, which is not the default one.
    for tool in {entry.alternatives[-1].command[0] for entry in CATALOG.entries}:
        add_tool(tools, tool, "exit 0")
    # The test finds the same tools as the window.
    monkeypatch.setenv("PATH", str(tools))
    monkeypatch.setattr(selection, "ROOT", tools.parent / "root")
    tasks = ControlCenter(CATALOG, load_translations(locale_dir, [language]), ["KDE"], settings).tasks()
    steps = ["smallest", "F10", "Return"]
    stops = 0
    for task in tasks:
        # To the next line, which opens and closes the other one, then through its tools.
        steps += ["Down"] * (stops + 1) + ["Return"]
        stops = len(task.tools) + sum(tool.can_install for tool in task.tools) + 1
    steps += ["Down"] * stops
    variables = with_letters(plasma, tmp_path / "home", size) | {"QT_SCALE_FACTOR": scale}
    found = states(locale_dir, tools, language, *steps, variables=variables)[3:]
    assert {tuple(cast(list[int], state["size"])) for state in found} == {(540, 360)}
    assert cut_texts(found) == []
    assert [state["overlaps"] for state in found if state["overlaps"]] == []
    # Every line was open once.
    expected = [[("(x) " if tool.current else "") + tool.name for tool in task.tools] for task in tasks]
    opened = [choices(state) for step, state in zip(steps[2:], found, strict=True) if step == "Return"]
    assert opened[1:] == expected
    # What the keyboard is on is whole in the window. A button has no text of its own.
    names = {task.name for task in tasks} | {tool.name for task in tasks for tool in task.tools}
    places = [(state["keyboard"], zone(state, "dialog")) for state in found[1:]]
    assert [name for name, dialog in places if name in names and name not in dialog["in_sight"]] == []
    assert names <= {name for name, _ in places}


def test_a_broken_window_gives_a_readable_error(locale_dir: Path, tools: Path, tmp_path: Path) -> None:
    (tmp_path / "Window.qml").write_text("import QtQml\nPart {}\n", encoding="utf-8")
    (tmp_path / "Part.qml").write_text("import org.example.missing\nQtObject {}\n", encoding="utf-8")
    result = probe(locale_dir, tools, "en", qml=tmp_path / "Window.qml")
    assert result.returncode == 1
    assert result.stdout == ""
    message, cause = result.stderr.splitlines()[-2:]
    assert "could not open its window" in message
    # The origin of the problem, not its consequence ("Type Part unavailable").
    assert cause.startswith("Cause given by Qt: ")
    assert cause.endswith('Part.qml:1:1: module "org.example.missing" is not installed')
