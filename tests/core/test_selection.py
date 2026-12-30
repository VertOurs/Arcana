# SPDX-License-Identifier: GPL-2.0-or-later
from __future__ import annotations

from collections.abc import Callable
from pathlib import Path

import pytest

from arcana.core.catalog import Alternative, Entry
from arcana.core.selection import (
    by_preference,
    choose,
    current_desktops,
    is_installed,
    listed,
    offered,
    suggest,
)

NEUTRAL = Alternative("Neutral", ("neutral",), None, ())
PACKAGED = Alternative("Packaged", ("packaged",), "packaged", ())
DESK = Alternative("Desk", ("desk-settings", "clock"), "desk", ("DESK",))
OTHER = Alternative("Other", ("other-settings",), "other", ("OTHER", "DESK"))
ENTRY = Entry("clock", "system", "Clock", "Set the clock.", (NEUTRAL, PACKAGED, DESK, OTHER))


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
    entry = Entry("page", "system", "Page", "Open a page.", (PACKAGED, PAGE))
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
    entry = Entry("clock", "system", "Clock", "Set the clock.", (NEUTRAL,))
    assert suggest(entry, []) == NEUTRAL


ANYWHERE = Alternative("Anywhere", ("anywhere",), "anywhere", ("OTHER",), elsewhere=True)
SERVICE = Alternative("Service", ("service-tool",), "service", (), ("/run/service",))
SERVICE_PAGE = Alternative("Service Page", ("service-page",), "page", ("DESK",), ("/run/service",))
CHOICES = Entry(
    "clock",
    "system",
    "Clock",
    "Set the clock.",
    (SERVICE, NEUTRAL, PACKAGED, DESK, OTHER, ANYWHERE, SERVICE_PAGE),
)


@pytest.mark.parametrize(
    ("installed", "desktops", "expected"),
    [
        ([], ["DESK"], []),
        (["packaged"], ["DESK"], [PACKAGED]),
        # The tools of the desktop first, then the neutral ones, in the order of the catalog.
        (["packaged", "neutral", "desk-settings"], ["DESK"], [DESK, NEUTRAL, PACKAGED]),
        # The settings of another desktop change nothing here...
        (["neutral", "desk-settings", "other-settings"], ["UNKNOWN"], [NEUTRAL]),
        # ...unless nothing else is installed: they open today, so they stay the default tool.
        (["desk-settings", "other-settings"], ["UNKNOWN"], [DESK]),
        # A tool that works everywhere is offered everywhere, and is the default one on its desktop only.
        (["neutral", "anywhere"], ["DESK"], [NEUTRAL, ANYWHERE]),
        (["neutral", "anywhere"], ["OTHER"], [ANYWHERE, NEUTRAL]),
        # The service does not run: its tools are not installed.
        (["neutral", "service-tool", "service-page"], ["DESK"], [NEUTRAL]),
    ],
)
def test_offers_the_installed_tools_that_work_here(
    install: Callable[..., Path], installed: list[str], desktops: list[str], expected: list[Alternative]
) -> None:
    for name in installed:
        install(name)
    assert offered(CHOICES, desktops) == expected


@pytest.mark.parametrize(
    ("desktops", "expected"),
    [
        (["UNKNOWN"], [SERVICE]),
        # The default tool stays, whatever it is: it is the one that opens without a choice.
        (["DESK"], [DESK, SERVICE_PAGE, SERVICE]),
        (["OTHER"], [ANYWHERE, SERVICE]),
    ],
)
def test_offers_only_the_tools_of_a_service_that_runs(
    install: Callable[..., Path],
    add_file: Callable[[str], Path],
    desktops: list[str],
    expected: list[Alternative],
) -> None:
    for name in ("neutral", "desk-settings", "anywhere", "service-tool", "service-page"):
        install(name)
    add_file("/run/service")
    assert offered(CHOICES, desktops) == expected


@pytest.mark.parametrize(
    ("installed", "desktops", "expected"),
    [
        # What a package would bring, in the same order. Nobody can bring the neutral tool.
        ([], ["DESK"], [DESK, OTHER, PACKAGED, ANYWHERE]),
        ([], ["UNKNOWN"], [PACKAGED, ANYWHERE]),
        (["neutral"], ["DESK"], [DESK, OTHER, NEUTRAL, PACKAGED, ANYWHERE]),
        # The tool that opens now stays, even when it is the settings of another desktop.
        (["desk-settings"], ["UNKNOWN"], [PACKAGED, DESK, ANYWHERE]),
    ],
)
def test_lists_the_tools_that_a_package_would_bring(
    install: Callable[..., Path], installed: list[str], desktops: list[str], expected: list[Alternative]
) -> None:
    for name in installed:
        install(name)
    current = choose(CHOICES, desktops)
    assert listed(CHOICES, desktops, current) == expected


def test_lists_only_the_tools_of_a_service_that_runs(
    install: Callable[..., Path], add_file: Callable[[str], Path]
) -> None:
    add_file("/run/service")
    install("neutral")
    # Missing or not. The tool that opens now stays, until one of them is installed.
    assert listed(CHOICES, ["DESK"], choose(CHOICES, ["DESK"])) == [SERVICE_PAGE, SERVICE, NEUTRAL]
    install("service-tool")
    assert listed(CHOICES, ["UNKNOWN"], SERVICE) == [SERVICE]


def test_opens_the_tool_that_the_user_prefers(install: Callable[..., Path]) -> None:
    for name in ("neutral", "packaged", "other-settings"):
        install(name)
    assert choose(CHOICES, ["UNKNOWN"]) == NEUTRAL
    assert choose(CHOICES, ["UNKNOWN"], "packaged") == PACKAGED
    # Not installed, not offered on this desktop, or unknown: the default tool.
    assert choose(CHOICES, ["UNKNOWN"], "desk-settings") == NEUTRAL
    assert choose(CHOICES, ["UNKNOWN"], "other-settings") == NEUTRAL
    assert choose(CHOICES, ["UNKNOWN"], "no-such-tool") == NEUTRAL
    assert choose(CHOICES, ["OTHER"]) == OTHER
    assert choose(CHOICES, ["OTHER"], "neutral") == NEUTRAL


def test_nothing_to_prefer_when_nothing_is_installed(install: Callable[..., Path]) -> None:
    assert choose(CHOICES, ["DESK"], "packaged") is None
