# SPDX-License-Identifier: GPL-2.0-or-later
"""The catalog of the repository follows the rules of ADR 0009."""

from __future__ import annotations

from collections.abc import Callable
from pathlib import Path

import pytest

from arcana.core.catalog import Entry, load_catalog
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


def test_every_text_is_translated(locale_dir: Path) -> None:
    # In Esperanto no text is the same as in English, so a text left out of po/arcana.pot shows here.
    translate = load_translations(locale_dir, ["eo"]).gettext
    texts = [category.name for category in CATALOG.categories]
    texts += [text for entry in CATALOG.entries for text in (entry.name, entry.description)]
    assert [text for text in texts if translate(text) == text] == []
