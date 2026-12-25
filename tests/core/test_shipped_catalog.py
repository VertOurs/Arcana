# SPDX-License-Identifier: GPL-2.0-or-later
"""The catalog of the repository follows the rules of ADR 0009."""

from __future__ import annotations

from collections.abc import Callable
from pathlib import Path

import pytest

from arcana.core.catalog import Entry, load_catalog
from arcana.core.control_center import ControlCenter
from arcana.core.i18n import load_translations
from arcana.core.selection import choose, suggest

CATALOG = load_catalog()
# Values of XDG_CURRENT_DESKTOP on Mageia 10 (docs/INVENTORY.md, "Desktop names").
DESKTOPS = {"GNOME", "KDE", "LXQt", "MATE", "X-Cinnamon", "XFCE"}


@pytest.fixture(params=CATALOG.entries, ids=lambda entry: entry.id)
def entry(request: pytest.FixtureRequest) -> Entry:
    found = request.param
    assert isinstance(found, Entry)
    return found


def test_a_neutral_tool_comes_first(entry: Entry) -> None:
    assert entry.alternatives[0].desktops == ()


def test_desktop_names_are_known(entry: Entry) -> None:
    assert {name for tool in entry.alternatives for name in tool.desktops} <= DESKTOPS


def test_a_missing_tool_always_names_a_package(entry: Entry) -> None:
    assert all(suggest(entry, [desktop]).package for desktop in DESKTOPS)


@pytest.mark.parametrize(
    ("desktop", "network", "clock"),
    [
        ("KDE", ("systemsettings", "kcm_networkmanagement"), ("systemsettings", "kcm_clock")),
        (
            "GNOME",
            ("gnome-control-center", "network"),
            ("gnome-control-center", "system", "datetime"),
        ),
        ("XFCE", ("nm-connection-editor",), ("drakclock",)),
    ],
)
def test_every_desktop_opens_its_own_settings(
    install: Callable[..., Path], desktop: str, network: tuple[str, ...], clock: tuple[str, ...]
) -> None:
    for name in {tool.command[0] for entry in CATALOG.entries for tool in entry.alternatives}:
        install(name)
    chosen = {entry.id: choose(entry, [desktop]) for entry in CATALOG.entries}
    commands = {name: tool.command for name, tool in chosen.items() if tool}
    assert len(commands) == len(CATALOG.entries)
    assert commands["network-connections"] == network
    assert commands["date-time"] == clock
    assert commands["install-software"] == ("emporium",)


def commands(desktop: str, *entries: str) -> list[tuple[str, ...] | None]:
    """The command that each entry runs on a desktop, or None when no tool of the entry is installed."""
    found = {entry.id: choose(entry, [desktop]) for entry in CATALOG.entries}
    return [tool.command if (tool := found[name]) else None for name in entries]


@pytest.mark.parametrize("desktop", ["KDE", "GNOME", "XFCE"])
def test_emporium_opens_the_software_sources(install: Callable[..., Path], desktop: str) -> None:
    entries = ("install-software", "software-sources")
    assert commands(desktop, *entries) == [None, None]
    install("drakrpm")
    install("drakrpm-editmedia")
    assert commands(desktop, *entries) == [("drakrpm",), ("drakrpm-editmedia",)]
    install("emporium")
    assert commands(desktop, *entries) == [("emporium",), ("emporium", "--mode", "sources")]


@pytest.mark.parametrize(
    ("desktop", "own_tool"),
    [("KDE", "partitionmanager"), ("GNOME", "gnome-disks"), ("XFCE", "gparted")],
)
def test_the_disks_open_the_tool_of_the_desktop(
    install: Callable[..., Path], desktop: str, own_tool: str
) -> None:
    assert commands(desktop, "disks") == [None]
    # The neutral tool goes before the one of another desktop, and after the one of this desktop.
    install("gparted")
    assert commands(desktop, "disks") == [("gparted",)]
    install("partitionmanager")
    install("gnome-disks")
    assert commands(desktop, "disks") == [(own_tool,)]


@pytest.mark.parametrize(
    ("desktop", "disks"),
    [("KDE", "partitionmanager"), ("GNOME", "gnome-disk-utility"), ("XFCE", "gparted")],
)
def test_names_the_package_of_a_missing_tool(desktop: str, disks: str) -> None:
    packages = {entry.id: suggest(entry, [desktop]).package for entry in CATALOG.entries}
    assert packages["disks"] == disks
    # Emporium has no Mageia package: the entry names the tool that has one.
    assert packages["install-software"] == packages["software-sources"] == "rpmdrake"


@pytest.mark.parametrize(
    ("language", "query", "expected"),
    [
        # The description of the firewall holds this word too, and the firewall is before in the catalog.
        ("en", "services", ["services", "firewall"]),
        ("fr", "services", ["services", "firewall"]),
        ("en", "software", ["install-software", "software-sources"]),
        ("fr", "logiciels", ["install-software", "software-sources"]),
        # Both words are needed in the name: "disks" alone is not enough.
        ("en", "disks delete", ["disks"]),
        # Only descriptions match: the order of the catalog.
        ("en", "choose", ["software-sources", "firewall", "startup"]),
        ("fr", "choisir", ["software-sources", "firewall", "startup"]),
    ],
)
def test_a_name_comes_before_a_description(
    locale_dir: Path, language: str, query: str, expected: list[str]
) -> None:
    center = ControlCenter(CATALOG, load_translations(locale_dir, [language]), ())
    assert [item.id for item in center.search(query)] == expected


def test_every_text_is_translated(locale_dir: Path) -> None:
    # In Esperanto no text is the same as in English, so a text left out of po/arcana.pot shows here.
    translate = load_translations(locale_dir, ["eo"]).gettext
    texts = [category.name for category in CATALOG.categories]
    texts += [text for entry in CATALOG.entries for text in (entry.name, entry.description)]
    assert [text for text in texts if translate(text) == text] == []
