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
from collections.abc import Mapping
from pathlib import Path

import pytest
from PySide6.QtCore import QLibraryInfo

from arcana.ui.application import MAIN_QML

PROBE = Path(__file__).with_name("window_probe.py")
# Said by Qt itself on a machine without a graphics card, whatever the application.
HARMLESS = {"Warning: fallback to QtQuick software backend."}


def has_module(name: str) -> bool:
    """Tell whether a QML module, "org.kde.kirigami" for example, is installed for this Qt."""
    imports = Path(QLibraryInfo.path(QLibraryInfo.LibraryPath.QmlImportsPath))
    return imports.joinpath(*name.split("."), "qmldir").is_file()


def miss(reason: str) -> None:
    """Skip a test that this system cannot run. In the CI job of Mageia, nothing may be missing."""
    if os.environ.get("ARCANA_REQUIRE_KIRIGAMI"):
        pytest.fail(reason)
    pytest.skip(reason)


@pytest.fixture
def kirigami() -> None:
    if not has_module("org.kde.kirigami"):
        miss("window test: Kirigami is not installed for this Qt")


@pytest.fixture
def plasma(kirigami: None) -> dict[str, str]:
    """What Plasma changes for a Qt program: its platform theme, with the Breeze style installed."""
    plugins = Path(QLibraryInfo.path(QLibraryInfo.LibraryPath.PluginsPath))
    if not (plugins / "platformthemes" / "KDEPlasmaPlatformTheme6.so").is_file():
        miss("window test: plasma-integration is not installed")
    if not has_module("org.kde.breeze"):
        miss("window test: qqc2-breeze-style is not installed")
    if os.environ.get("ARCANA_REQUIRE_KIRIGAMI") and has_module("org.kde.guiaddons"):
        pytest.fail("kguiaddons is installed: it hides the error that the Breeze style gives without it")
    return {"QT_QPA_PLATFORMTHEME": "kde", "XDG_CURRENT_DESKTOP": "KDE"}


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
@pytest.mark.parametrize(
    ("language", "title"), [("en", "Control Center"), ("fr", "Centre de contrôle"), ("eo", "Stircentro")]
)
def test_opens_with_the_cursor_in_the_search_field(
    locale_dir: Path, tools: Path, language: str, title: str
) -> None:
    (state,) = states(locale_dir, tools, language)
    assert state == {
        "title": title,
        "style": "org.kde.desktop",
        "focus": "searchField",
        "search": "",
        "entries": ["install-software", "software-sources"],
        "current": 0,
        "message": "",
        "notifications": [],
    }


def test_opens_with_the_style_of_arcana_on_plasma(
    locale_dir: Path, tools: Path, plasma: dict[str, str]
) -> None:
    # The Breeze style, which Plasma prefers for some programs, needs a module that nothing installs.
    found = states(locale_dir, tools, "en", "Down", "Up", "type:disk", variables=plasma)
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
        ("categoryList", ["network-connections", "firewall"], 0),
        ("entryList", ["network-connections", "firewall"], 0),
        ("searchField", ["network-connections", "firewall"], 0),
    ]


@pytest.mark.usefixtures("kirigami")
def test_searches_opens_and_clears_with_the_keyboard(locale_dir: Path, tools: Path) -> None:
    started = add_tool(tools, "drakboot", "exit 0")
    # Enter does nothing before a search. The accent of "démarrage" is left out.
    found = states(locale_dir, tools, "fr", "Return", "type:DEMARRAGE", "Return", "Escape", "type:xyz")
    assert [(state["search"], state["entries"]) for state in found[1:]] == [
        ("", ["install-software", "software-sources"]),
        ("DEMARRAGE", ["startup"]),
        ("DEMARRAGE", ["startup"]),
        ("", ["install-software", "software-sources"]),
        ("xyz", []),
    ]
    assert {state["message"] for state in found} == {""}
    deadline = time.monotonic() + 10
    while not started.exists():
        assert time.monotonic() < deadline, "the tool was not started"
        time.sleep(0.01)
    assert started.read_text(encoding="utf-8") == "x\n"


@pytest.mark.usefixtures("kirigami")
def test_enter_does_nothing_in_an_empty_list(locale_dir: Path, tools: Path) -> None:
    state = states(locale_dir, tools, "en", "type:xyz", "Return", "Down", "Return")[-1]
    assert (state["focus"], state["entries"], state["message"]) == ("entryList", [], "")


@pytest.mark.usefixtures("kirigami")
def test_a_click_on_a_missing_tool_names_its_package(locale_dir: Path, tools: Path) -> None:
    _, state = states(locale_dir, tools, "fr", "click")
    message = "rpmdrake n’est pas installé. Le paquet Mageia à installer est : rpmdrake"
    assert state["message"] == message


@pytest.mark.usefixtures("kirigami")
def test_shows_the_error_of_a_tool(locale_dir: Path, tools: Path) -> None:
    add_tool(tools, "systemsettings", "exit 3")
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
    assert found[-1]["notifications"] == ["Ouverture de HardDrake…", said]
    assert {state["message"] for state in found} == {""}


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
