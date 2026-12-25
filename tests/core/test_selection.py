# SPDX-License-Identifier: GPL-2.0-or-later
from __future__ import annotations

from collections.abc import Callable
from pathlib import Path

import pytest

from arcana.core.catalog import Alternative, Entry
from arcana.core.selection import by_preference, choose, current_desktops, is_installed, suggest

NEUTRAL = Alternative("Neutral", ("neutral",), None, ())
PACKAGED = Alternative("Packaged", ("packaged",), "packaged", ())
DESK = Alternative("Desk", ("desk-settings", "clock"), "desk", ("DESK",))
OTHER = Alternative("Other", ("other-settings",), "other", ("OTHER", "DESK"))
ENTRY = Entry("clock", "system", "Clock", "Set the clock.", "clock", (NEUTRAL, PACKAGED, DESK, OTHER))


@pytest.mark.parametrize(
    ("value", "expected"),
    [("KDE", ("KDE",)), ("ubuntu:GNOME", ("ubuntu", "GNOME")), ("", ()), (":KDE:", ("KDE",))],
)
def test_reads_the_list_of_desktops(value: str, expected: tuple[str, ...]) -> None:
    assert current_desktops({"XDG_CURRENT_DESKTOP": value}) == expected


def test_accepts_a_session_without_desktop_name() -> None:
    assert current_desktops({}) == ()


@pytest.mark.parametrize(
    ("desktops", "expected"),
    [
        ([], [NEUTRAL, PACKAGED, DESK, OTHER]),
        (["UNKNOWN"], [NEUTRAL, PACKAGED, DESK, OTHER]),
        (["DESK"], [DESK, OTHER, NEUTRAL, PACKAGED]),
        (["OTHER", "DESK"], [OTHER, DESK, NEUTRAL, PACKAGED]),
    ],
)
def test_puts_the_tools_of_the_desktop_first(desktops: list[str], expected: list[Alternative]) -> None:
    assert by_preference(ENTRY, desktops) == expected


@pytest.mark.parametrize(
    ("installed", "desktops", "expected"),
    [
        (["neutral", "desk-settings"], ["DESK"], DESK),
        (["neutral", "desk-settings"], ["UNKNOWN"], NEUTRAL),
        (["neutral", "packaged"], ["DESK"], NEUTRAL),
        (["other-settings"], ["UNKNOWN"], OTHER),
        ([], ["DESK"], None),
    ],
)
def test_chooses_an_installed_tool(
    install: Callable[..., Path], installed: list[str], desktops: list[str], expected: Alternative | None
) -> None:
    for name in installed:
        install(name)
    assert choose(ENTRY, desktops) == expected


def test_a_file_that_cannot_be_executed_is_not_installed(install: Callable[..., Path]) -> None:
    install("neutral").chmod(0o644)
    assert choose(ENTRY, []) is None


def test_suggests_the_best_tool_that_has_a_package() -> None:
    assert suggest(ENTRY, ["DESK"]) == DESK
    assert suggest(ENTRY, []) == PACKAGED


PAGE = Alternative("Page", ("settings", "page"), "page", ("DESK",), ("/usr/lib*/page.so", "/run/service"))


def test_a_tool_without_what_it_needs_is_not_installed(
    install: Callable[..., Path], add_file: Callable[[str], Path]
) -> None:
    entry = Entry("page", "system", "Page", "Open a page.", "page", (PACKAGED, PAGE))
    install("settings")
    assert not is_installed(PAGE)
    # The service does not run: the package of the page would change nothing.
    assert suggest(entry, ["DESK"]) == PACKAGED
    service = add_file("/run/service")
    assert not is_installed(PAGE)
    assert suggest(entry, ["DESK"]) == PAGE
    page = add_file("/usr/lib/page.so")
    assert is_installed(PAGE)
    assert choose(entry, ["DESK"]) == PAGE
    page.rename(add_file("/usr/lib64/page.so"))
    assert is_installed(PAGE)
    service.unlink()
    assert not is_installed(PAGE)


def test_suggests_a_tool_even_without_package() -> None:
    entry = Entry("clock", "system", "Clock", "Set the clock.", "clock", (NEUTRAL,))
    assert suggest(entry, []) == NEUTRAL
