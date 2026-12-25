# SPDX-License-Identifier: GPL-2.0-or-later
from __future__ import annotations

import gettext
import time
from collections.abc import Callable
from pathlib import Path

import pytest

from arcana.core.catalog import Alternative, Catalog, Category, Entry, Installer
from arcana.core.control_center import Answer, ControlCenter, Ending, Item

CATALOG = Catalog(
    (Category("system", "System", "computer"), Category("disks", "Disks", "drive-harddisk")),
    (
        Entry(
            "clock",
            "system",
            "Clock",
            "Set the date.",
            "clock",
            (
                Alternative("Neutral Clock", ("neutral-clock",), "neutral-clock", ()),
                Alternative("Desk Settings", ("desk-settings", "the clock"), "desk", ("DESK",)),
            ),
        ),
        Entry(
            "disks",
            "disks",
            "Partitions",
            "Create partitions.",
            "drive-harddisk",
            (Alternative("Disk Tool", ("disk-tool",), None, ()),),
        ),
    ),
)


FRENCH = {
    "Clock": "Horloge",
    "Set the date.": "Régler la date.",
    "System": "Système",
    "Not installed": "Pas installé",
    "{tool} is not installed.": "{tool} n’est pas installé.",
}


class French(gettext.NullTranslations):
    """A few translations, without any file."""

    def gettext(self, message: str) -> str:
        return FRENCH.get(message, message)


@pytest.fixture
def center() -> ControlCenter:
    return ControlCenter(CATALOG, gettext.NullTranslations(), ("DESK",))


def endings(center: ControlCenter) -> list[Ending]:
    deadline = time.monotonic() + 10
    found: list[Ending] = []
    while center.is_waiting:
        assert time.monotonic() < deadline, "the fake tool did not end"
        time.sleep(0.01)
        found += center.endings()
    return found


def test_lists_the_categories_and_their_entries(install: Callable[..., Path], center: ControlCenter) -> None:
    install("neutral-clock")
    install("disk-tool")
    assert center.categories() == list(CATALOG.categories)
    assert center.entries("system") == [Item("clock", "Clock", "Set the date.", "clock", "")]
    assert [item.id for item in center.entries("disks")] == ["disks"]


def test_a_missing_tool_stays_visible(install: Callable[..., Path], center: ControlCenter) -> None:
    assert [item.notice for item in center.search("")] == [
        "Not installed (Mageia package: desk)",
        "Not installed",
    ]


def test_translates_what_it_displays(install: Callable[..., Path]) -> None:
    center = ControlCenter(CATALOG, French(), ())
    install("neutral-clock")
    assert center.categories()[0].name == "Système"
    assert center.entries("system") == [Item("clock", "Horloge", "Régler la date.", "clock", "")]
    assert center.entries("disks")[0].notice == "Pas installé"
    assert center.open("disks").message == "Disk Tool n’est pas installé."


@pytest.mark.parametrize(
    ("query", "expected"),
    [("REGLER", ["clock"]), ("horloge", ["clock"]), ("clock", []), ("", ["clock", "disks"])],
)
def test_searches_the_translated_texts(install: Callable[..., Path], query: str, expected: list[str]) -> None:
    center = ControlCenter(CATALOG, French(), ())
    assert [item.id for item in center.search(query)] == expected


def test_the_name_then_the_keywords_then_the_description() -> None:
    texts = {
        "described": ("Third", "", "Words."),
        "both": ("Second", "word", "x"),
        "named": ("Word", "", "x"),
    }
    tool = Alternative("Tool", ("tool",))
    entries = [
        Entry(identifier, "system", name, description, "icon", (tool,), keywords)
        for identifier, (name, keywords, description) in texts.items()
    ]
    # A real translation answers an empty text with the header of its file.
    header = French()
    header.gettext = lambda message: message or "Project-Id-Version: words"  # type: ignore[method-assign]
    center = ControlCenter(Catalog((Category("system", "System", "x"),), tuple(entries)), header, ())
    assert [item.id for item in center.search("word")] == ["named", "both", "described"]
    # Words found in different texts: the keywords are enough for the second one.
    assert [item.id for item in center.search("second word")] == ["both"]
    assert center.search("project") == []


def test_opens_the_tool_of_the_desktop(
    install: Callable[..., Path], center: ControlCenter, tmp_path: Path
) -> None:
    result = tmp_path / "result"
    install("neutral-clock", f"echo neutral > '{result}'")
    install("desk-settings", f"echo \"$1\" > '{result}'")
    assert center.open("clock") == Answer(True, "Opening Desk Settings...")
    assert endings(center) == [Ending(False, "")]
    assert result.read_text(encoding="utf-8") == "the clock\n"


def test_opening_a_missing_tool_names_its_package(
    install: Callable[..., Path], center: ControlCenter
) -> None:
    message = "Desk Settings is not installed. The Mageia package to install is: desk"
    assert center.open("clock") == Answer(False, message)
    assert center.open("disks") == Answer(False, "Disk Tool is not installed.")
    assert not center.is_waiting


STORE = Installer("Store", ("store", "--open", "id:{appstream}"), "appstream")
PACKAGES = Installer("Package Tool", ("package-tool", "--install", "{package}"), "package")


@pytest.mark.parametrize(
    ("appstream", "installed", "expected"),
    [
        ("org.desk", ("store", "package-tool"), "store --open id:org.desk"),
        # No name for the store, or no store: the next one.
        (None, ("store", "package-tool"), "package-tool --install desk"),
        ("org.desk", ("package-tool",), "package-tool --install desk"),
        (None, ("store",), None),
        ("org.desk", (), None),
    ],
)
def test_installs_with_the_first_installer_that_knows_the_tool(
    install: Callable[..., Path],
    tmp_path: Path,
    appstream: str | None,
    installed: tuple[str, ...],
    expected: str | None,
) -> None:
    result = tmp_path / "result"
    for name in installed:
        install(name, f"echo {name} \"$@\" > '{result}'")
    tool = Alternative("Desk", ("desk",), "desk", appstream=appstream)
    entry = Entry("desk", "system", "Desk", "Settings.", "icon", (tool,))
    catalog = Catalog((Category("system", "System", "x"),), (entry,), (STORE, PACKAGES))
    center = ControlCenter(catalog, gettext.NullTranslations(), ())
    message = "Desk is not installed. The Mageia package to install is: desk"
    assert center.open("desk") == Answer(False, message, can_install=expected is not None)
    if expected is None:
        assert center.install("desk") == Answer(False, message)
        return
    answer = center.install("desk")
    assert answer.started
    assert answer.message == f"Opening {'Store' if expected.startswith('store') else 'Package Tool'}..."
    # Closed without installing anything: a normal end.
    assert endings(center) == [Ending(False, "")]
    assert result.read_text(encoding="utf-8") == f"{expected}\n"


@pytest.mark.parametrize(
    "tool",
    [
        Alternative("Store", ("store-front",), None, appstream="org.store"),
        # A package does not start a service.
        Alternative("Page", ("page",), "page", needs=("/run/service",)),
    ],
)
def test_offers_nothing_that_a_package_cannot_bring(install: Callable[..., Path], tool: Alternative) -> None:
    install("store")
    install("package-tool")
    entry = Entry("page", "system", "Page", "Settings.", "icon", (tool,))
    catalog = Catalog((Category("system", "System", "x"),), (entry,), (STORE, PACKAGES))
    assert not ControlCenter(catalog, gettext.NullTranslations(), ()).open("page").can_install


def test_explains_a_refusal_of_the_system(install: Callable[..., Path], center: ControlCenter) -> None:
    install("disk-tool", first_line="not a program")
    answer = center.open("disks")
    assert not answer.started
    assert answer.message == "Disk Tool could not start. Reason given by the system: Exec format error"


@pytest.mark.parametrize(
    ("status", "expected"),
    [
        (0, [Ending(False, "")]),
        # The password window was closed: 126 by the manual page of pkexec, 127 on Plasma.
        (126, [Ending(False, "Desk Settings was not opened.")]),
        (127, [Ending(False, "Desk Settings was not opened.")]),
        (
            1,
            [
                Ending(
                    True,
                    "Desk Settings stopped with an error (status 1). "
                    "To see the details, run this command in a terminal: desk-settings 'the clock'",
                )
            ],
        ),
    ],
)
def test_says_how_a_tool_ended(
    install: Callable[..., Path], center: ControlCenter, status: int, expected: list[Ending]
) -> None:
    install("desk-settings", f"exit {status}")
    assert center.open("clock").started
    assert endings(center) == expected
