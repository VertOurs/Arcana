# SPDX-License-Identifier: GPL-2.0-or-later
"""Tests of the window. They need Kirigami, which only exists as a system package (ADR 0007).

The tools are fake commands, alone in the PATH of the application.
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
import time
from collections.abc import Callable, Mapping
from pathlib import Path
from typing import TYPE_CHECKING, cast

import pytest
from PySide6.QtCore import QLibraryInfo

from arcana.core import selection
from arcana.core.catalog import load_catalog
from arcana.core.i18n import load_translations
from arcana.core.selection import is_shown, offered
from arcana.ui.application import MAIN_QML

if TYPE_CHECKING:
    from tests.ui.conftest import Desktop

CATALOG = load_catalog()
# The entries of two categories, on Plasma
# The entries of a category on Plasma, in the order of the catalog.
NETWORK, SYSTEM = (
    [entry.id for entry in CATALOG.entries if entry.category == category and is_shown(entry, ["KDE"])]
    for category in ("network", "system")
)
PROBE = Path(__file__).with_name("window_probe.py")
# Said by the system of the CI to every Qt program. Everything else is a warning about Arcana.
HARMLESS = {
    # No graphics card.
    "Warning: fallback to QtQuick software backend.",
    # KColorScheme of KDE: a new account has chosen no colours yet.
    'Could not find color scheme "Breeze" falling back to BreezeLight',
}
# The least contrast of a small text with what is behind it (WCAG 2.2, 1.4.3).
READABLE = 4.5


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
    settings.mkdir(parents=True)
    settings.joinpath("kdeglobals").write_text(chosen + colors, encoding="utf-8")
    return plasma | {"HOME": str(home), "XDG_CONFIG_HOME": str(settings), "QT_QUICK_BACKEND": "software"}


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
        "focus": "searchField",
        "search": "",
        "entries": ["install-software", "software-sources"],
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


@pytest.mark.usefixtures("kirigami")
def test_moves_with_the_arrows(locale_dir: Path, tools: Path) -> None:
    steps = ("Down", "Down", "Left", "Down", "Right", "Up")
    found = states(locale_dir, tools, "en", *steps)
    assert [(state["focus"], state["entries"], state["current"]) for state in found[1:]] == [
        ("entryList", ["install-software", "software-sources"], 0),
        ("entryList", ["install-software", "software-sources"], 1),
        ("categoryList", ["install-software", "software-sources"], 1),
        ("categoryList", NETWORK, 0),
        ("entryList", NETWORK, 0),
        ("searchField", NETWORK, 0),
    ]


@pytest.mark.usefixtures("kirigami")
def test_searches_opens_and_clears_with_the_keyboard(locale_dir: Path, tools: Path) -> None:
    started = add_tool(tools, "drakboot", "exit 0")
    # Enter does nothing before a search. The accent of "démarrage" is left out.
    found = states(locale_dir, tools, "fr", "Return", "type:DEMARRAGE", "Return", "Escape", "type:xyz")
    assert [(state["search"], state["entries"]) for state in found[1:]] == [
        ("", ["install-software", "software-sources"]),
        ("DEMARRAGE", ["startup", "old-kernels", "login-screen"]),
        ("DEMARRAGE", ["startup", "old-kernels", "login-screen"]),
        ("", ["install-software", "software-sources"]),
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
def test_a_click_on_a_missing_tool_names_its_package(locale_dir: Path, tools: Path) -> None:
    _, state = states(locale_dir, tools, "fr", "click:Installer et supprimer des logiciels")
    message = "rpmdrake n’est pas installé. Le paquet Mageia à installer est\u00a0: rpmdrake"
    assert state["message"] == message


@pytest.mark.usefixtures("kirigami")
def test_shows_the_error_of_a_tool(locale_dir: Path, tools: Path) -> None:
    add_tool(tools, "systemsettings", "exit 3")
    add_module(tools, "/usr/lib*/qt6/plugins/plasma/kcms/systemsettings_qwidgets/kcm_clock.so")
    found = states(locale_dir, tools, "en", "type:clock", "Return", "wait:stopped", "Escape")
    expected = "Plasma System Settings stopped with an error (status 3). "
    expected += "To see the details, run this command in a terminal: systemsettings kcm_clock"
    assert [state["message"] for state in found] == ["", "", expected, expected, ""]


@pytest.mark.usefixtures("kirigami")
@pytest.mark.parametrize("status", [126, 127])
def test_a_closed_password_window_is_not_an_error(locale_dir: Path, tools: Path, status: int) -> None:
    add_tool(tools, "drakhardware", f"exit {status}")
    said = "HardDrake n’a pas été ouvert."
    found = states(locale_dir, tools, "fr", "type:périphériques", "Return", f"wait:{said}")
    assert found[-1]["notifications"] == ["Ouverture\u00a0: HardDrake…", said]
    assert {state["message"] for state in found} == {""}


@pytest.mark.usefixtures("kirigami")
def test_shows_every_category(locale_dir: Path, tools: Path) -> None:
    (state,) = states(locale_dir, tools, "en")
    found = lines(state, "categories")
    assert [line["texts"] for line in found] == [[category.name] for category in CATALOG.categories]
    icons = [cast(list[list[str]], line["icons"]) for line in found]
    assert [[name for name, _ in line] for line in icons] == [
        [category.icon] for category in CATALOG.categories
    ]


@pytest.mark.parametrize("theme", ["breeze", "breeze-dark"])
def test_every_icon_is_in_breeze(require: Callable[[bool, str], None], theme: str) -> None:
    folder = Path("/usr/share/icons") / theme
    require(folder.is_dir(), "test of the icons: breeze-icons is not installed")
    files = {file.stem: file.resolve() for file in sorted(folder.glob("*/*/*.svg"))}
    # The exact names: Breeze replaces a missing "-symbolic" by the icon in colour.
    assert {item.icon for item in CATALOG.categories} | {item.icon for item in CATALOG.entries} <= set(files)
    # Two names can be the same picture: no line may look like another one of its list.
    files |= {file.stem: file.resolve() for file in folder.glob("*/32/*.svg")}
    lists = [[item.icon for item in CATALOG.categories]]
    lists += [
        [item.icon for item in CATALOG.entries if item.category == name.id] for name in CATALOG.categories
    ]
    assert [icons for icons in lists if len({files[icon] for icon in icons}) < len(icons)] == []


@pytest.mark.usefixtures("kirigami")
def test_shows_what_an_entry_is(locale_dir: Path, tools: Path) -> None:
    add_tool(tools, "drakrpm-editmedia", "exit 0")
    (state,) = states(locale_dir, tools, "en")
    missing, installed = lines(state, "tools")
    first, second = CATALOG.entries[:2]
    notice = "Not installed (Mageia package: rpmdrake)"
    assert missing["texts"] == [first.name, first.description, notice]
    assert installed["texts"] == [second.name, second.description]
    # Each icon has a spare one, for the themes that miss it.
    assert missing["icons"] == [[first.icon, "preferences-system"]]
    assert installed["icons"] == [[second.icon, "preferences-system"]]


@pytest.mark.usefixtures("kirigami")
def test_the_selected_lines_can_be_seen(locale_dir: Path, tools: Path) -> None:
    steps = ("Down", "Down", "Left", "Down", "Right", "Up", "type:s")
    found = states(locale_dir, tools, "en", *steps)
    # The current entry shows only in the list that has the keyboard, or during a search.
    expected: list[tuple[list[int], list[int]]] = [
        ([0], []),
        ([0], [0]),
        ([0], [1]),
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
def test_the_border_shows_what_enter_opens(locale_dir: Path, tools: Path) -> None:
    add_disk_tools(tools)
    steps = ("Down", "Left", "Down", "Right", "Down", "Tab", "type:partition", "Down", "Menu", "Escape")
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
    assert not unreadable
    # All of them were looked at, and each one of the first lines was selected too.
    assert entries >= {entry.name for entry in CATALOG.entries}
    assert selected >= {category.name for category in CATALOG.categories}
    assert len(selected) == 2 * len(CATALOG.categories)


@pytest.mark.parametrize("scale", ["1", "2"])
@pytest.mark.parametrize("language", ["en", "fr"])
def test_no_text_is_cut_in_the_smallest_window(
    locale_dir: Path, tools: Path, plasma: dict[str, str], language: str, scale: str
) -> None:
    names = [load_translations(locale_dir, [language]).gettext(item.name) for item in CATALOG.categories]
    steps = ["smallest", *(f"click:{name}" for name in names)]
    # No tool is installed: every line has its longest form.
    found = states(locale_dir, tools, language, *steps, variables=plasma | {"QT_SCALE_FACTOR": scale})[2:]
    assert [state["size"] for state in found] == [[540, 360]] * len(names)
    every_line = [line for state in found for line in lines(state, "categories") + lines(state, "tools")]
    assert [text for line in every_line for text in cast(list[str], line["cut"])] == []
    # All of them were looked at: each category once per state, and each entry once.
    assert len(every_line) == len(names) ** 2 + len(CATALOG.entries)


@pytest.mark.usefixtures("kirigami")
def test_a_click_opens_a_category(locale_dir: Path, tools: Path) -> None:
    state = states(locale_dir, tools, "en", "click:System")[-1]
    assert state["entries"] == SYSTEM
    assert_selected(state, "categories", 3)


@pytest.mark.usefixtures("kirigami")
@pytest.mark.parametrize("key", ["Return", "Enter"])
def test_both_enter_keys_open_a_tool(locale_dir: Path, tools: Path, key: str) -> None:
    from_list = add_tool(tools, "drakrpm-editmedia", "exit 0")
    from_search = add_tool(tools, "drakboot", "exit 0")
    found = states(locale_dir, tools, "en", "Down", "Down", key, "Escape", "type:startup", key)
    assert starts(from_list) == starts(from_search) == 1
    assert found[3]["notifications"] == ["Opening drakrpm-editmedia..."]
    assert found[-1]["notifications"] == ["Opening drakrpm-editmedia...", "Opening drakboot..."]


@pytest.mark.usefixtures("kirigami")
@pytest.mark.parametrize("key", ["Return", "Enter"])
def test_both_enter_keys_go_from_a_category_to_its_tools(locale_dir: Path, tools: Path, key: str) -> None:
    state = states(locale_dir, tools, "en", "Tab", "Down", key)[-1]
    assert (state["focus"], state["entries"]) == ("entryList", NETWORK)


@pytest.mark.usefixtures("kirigami")
def test_the_tab_key_goes_through_the_window(locale_dir: Path, tools: Path) -> None:
    found = states(locale_dir, tools, "en", "Tab", "Tab", "Tab")
    zones = ["searchField", "categoryList", "entryList", "searchField"]
    assert [state["focus"] for state in found] == zones


@pytest.mark.usefixtures("kirigami")
@pytest.mark.parametrize(
    ("steps", "entries"),
    [
        (("click:System",), SYSTEM),
        # The category that was already the current one.
        (("click:Software",), ["install-software", "software-sources"]),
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
    found = states(locale_dir, tools, "en", "Down", "Down", "click:System")
    assert [state["current"] for state in found] == [0, 0, 1, 0]


@pytest.mark.usefixtures("kirigami")
def test_an_old_message_goes_away_when_a_tool_opens(locale_dir: Path, tools: Path) -> None:
    add_tool(tools, "drakrpm-editmedia", "exit 0")
    steps = ("click:Install and remove software", "click:Software sources")
    _, missing, opened = states(locale_dir, tools, "en", *steps)
    assert "is not installed" in str(missing["message"])
    assert missing["notifications"] == []
    assert opened["message"] == ""
    assert opened["notifications"] == ["Opening drakrpm-editmedia..."]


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
    locale_dir: Path, tools: Path, installer: str, arguments: str
) -> None:
    said = add_installer(tools, installer, "partitionmanager")
    steps = ("type:partition", "Return", "Space", "wait-end", "Return")
    _, searched, missing, started, installed, opened = states(locale_dir, tools, "fr", *steps)
    assert "Pas installé" in str(lines(searched, "tools")[0]["texts"])
    # The keyboard goes to the button.
    assert ["Installer", "Button"] in cast(list[list[str]], missing["buttons"])
    assert (missing["focus"], missing["button"], missing["keyboard"]) == ("", "Installer", "Installer")
    # The button goes away: the keyboard is on the entry.
    assert (started["message"], started["focus"]) == ("", "entryList")
    # The entry is up to date without a new start of Arcana, and nothing is said about it.
    assert "Pas installé" not in str(lines(installed, "tools")[0]["texts"])
    assert (installed["message"], installed["search"]) == ("", "partition")
    assert "Ouverture\u00a0: Gestionnaire de partitions de KDE…" in cast(list[str], opened["notifications"])
    assert said.read_text(encoding="utf-8") == f"{arguments}\n"


@pytest.mark.usefixtures("kirigami")
@pytest.mark.parametrize("key", ["Return", "Enter", "Space"])
def test_escape_leaves_the_button_of_the_message(locale_dir: Path, tools: Path, key: str) -> None:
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
def test_the_keyboard_only_follows_the_keyboard(locale_dir: Path, tools: Path) -> None:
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
    assert (found[-1]["message"], found[-1]["notifications"]) == ("", ["Opening dnfdragora..."])
    assert found[-1]["ended"] == [["dnfdragora", 0]]
    assert "Not installed" in str(lines(found[-1], "tools")[1]["texts"])


@pytest.mark.usefixtures("kirigami")
def test_the_list_keeps_its_place_when_a_tool_is_installed(locale_dir: Path, tools: Path) -> None:
    add_installer(tools, "dnfdragora", "drakboot")
    steps = ("click:System", "click:Computer startup", "click:Install", "wait-end")
    found = states(locale_dir, tools, "en", *steps)
    assert [state["current"] for state in found[2:]] == [2, 2, 2]
    assert found[-1]["place"] == found[2]["place"]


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
def test_a_screen_reader_can_read_the_window(locale_dir: Path, tools: Path) -> None:
    add_tool(tools, "drakrpm-editmedia", "exit 0")
    (state,) = states(locale_dir, tools, "fr")
    readers = cast(dict[str, list[str]], state["readers"])
    assert {name: (reader[0], reader[2]) for name, reader in readers.items()} == {
        "searchField": ("Rechercher", "EditableText"),
        "categoryList": ("Catégories", "List"),
        "entryList": ("Outils", "List"),
    }
    assert lines(state, "categories")[1]["reader"] == ["Réseau et sécurité", ""]
    assert [line["reader"] for line in lines(state, "tools")] == [
        [
            "Installer et supprimer des logiciels",
            "Trouver, ajouter, mettre à jour et supprimer des applications. "
            "Pas installé (paquet Mageia\u00a0: rpmdrake)",
        ],
        ["Sources de logiciels", "Choisir d’où viennent les logiciels et les mises à jour."],
    ]


BUTTON = "Choose another tool"
DISKS = "Disks and partitions"
BACK = "Back to the default choice"


def menu(state: dict[str, object]) -> list[str]:
    """The lines of the open menu: "(x)" before the tool that opens now, "-" before what cannot be chosen."""
    found = cast(list[tuple[str, bool, bool]], state["menu"])
    return [
        ("(x) " if checked else "") + ("" if enabled else "- ") + text for text, checked, enabled in found
    ]


def add_disk_tools(tools: Path) -> tuple[Path, Path]:
    """The tool of Plasma for the disks, and the neutral one."""
    return add_tool(tools, "partitionmanager", "exit 0"), add_tool(tools, "gparted", "exit 0")


def was_started(started: Path) -> bool:
    return started.exists()


@pytest.mark.usefixtures("kirigami")
def test_a_line_has_a_button_when_two_tools_can_open_it(locale_dir: Path, tools: Path) -> None:
    add_disk_tools(tools)
    add_tool(tools, "drakhardware", "exit 0")
    _, state = states(locale_dir, tools, "fr", "click:Matériel et disques")
    buttons = {cast(list[str], line["texts"])[0]: line["button"] for line in lines(state, "tools")}
    # One tool, or none: nothing to choose. The button says what it does to a screen reader.
    assert buttons == {
        "Matériel": [],
        "Disques et partitions": [["Choisir un autre outil", ""]],
        "Imprimantes": [],
        "Numériseur (scanner)": [],
        "Énergie": [],
    }
    # Only a screen reader hears of the key that opens the menu, and only where there is one.
    hardware, disks, *_ = lines(state, "tools")
    assert disks["reader"] == [
        "Disques et partitions",
        "Créer, redimensionner et supprimer des partitions. Touche Menu\u00a0: autres outils.",
    ]
    assert disks["texts"] == [
        "Disques et partitions",
        "Créer, redimensionner et supprimer des partitions.",
    ]
    assert "Touche Menu" not in str(hardware["reader"])


@pytest.mark.usefixtures("kirigami")
def test_prefers_another_tool_with_the_mouse(locale_dir: Path, tools: Path, settings: Path) -> None:
    default, other = add_disk_tools(tools)
    steps = (
        "click:Hardware and disks",
        f"click:{DISKS}>{BUTTON}",
        "click:GParted",
        f"click:{DISKS}",
        "wait-end",
        f"click:{DISKS}>{BUTTON}",
    )
    _, _, opened, chosen, started, _, again = states(locale_dir, tools, "en", *steps)
    # The button opens the menu and not the tool. The line of the menu stays in colour.
    assert menu(opened) == ["(x) KDE Partition Manager", "GParted"]
    assert_selected(opened, "tools", 1)
    assert opened["notifications"] == []
    # Choosing closes the menu and opens nothing. The keyboard is on the same line of the list.
    assert (menu(chosen), chosen["notifications"], chosen["message"]) == ([], [], "")
    assert (chosen["focus"], chosen["current"]) == ("entryList", 1)
    assert json.loads(settings.read_text(encoding="utf-8")) == {"tools": {"disks": "gparted"}}
    # At once, without a new start of Arcana.
    assert started["notifications"] == ["Opening GParted..."]
    assert starts(other) == 1
    assert not was_started(default)
    assert menu(again) == ["KDE Partition Manager", "(x) GParted", BACK]


@pytest.mark.usefixtures("kirigami")
@pytest.mark.parametrize("key", ["Menu", "Shift+F10"])
def test_prefers_another_tool_with_the_keyboard_during_a_search(
    locale_dir: Path, tools: Path, settings: Path, key: str
) -> None:
    default, other = add_disk_tools(tools)
    steps = (
        *("type:partition", "Down", key, "Escape"),
        *(key, "Down", "Return", "Return", "wait-end"),
        *(key, "Up", "Return", "Return", "wait-end"),
    )
    found = states(locale_dir, tools, "en", *steps)
    opened, closed = found[3:5]
    assert menu(opened) == ["(x) KDE Partition Manager", "GParted"]
    assert_selected(opened, "tools", 0)
    # Escape closes the menu only: the search stays, and the keyboard goes back to the line.
    assert (menu(closed), closed["search"], closed["focus"], closed["current"]) == (
        [],
        "partition",
        "entryList",
        0,
    )
    # The second line of the menu, then Enter on the entry.
    chosen, started = found[7], found[9]
    assert (menu(chosen), chosen["search"], chosen["focus"], chosen["entries"]) == (
        [],
        "partition",
        "entryList",
        ["disks"],
    )
    assert started["notifications"] == ["Opening GParted..."]
    # The arrow up goes to the last line: back to the default choice.
    assert menu(found[10]) == menu(found[11]) == ["KDE Partition Manager", "(x) GParted", BACK]
    assert found[11]["keyboard"] == BACK
    assert (menu(found[12]), found[12]["focus"]) == ([], "entryList")
    assert json.loads(settings.read_text(encoding="utf-8")) == {"tools": {}}
    assert found[-1]["notifications"] == ["Opening GParted...", "Opening KDE Partition Manager..."]
    assert starts(default) == starts(other) == 1
    assert {state["message"] for state in found} == {""}


@pytest.mark.usefixtures("kirigami")
@pytest.mark.parametrize("chosen", [False, True])
def test_every_stop_of_the_arrows_in_the_menu_does_something(
    locale_dir: Path, tools: Path, settings: Path, chosen: bool
) -> None:
    add_disk_tools(tools)
    names = ["KDE Partition Manager", "GParted"]
    if chosen:
        settings.parent.mkdir(parents=True)
        settings.write_text('{"tools": {"disks": "gparted"}}', encoding="utf-8")
        names.append(BACK)
    # Around the menu, and once more.
    steps = ("type:partition", "Down", "Menu", *["Down"] * (len(names) + 1))
    found = states(locale_dir, tools, "en", *steps)[3:]
    assert [text.removeprefix("(x) ") for text in menu(found[0])] == names
    # The keyboard is on the first line as soon as the menu opens.
    assert [state["keyboard"] for state in found] == [*names, *names][: len(found)]


@pytest.mark.usefixtures("kirigami")
def test_the_keyboard_is_always_on_something_that_shows(locale_dir: Path, tools: Path) -> None:
    """A whole visit without a mouse. After each action, the keyboard is where the user expects it."""
    add_disk_tools(tools)
    add_tool(tools, "drakrpm-editmedia", "exit 3")
    add_installer(tools, "dnfdragora", "drakboot")
    missing, disks, sources = "Computer startup", "Disks and partitions", "Software sources"
    visit = [
        # Choose a category, open a tool, close its message.
        *(("Tab", "Software"), ("Return", "Install and remove software"), ("Down", sources)),
        *(("Return", sources), ("wait:stopped", sources)),
        *(("Shift+Tab", "Software"), ("Shift+Tab", "Close"), ("Space", sources)),
        # Search, go to the categories although they do not show the results, and come back.
        *(("Up", "Install and remove software"), ("Up", "Search"), ("type:startup", "Search")),
        *(("Down", missing), ("Left", "Software"), ("Right", missing)),
        # Install a missing tool with the button of its message.
        *(("Return", "Install"), ("Tab", "Close"), ("Escape", missing), ("Return", "Install")),
        *(("Space", missing), ("wait-end", missing)),
        # The menu, a choice, then the menu closed.
        *(("Escape", "Search"), ("type:partition", "Search"), ("Down", disks)),
        *(("Menu", "KDE Partition Manager"), ("Down", "GParted"), ("Return", disks)),
        *(("Shift+F10", "KDE Partition Manager"), ("Escape", disks)),
        # Enter on a category shows its tools, even during a search.
        *(("Left", "Software"), ("Return", "Install and remove software"), ("Escape", "Search")),
    ]
    found = states(locale_dir, tools, "en", *(step for step, _ in visit))
    assert [(step, state["keyboard"]) for (step, _), state in zip(visit, found[1:], strict=True)] == visit
    assert found[-2]["entries"] == ["install-software", "software-sources"]


@pytest.mark.usefixtures("kirigami")
def test_the_right_button_of_the_mouse_opens_the_menu(locale_dir: Path, tools: Path) -> None:
    default, other = add_disk_tools(tools)
    add_tool(tools, "drakhardware", "exit 0")
    steps = ("click:Hardware and disks", f"right-click:{DISKS}", "Escape", "right-click:Hardware")
    _, _, opened, _, without = states(locale_dir, tools, "en", *steps)
    assert menu(opened) == ["(x) KDE Partition Manager", "GParted"]
    assert_selected(opened, "tools", 1)
    assert opened["menu_hides"] == []
    # An entry without a choice has no menu. Neither click opened a tool.
    assert menu(without) == []
    assert without["notifications"] == []
    assert not was_started(default)
    assert not was_started(other)


@pytest.mark.usefixtures("kirigami")
def test_the_choice_is_still_there_at_the_next_start(locale_dir: Path, tools: Path, settings: Path) -> None:
    _, other = add_disk_tools(tools)
    states(locale_dir, tools, "en", "click:Hardware and disks", f"click:{DISKS}>{BUTTON}", "click:GParted")
    # Arcana was closed. The same settings, a new window.
    steps = ("type:partition", "Down", "Menu", "Escape", "Return", "wait-end")
    found = states(locale_dir, tools, "en", *steps)
    assert menu(found[3]) == ["KDE Partition Manager", "(x) GParted", BACK]
    assert found[-1]["notifications"] == ["Opening GParted..."]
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
    # GParted is not offered, and the user can still forget it.
    assert menu(found[3]) == ["(x) KDE Partition Manager", "GNOME Disks", BACK]
    assert found[-1]["notifications"] == ["Opening KDE Partition Manager..."]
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
    assert menu(found[3]) == ["(x) KDE Partition Manager", "GParted"]
    assert found[-1]["notifications"] == ["Opening KDE Partition Manager..."]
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
    steps = (
        "type:partition",
        "Down",
        "Menu",
        "Down",
        "Return",
        "Menu",
        "Escape",
        "Return",
        "wait-end",
    )
    try:
        found = states(locale_dir, tools, "fr", *steps)
    finally:
        settings.parent.parent.chmod(0o700)
    reason = "Votre choix n’a pas pu être enregistré. Raison donnée par le système\u00a0: Permission denied"
    assert [state["message"] for state in found[5:]] == [reason] * 3 + [""] * 2
    # Nothing changed: the mark is still on the default tool, which opens.
    assert menu(found[6]) == ["(x) Gestionnaire de partitions de KDE", "GParted"]
    assert found[-1]["notifications"] == ["Ouverture\u00a0: Gestionnaire de partitions de KDE…"]
    assert starts(default) == 1
    assert not was_started(other)
    assert not settings.parent.exists()


@pytest.mark.usefixtures("kirigami")
def test_the_buttons_are_not_in_the_way_of_the_tab_key(locale_dir: Path, tools: Path) -> None:
    add_every_tool(tools)
    found = states(locale_dir, tools, "en", "Tab", "Tab", "Tab")
    assert [state["focus"] for state in found] == ["searchField", "categoryList", "entryList", "searchField"]
    assert all(line["button"] for line in lines(found[0], "tools"))


@pytest.mark.parametrize("theme", ["Light", "Dark"])
def test_the_icon_of_the_button_has_the_colour_of_the_text(
    locale_dir: Path,
    tools: Path,
    tmp_path: Path,
    plasma: dict[str, str],
    contrast: Callable[[str, str], float],
    theme: str,
) -> None:
    add_every_tool(tools)
    variables = with_theme(plasma, tmp_path / "home", theme)
    # The first line is selected, the second one is not.
    state = states(locale_dir, tools, "en", "Down", "measure", variables=variables)[-1]
    selected, other = lines(state, "tools")
    assert (selected["selected"], other["selected"]) == (True, False)
    for line in (selected, other):
        (text, behind), *_ = cast(list[tuple[str, str]], line["drawn"])
        ((icon, behind_icon),) = cast(list[tuple[str, str]], line["button_drawn"])
        assert behind_icon == behind
        # Dark on the blue of the selected line could not be read.
        assert contrast(icon, text) < 1.1, (icon, text)
        assert contrast(icon, behind) > 2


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
    # Two tools: the first entry has the button "Choose another tool".
    for name in ("emporium", "drakrpm"):
        add_tool(tools, name, "exit 0")
    result = probe(locale_dir, tools, "en", "measure", variables=variables)
    assert result.returncode == 0, result.stderr
    # The first line is selected, the others are not.
    state = json.loads(result.stdout.splitlines()[-1])
    first, *_ = lines(state, "tools")
    (text, _), *_ = cast(list[tuple[str, str]], first["drawn"])
    ((button, _),) = cast(list[tuple[str, str]], first["button_drawn"])
    assert contrast(button, text) < 1.1, (button, text)
    for line in lines(state, "categories"):
        ((text, behind),) = cast(list[tuple[str, str]], line["drawn"])
        ((icon, behind_icon),) = cast(list[tuple[str, str]], line["icon_drawn"])
        assert behind_icon == behind
        assert contrast(icon, text) < 1.1, (line["texts"], icon, text)


@pytest.mark.parametrize("scale", ["1", "2"])
@pytest.mark.parametrize("language", ["en", "fr"])
def test_no_button_and_no_menu_is_cut_in_the_smallest_window(
    locale_dir: Path,
    tools: Path,
    plasma: dict[str, str],
    monkeypatch: pytest.MonkeyPatch,
    settings: Path,
    language: str,
    scale: str,
) -> None:
    add_every_tool(tools)
    # The user chose a tool everywhere: each menu has its longest form, with "Back to the default choice".
    settings.parent.mkdir(parents=True)
    chosen = {entry.id: entry.alternatives[0].command[0] for entry in CATALOG.entries}
    settings.write_text(json.dumps({"tools": chosen}), encoding="utf-8")
    # The test finds the same tools as the window.
    monkeypatch.setenv("PATH", str(tools))
    monkeypatch.setattr(selection, "ROOT", tools.parent / "root")
    translate = load_translations(locale_dir, [language]).gettext
    # With the keyboard: the list moves by itself to a line that is out of sight.
    steps = ["smallest"]
    with_choice = []
    for category in CATALOG.categories:
        steps += [f"click:{translate(category.name)}", "Right"]
        for entry in (entry for entry in CATALOG.entries if entry.category == category.id):
            if len(offered(entry, ["KDE"])) > 1:
                with_choice.append(entry)
                steps += ["Menu", "Escape"]
            steps.append("Down")
    variables = plasma | {"QT_SCALE_FACTOR": scale}
    found = states(locale_dir, tools, language, *steps, variables=variables)[2:]
    assert {tuple(cast(list[int], state["size"])) for state in found} == {(540, 360)}
    every_line = [line for state in found for line in lines(state, "tools")]
    assert [text for line in every_line for text in cast(list[str], line["cut"])] == []
    # Every menu was open, whole, with its last line.
    menus = [state for state in found if state["menu"]]
    assert len(menus) == len(with_choice) == 11
    assert [state["menu_cut"] for state in menus] == [[]] * len(menus)
    # Under its line, or over it at the bottom of the window: the line of the menu stays in sight.
    assert [state["menu_hides"] for state in menus] == [[]] * len(menus)
    assert all(any(line["selected"] for line in lines(state, "tools")) for state in menus)
    assert {menu(state)[-1] for state in menus} == {translate(BACK)}
    assert [len(menu(state)) - 1 for state in menus] == [
        len(offered(entry, ["KDE"])) for entry in with_choice
    ]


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
