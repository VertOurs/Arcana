# SPDX-License-Identifier: GPL-2.0-or-later
"""The catalog of tools: reads the TOML file and checks it (ADR 0004, ADR 0009)."""

from __future__ import annotations

import re
import tomllib
from collections.abc import Iterable
from dataclasses import dataclass
from pathlib import Path
from typing import TypeIs

CATALOG = Path(__file__).parent.parent / "data" / "catalog.toml"
IDENTIFIER = re.compile(r"[a-z0-9]+(-[a-z0-9]+)*")
# A command name, found in the folders of the system (commands.py): no folder, no argument.
COMMAND_NAME = re.compile(r"[^\s/]+")

# What Arcana writes in the command of an installer: the name of a field of an alternative.
PLACEHOLDER = re.compile(r"\{([^{}]*)\}")

ROOT_FIELDS = ("installer", "category", "entry")
INSTALLER_FIELDS = ("tool", "command", "steps")
CATEGORY_FIELDS = ("id", "name", "icon")
ENTRY_FIELDS = (
    "id",
    "category",
    "name",
    "description",
    "keywords",
    "about_change",
    "change_is_risky",
    "advice",
    "advice_without",
    "alternative",
)
ALTERNATIVE_FIELDS = (
    "tool",
    "command",
    "needs",
    "package",
    "appstream",
    "desktops",
    "elsewhere",
    "root_window",
    "asks_password",
    "cancel_status",
    "note",
)
# The fields that name a tool for an installer.
NAMES = ("package", "appstream")


class CatalogError(Exception):
    """The catalog cannot be used. The message names the file, the entry and the field."""


@dataclass(frozen=True)
class Category:
    """A group of entries, on the left of the window."""

    id: str
    name: str
    icon: str


@dataclass(frozen=True)
class Installer:
    """A graphical tool that installs the others."""

    tool: str
    # One item holds "{package}" or "{appstream}", replaced by what the catalog says of the missing tool.
    command: tuple[str, ...]
    # The field that its command holds.
    name: str
    # What the user does in its window until the missing tool is there. Without it, Arcana says nothing.
    steps: str = ""


@dataclass(frozen=True)
class Alternative:
    """A tool that can do the work of an entry."""

    tool: str
    command: tuple[str, ...]
    package: str | None = None
    desktops: tuple[str, ...] = ()
    # Files or folders without which the command opens nothing useful. "*" stands for any letters.
    needs: tuple[str, ...] = ()
    # Its name in the AppStream data of Mageia, only when the installer cannot take another version for it.
    appstream: str | None = None
    # A tool of one desktop that does the same work on the others: the user may prefer it there.
    elsewhere: bool = False
    # Its window runs as root, on X11: some Wayland sessions refuse it.
    root_window: bool = False
    # It asks for a password when it opens. Not the same as root_window: polkit lets some tools go through.
    asks_password: bool = False
    # Its exit status when the user refuses its first question. Without it, that end is an error.
    cancel_status: int | None = None
    # A few words that help to choose between the tools of an entry.
    note: str = ""
    # Only for the tool that installs another one: the field of Installer.
    steps: str = ""


@dataclass(frozen=True)
class Entry:
    """Something the user can do, and the tools that do it, in order of preference."""

    id: str
    category: str
    name: str
    description: str
    alternatives: tuple[Alternative, ...]
    # Other words that people type to find it, with ";" between them, as in a desktop file.
    keywords: str = ""
    # What to know before another tool is chosen, and whether that can do harm.
    about_change: str = ""
    change_is_risky: bool = False
    # What to say when a tool of the entry opens while a file or a folder of the system is not there.
    advice: str = ""
    advice_without: str = ""


@dataclass(frozen=True)
class Catalog:
    categories: tuple[Category, ...]
    entries: tuple[Entry, ...]
    installers: tuple[Installer, ...] = ()


class _Table:
    """A table of the TOML file, and its place for the error messages."""

    def __init__(self, place: str, values: dict[str, object], fields: Iterable[str]) -> None:
        self.place = place
        self.values = values
        for field in values:
            if field not in fields:
                raise self.error(field, "unknown field")

    def error(self, field: str, problem: str) -> CatalogError:
        return CatalogError(f'{self.place}, field "{field}": {problem}')

    def value(self, field: str) -> object:
        if field not in self.values:
            raise self.error(field, "missing")
        return self.values[field]

    def text(self, field: str) -> str:
        value = self.value(field)
        if not _is_text(value):
            raise self.error(field, "must be a text, not empty, without spaces around it")
        return value

    def texts(self, field: str) -> tuple[str, ...]:
        value = self.value(field)
        if not isinstance(value, list) or not value:
            raise self.error(field, "must be a list of texts, not empty")
        texts = tuple(item for item in value if _is_text(item))
        if len(texts) != len(value):
            raise self.error(field, "every item must be a text, not empty, without spaces around it")
        return texts

    def flag(self, field: str) -> bool:
        """A field that is only written when it is true."""
        if field not in self.values:
            return False
        if self.values[field] is not True:
            raise self.error(field, "must be true, or left out")
        return True

    def words(self, field: str) -> str:
        """A text that may be left out."""
        return self.text(field) if field in self.values else ""

    def status(self, field: str) -> int | None:
        """An exit status that may be left out. 0 is already a normal end."""
        value = self.values.get(field)
        # In Python, true is a number too.
        if value is None or (type(value) is int and 0 < value < 256):
            return value
        raise self.error(field, "must be a number from 1 to 255")

    def tables(self, field: str) -> list[dict[str, object]]:
        value = self.value(field)
        if not isinstance(value, list) or not value or not all(isinstance(item, dict) for item in value):
            raise self.error(field, f"must be written as [[{field}]] tables")
        return value

    def identifier(self, known: Iterable[str]) -> str:
        identifier = self.text("id")
        if not IDENTIFIER.fullmatch(identifier):
            raise self.error("id", "only small letters, digits and hyphens")
        if identifier in known:
            raise self.error("id", "already used")
        return identifier


def _is_text(value: object) -> TypeIs[str]:
    return isinstance(value, str) and value != "" and value == value.strip()


def _place(parent: str, kind: str, number: int, values: dict[str, object]) -> str:
    """Name a table by its id, or by its position when it has none."""
    identifier = values.get("id")
    return f'{parent}, {kind} "{identifier}"' if identifier else f"{parent}, {kind} number {number}"


def _command(table: _Table) -> tuple[str, ...]:
    command = table.texts("command")
    if not COMMAND_NAME.fullmatch(command[0]):
        raise table.error("command", "the first item must be a command name, without folder or arguments")
    return command


def _installer(table: _Table) -> Installer:
    command = _command(table)
    names = PLACEHOLDER.findall(" ".join(command[1:]))
    if len(names) != 1 or names[0] not in NAMES:
        raise table.error("command", 'its arguments must hold "{package}" or "{appstream}", once')
    return Installer(table.text("tool"), command, names[0], table.words("steps"))


def _alternative(table: _Table) -> Alternative:
    command = _command(table)
    needs = table.texts("needs") if "needs" in table.values else ()
    if not all(path.startswith("/") for path in needs):
        raise table.error("needs", 'every item must be a full path, which starts with "/"')
    desktops = table.texts("desktops") if "desktops" in table.values else ()
    elsewhere = table.flag("elsewhere")
    if elsewhere and not desktops:
        raise table.error("elsewhere", 'only for a tool that has the field "desktops"')
    return Alternative(
        tool=table.text("tool"),
        command=command,
        package=table.text("package") if "package" in table.values else None,
        desktops=desktops,
        needs=needs,
        appstream=table.text("appstream") if "appstream" in table.values else None,
        elsewhere=elsewhere,
        root_window=table.flag("root_window"),
        asks_password=table.flag("asks_password"),
        cancel_status=table.status("cancel_status"),
        note=table.words("note"),
    )


def _entry(table: _Table, known: Iterable[str], categories: Iterable[str]) -> Entry:
    identifier = table.identifier(known)
    category = table.text("category")
    if category not in categories:
        raise table.error("category", f'there is no category "{category}"')
    alternatives = [
        _alternative(_Table(f"{table.place}, alternative {number}", values, ALTERNATIVE_FIELDS))
        for number, values in enumerate(table.tables("alternative"), start=1)
    ]
    # The settings of the user name a tool of an entry by the first word of its command, and the window
    # shows it by its name.
    for problem, words in (
        ("two tools start with the command", [tool.command[0] for tool in alternatives]),
        ("two tools have the name", [tool.tool for tool in alternatives]),
    ):
        twice = sorted({word for word in words if words.count(word) > 1})
        if twice:
            raise table.error("alternative", f'{problem} "{twice[0]}"')
    about_change = table.words("about_change")
    change_is_risky = table.flag("change_is_risky")
    if change_is_risky and not about_change:
        raise table.error("change_is_risky", 'only with the field "about_change", which says the risk')
    advice, advice_without = table.words("advice"), table.words("advice_without")
    if (advice != "") != advice_without.startswith("/"):
        raise table.error(
            "advice", 'only with the field "advice_without", a full path, which starts with "/"'
        )
    return Entry(
        id=identifier,
        category=category,
        name=table.text("name"),
        description=table.text("description"),
        alternatives=tuple(alternatives),
        keywords=table.words("keywords"),
        about_change=about_change,
        change_is_risky=change_is_risky,
        advice=advice,
        advice_without=advice_without,
    )


def load_catalog(path: Path = CATALOG) -> Catalog:
    """Read the catalog. Raises CatalogError at the first problem."""
    file = path.name
    try:
        content = tomllib.loads(path.read_text(encoding="utf-8"))
    except OSError as error:
        raise CatalogError(f"{file}: cannot be read: {error.strerror}") from error
    except ValueError as error:
        raise CatalogError(f"{file}: not a valid TOML file: {error}") from error

    root = _Table(file, content, ROOT_FIELDS)
    installers = [
        _installer(_Table(_place(file, "installer", number, values), values, INSTALLER_FIELDS))
        for number, values in enumerate(
            root.tables("installer") if "installer" in root.values else [], start=1
        )
    ]

    categories: dict[str, Category] = {}
    for number, values in enumerate(root.tables("category"), start=1):
        table = _Table(_place(file, "category", number, values), values, CATEGORY_FIELDS)
        identifier = table.identifier(categories)
        categories[identifier] = Category(identifier, table.text("name"), table.text("icon"))

    entries: dict[str, Entry] = {}
    for number, values in enumerate(root.tables("entry"), start=1):
        table = _Table(_place(file, "entry", number, values), values, ENTRY_FIELDS)
        entry = _entry(table, entries, categories)
        entries[entry.id] = entry

    used = {entry.category for entry in entries.values()}
    for identifier in categories:
        if identifier not in used:
            raise CatalogError(f'{file}, category "{identifier}": no entry uses it')
    return Catalog(tuple(categories.values()), tuple(entries.values()), tuple(installers))
