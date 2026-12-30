# SPDX-License-Identifier: GPL-2.0-or-later
from __future__ import annotations

import gettext
import time
from collections.abc import Callable
from dataclasses import replace
from pathlib import Path

import pytest

from arcana.core import awaited
from arcana.core.awaited import LOOKS, PATIENCE
from arcana.core.catalog import Alternative, Catalog, Category, Entry, Installer
from arcana.core.control_center import Answer, Choice, ControlCenter, Ending, Item
from arcana.core.settings import chosen_view, preferred_tools

CATALOG = Catalog(
    (Category("system", "System", "computer"), Category("disks", "Disks", "drive-harddisk")),
    (
        Entry(
            "clock",
            "system",
            "Clock",
            "Set the date.",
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
            (Alternative("Disk Tool", ("disk-tool",), None, ()),),
        ),
    ),
)


FRENCH = {
    "Clock": "Horloge",
    "Set the date.": "Régler la date.",
    "Disk Tool": "Outil de disques",
    "System": "Système",
    "Not installed": "Pas installé",
    "{tool} is not installed.": "{tool} n’est pas installé.",
}


class French(gettext.NullTranslations):
    """A few translations, without any file."""

    def gettext(self, message: str) -> str:
        return FRENCH.get(message, message)


@pytest.fixture
def center(settings: Path) -> ControlCenter:
    return ControlCenter(CATALOG, gettext.NullTranslations(), ("DESK",), settings)


def endings(center: ControlCenter, number: int = 1) -> list[Ending]:
    """What the control center says of that many tools, once they ended."""
    deadline = time.monotonic() + 10
    found: list[Ending] = []
    while len(found) < number:
        assert time.monotonic() < deadline, "the fake tool did not end"
        time.sleep(0.01)
        found += center.endings()
    return found


def waits(center: ControlCenter) -> bool:
    """Asked again each time: the answer changes between two lines of a test."""
    return center.is_waiting


def test_lists_the_categories_and_their_entries(install: Callable[..., Path], center: ControlCenter) -> None:
    install("neutral-clock")
    install("disk-tool")
    assert center.categories() == list(CATALOG.categories)
    assert center.entries("system") == [Item("clock", "Clock", "Set the date.", "")]
    assert [item.id for item in center.entries("disks")] == ["disks"]


def test_a_missing_tool_stays_visible(install: Callable[..., Path], center: ControlCenter) -> None:
    assert [item.notice for item in center.search("")] == [
        "Not installed (Mageia package: desk)",
        "Not installed",
    ]


def test_translates_what_it_displays(install: Callable[..., Path], settings: Path) -> None:
    center = ControlCenter(CATALOG, French(), (), settings)
    install("neutral-clock")
    assert center.categories()[0].name == "Système"
    assert center.entries("system") == [Item("clock", "Horloge", "Régler la date.", "")]
    assert center.entries("disks")[0].notice == "Pas installé"
    # The name of the tool too: it is the one that its window has.
    assert center.open("disks").message == "Outil de disques n’est pas installé."


@pytest.mark.parametrize(
    ("query", "expected"),
    [("REGLER", ["clock"]), ("horloge", ["clock"]), ("clock", []), ("", ["clock", "disks"])],
)
def test_searches_the_translated_texts(
    install: Callable[..., Path], settings: Path, query: str, expected: list[str]
) -> None:
    center = ControlCenter(CATALOG, French(), (), settings)
    assert [item.id for item in center.search(query)] == expected


def test_the_name_then_the_keywords_then_the_description(settings: Path) -> None:
    texts = {
        "described": ("Third", "", "Words."),
        "both": ("Second", "word", "x"),
        "named": ("Word", "", "x"),
    }
    tool = Alternative("Tool", ("tool",))
    entries = [
        Entry(identifier, "system", name, description, (tool,), keywords)
        for identifier, (name, keywords, description) in texts.items()
    ]
    # A real translation answers an empty text with the header of its file.
    header = French()
    header.gettext = lambda message: message or "Project-Id-Version: words"  # type: ignore[method-assign]
    center = ControlCenter(
        Catalog((Category("system", "System", "x"),), tuple(entries)), header, (), settings
    )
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
    assert waits(center)
    assert endings(center) == [Ending(False, "")]
    assert not waits(center)
    assert result.read_text(encoding="utf-8") == "the clock\n"


def test_opening_a_missing_tool_names_its_package(
    install: Callable[..., Path], center: ControlCenter
) -> None:
    message = "Desk Settings is not installed. The Mageia package to install is: desk"
    assert center.open("clock") == Answer(False, message)
    assert center.open("disks") == Answer(False, "Disk Tool is not installed.")
    assert not waits(center)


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
    settings: Path,
    appstream: str | None,
    installed: tuple[str, ...],
    expected: str | None,
) -> None:
    result = tmp_path / "result"
    for name in installed:
        install(name, f"echo {name} \"$@\" > '{result}'")
    tool = Alternative("Desk", ("desk",), "desk", appstream=appstream)
    entry = Entry("desk", "system", "Desk", "Settings.", (tool,))
    catalog = Catalog((Category("system", "System", "x"),), (entry,), (STORE, PACKAGES))
    center = ControlCenter(catalog, gettext.NullTranslations(), (), settings)
    if expected is None:
        message = "Desk is not installed. The Mageia package to install is: desk"
        assert center.open("desk") == center.install("desk") == Answer(False, message)
        assert not waits(center)
        return
    name = "Store" if expected.startswith("store") else "Package Tool"
    message = f'Desk is not installed. "Install" opens {name}, then Desk will open by itself.'
    assert center.open("desk") == Answer(False, message, can_install=True)
    assert center.install("desk") == Answer(True, f"Opening {name}...")
    # Closed without installing anything: a normal end.
    assert endings(center) == [Ending(False, "")]
    assert result.read_text(encoding="utf-8") == f"{expected}\n"


class Clock:
    """The time for the wait of an installation: nothing sleeps in these tests."""

    now = 0.0

    def monotonic(self) -> float:
        return self.now


@pytest.fixture
def clock(monkeypatch: pytest.MonkeyPatch) -> Clock:
    found = Clock()
    monkeypatch.setattr(awaited, "time", found)
    return found


@pytest.fixture
def shop(install: Callable[..., Path], settings: Path, clock: Clock) -> ControlCenter:
    """Three entries without any tool, and an installer that the test plays itself."""
    install("package-tool")
    tools = {
        "clock": (Alternative("Clock Tool", ("clock-tool",), "clock"),),
        "disks": (
            Alternative("Disk Tool", ("disk-tool",), "disk"),
            Alternative("Other Tool", ("other-tool",), "other"),
        ),
        "users": (Alternative("Root Tool", ("root-tool",), "root", root_window=True),),
    }
    entries = tuple(Entry(name, "system", name, f"{name}.", found) for name, found in tools.items())
    catalog = Catalog((Category("system", "System", "x"),), entries, (PACKAGES,))
    return ControlCenter(catalog, gettext.NullTranslations(), (), settings)


def looks(center: ControlCenter, clock: Clock, number: int) -> list[Answer]:
    """What the control center says in that many seconds, with one look at each."""
    said = []
    for _ in range(number):
        clock.now += 1
        said.append(center.arrival())
    return [answer for answer in said if answer]


def test_opens_the_installed_tool_once(
    install: Callable[..., Path], shop: ControlCenter, clock: Clock, tmp_path: Path
) -> None:
    assert shop.arrival() is None
    assert shop.install("clock").started
    # The installer ended, or is still open: it does not matter.
    endings(shop)
    assert looks(shop, clock, 60) == []
    assert waits(shop)
    opened = tmp_path / "opened"
    tool = install("clock-tool", f"echo x >> '{opened}'")
    assert looks(shop, clock, LOOKS - 1) == []
    # Gone for a moment, while the installer works: counted again.
    tool.rename(tool.with_name("draft"))
    assert looks(shop, clock, 1) == []
    tool.with_name("draft").rename(tool)
    assert looks(shop, clock, LOOKS - 1) == []
    message = "Clock Tool is installed and opens. You can close Package Tool."
    assert looks(shop, clock, 60) == [Answer(True, message)]
    assert endings(shop) == [Ending(False, "")]
    assert opened.read_text(encoding="utf-8") == "x\n"
    assert not waits(shop)


def test_says_nothing_of_an_installer_that_installed_nothing(
    install: Callable[..., Path], shop: ControlCenter, clock: Clock
) -> None:
    shop.install("clock")
    # Closed too early, or cancelled.
    assert endings(shop) == [Ending(False, "")]
    assert looks(shop, clock, PATIENCE) == []
    assert waits(shop)
    # Half an hour later, Arcana looks no more: the tool does not open by surprise.
    assert looks(shop, clock, 1) == []
    assert not waits(shop)
    install("clock-tool")
    assert looks(shop, clock, 10) == []


def test_opens_the_last_tool_that_was_asked_for(
    install: Callable[..., Path], shop: ControlCenter, clock: Clock
) -> None:
    shop.install("clock")
    shop.install("disks")
    install("clock-tool")
    assert looks(shop, clock, 10) == []
    # Not the one that was asked for.
    install("other-tool")
    assert looks(shop, clock, 10) == []
    install("disk-tool")
    message = "Disk Tool is installed and opens. You can close Package Tool."
    assert looks(shop, clock, 10) == [Answer(True, message)]
    endings(shop, 2)


def test_does_not_open_again_what_the_user_opened(
    install: Callable[..., Path], shop: ControlCenter, clock: Clock
) -> None:
    shop.install("clock")
    # The tool is not there yet: nothing opens, and the wait goes on.
    assert not shop.open("clock").started
    assert not shop.open("disks").started
    install("clock-tool")
    install("disk-tool")
    # Another entry changes nothing.
    assert shop.open("disks").started
    assert looks(shop, clock, LOOKS - 1) == []
    assert shop.open("clock").started
    assert looks(shop, clock, 10) == []
    endings(shop, 3)
    assert not waits(shop)


def test_an_installed_tool_that_cannot_open_says_why(
    install: Callable[..., Path], shop: ControlCenter, clock: Clock, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("WAYLAND_DISPLAY", "wayland-0")
    monkeypatch.delenv("XAUTHORITY", raising=False)
    shop.install("users")
    install("root-tool")
    (answer,) = looks(shop, clock, 10)
    assert answer.message.startswith("Root Tool cannot open in this Wayland session.")
    assert (answer.started, answer.error) == (False, True)
    endings(shop)


def test_does_not_wait_for_an_installer_that_did_not_start(
    install: Callable[..., Path], shop: ControlCenter, clock: Clock
) -> None:
    install("package-tool", first_line="not a program")
    assert shop.install("clock").error
    assert not waits(shop)


@pytest.mark.parametrize(
    "tool",
    [
        Alternative("Store", ("store-front",), None, appstream="org.store"),
        # A package does not start a service.
        Alternative("Page", ("page",), "page", needs=("/run/service",)),
    ],
)
def test_offers_nothing_that_a_package_cannot_bring(
    install: Callable[..., Path], settings: Path, tool: Alternative
) -> None:
    install("store")
    install("package-tool")
    entry = Entry("page", "system", "Page", "Settings.", (tool,))
    catalog = Catalog((Category("system", "System", "x"),), (entry,), (STORE, PACKAGES))
    assert not ControlCenter(catalog, gettext.NullTranslations(), (), settings).open("page").can_install


def test_explains_a_refusal_of_the_system(install: Callable[..., Path], center: ControlCenter) -> None:
    install("disk-tool", first_line="not a program")
    answer = center.open("disks")
    assert not answer.started
    assert answer.message == "Disk Tool could not start. Reason given by the system: Exec format error"
    assert answer.error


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


@pytest.mark.parametrize(("status", "error"), [(255, False), (127, False), (0, False), (254, True)])
def test_a_tool_may_have_its_own_way_to_say_no(
    install: Callable[..., Path], settings: Path, status: int, error: bool
) -> None:
    tool = Alternative("Update Tool", ("update-tool",), cancel_status=255)
    entry = Entry("updates", "system", "Updates", "Install the new versions.", (tool,))
    center = ControlCenter(replace(CATALOG, entries=(entry,)), gettext.NullTranslations(), (), settings)
    install("update-tool", f"exit {status}")
    assert center.open("updates").started
    (ending,) = endings(center)
    assert ending.error == error
    if not error:
        assert ending.message == ("Update Tool was not opened." if status else "")


def choices(center: ControlCenter, entry_id: str = "clock") -> list[tuple[str, str, bool]]:
    (item,) = [item for item in center.search("") if item.id == entry_id]
    return [(choice.command, choice.name, choice.current) for choice in item.choices]


def test_one_tool_is_not_a_choice(install: Callable[..., Path], center: ControlCenter) -> None:
    install("desk-settings")
    install("disk-tool")
    assert [(item.choices, item.has_choice) for item in center.search("")] == [((), False), ((), False)]


def test_the_user_prefers_another_tool_and_goes_back(
    install: Callable[..., Path], center: ControlCenter, settings: Path, tmp_path: Path
) -> None:
    result = tmp_path / "result"
    install("neutral-clock", f"echo neutral > '{result}'")
    install("desk-settings", f"echo desk > '{result}'")
    (item,) = center.entries("system")
    assert item.choices == (
        Choice("desk-settings", "Desk Settings", True),
        Choice("neutral-clock", "Neutral Clock", False),
    )
    assert not item.has_choice
    assert center.prefer("clock", "neutral-clock") == ""
    # At once, in the list of the category and in the search.
    assert center.entries("system")[0].has_choice
    assert choices(center) == [
        ("desk-settings", "Desk Settings", False),
        ("neutral-clock", "Neutral Clock", True),
    ]
    assert center.open("clock") == Answer(True, "Opening Neutral Clock...")
    assert endings(center) == [Ending(False, "")]
    assert result.read_text(encoding="utf-8") == "neutral\n"
    # Another Arcana, later: the choice is in the file.
    again = ControlCenter(CATALOG, gettext.NullTranslations(), ("DESK",), settings)
    assert choices(again) == choices(center)
    # Back to the default choice: the line of the entry goes away.
    assert center.prefer("clock", "") == ""
    assert settings.read_text(encoding="utf-8") == '{\n  "tools": {}\n}\n'
    assert not center.entries("system")[0].has_choice
    assert center.open("clock") == Answer(True, "Opening Desk Settings...")
    assert endings(center) == [Ending(False, "")]
    assert result.read_text(encoding="utf-8") == "desk\n"


def test_a_preferred_tool_that_was_removed_comes_back_with_it(
    install: Callable[..., Path], center: ControlCenter, settings: Path
) -> None:
    removed = install("neutral-clock")
    install("desk-settings")
    assert center.prefer("clock", "neutral-clock") == ""
    removed.unlink()
    # The default tool opens, without a word, and the choice stays written.
    (item,) = center.entries("system")
    assert (item.choices, item.has_choice, item.notice) == ((), True, "")
    assert center.open("clock") == Answer(True, "Opening Desk Settings...")
    assert "neutral-clock" in settings.read_text(encoding="utf-8")
    install("neutral-clock")
    assert choices(center) == [
        ("desk-settings", "Desk Settings", False),
        ("neutral-clock", "Neutral Clock", True),
    ]
    endings(center)


@pytest.mark.parametrize("content", ["{", '{"tools": {"clock": "no-such-tool"}}', '{"tools": {"clock": 3}}'])
def test_a_file_that_says_nothing_useful_changes_nothing(
    install: Callable[..., Path], center: ControlCenter, settings: Path, content: str
) -> None:
    install("neutral-clock")
    install("desk-settings")
    settings.parent.mkdir(parents=True)
    settings.write_text(content, encoding="utf-8")
    assert choices(center) == [
        ("desk-settings", "Desk Settings", True),
        ("neutral-clock", "Neutral Clock", False),
    ]
    assert center.open("clock") == Answer(True, "Opening Desk Settings...")
    endings(center)


def test_says_why_a_choice_was_not_kept(center: ControlCenter, settings: Path) -> None:
    # A file in the place of the folder: the system refuses, whoever runs the tests.
    settings.parent.parent.mkdir()
    settings.parent.write_text("not a folder", encoding="utf-8")
    said = center.prefer("clock", "neutral-clock")
    assert said.startswith("Your choice could not be saved. Reason given by the system: ")
    assert said.endswith(("File exists", "Not a directory"))
    assert center.choose_view("list") == said
    assert center.view() == "icons"


def test_keeps_the_view(center: ControlCenter, settings: Path) -> None:
    assert center.view() == "icons"
    assert center.choose_view("list") == ""
    assert center.view() == chosen_view(settings) == "list"


def test_reads_the_file_once_for_a_list(
    install: Callable[..., Path], center: ControlCenter, monkeypatch: pytest.MonkeyPatch
) -> None:
    install("neutral-clock")
    install("disk-tool")
    reads: list[Path] = []

    def counted(path: Path) -> dict[str, str]:
        reads.append(path)
        return preferred_tools(path)

    monkeypatch.setattr("arcana.core.control_center.preferred_tools", counted)
    assert len(center.search("")) == 2
    assert len(reads) == 1
    assert len(center.entries("system")) == 1
    assert len(reads) == 2


def test_does_not_open_a_window_of_root_that_the_session_refuses(
    install: Callable[..., Path], settings: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    tools = (
        Alternative("Root Tool", ("root-tool",), root_window=True),
        Alternative("Own Tool", ("own-tool",)),
    )
    entry = Entry("disks", "disks", "Partitions", "Create partitions.", tools)
    center = ControlCenter(replace(CATALOG, entries=(entry,)), gettext.NullTranslations(), (), settings)
    for tool in tools:
        install(tool.command[0])
    monkeypatch.setenv("WAYLAND_DISPLAY", "wayland-0")
    monkeypatch.delenv("XAUTHORITY", raising=False)
    answer = center.open("disks")
    assert not answer.started
    assert answer.message.startswith("Root Tool cannot open in this Wayland session.")
    # Nothing was started, and there is nothing to install.
    assert not waits(center)
    assert not answer.can_install
    assert answer.error
    # Another tool of the entry opens, and the first one too when the session lets it.
    center.prefer("disks", "own-tool")
    assert center.open("disks").started
    center.prefer("disks", "")
    monkeypatch.setenv("XAUTHORITY", "/run/key")
    assert center.open("disks").started
    endings(center)
