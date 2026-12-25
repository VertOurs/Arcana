# SPDX-License-Identifier: GPL-2.0-or-later
"""What the window shows and does, in the language of the user. The interface only displays it."""

from __future__ import annotations

import gettext
import shlex
from collections.abc import Sequence
from dataclasses import dataclass

from arcana.core.catalog import Alternative, Catalog, Category, Entry
from arcana.core.launcher import Launcher
from arcana.core.search import matches
from arcana.core.selection import choose, suggest

# Exit statuses of pkexec, passed on by the tools that use it.
PASSWORD_WINDOW_CLOSED = 126
NOT_STARTED = 127


@dataclass(frozen=True)
class Item:
    """An entry, ready to be displayed."""

    id: str
    name: str
    description: str
    icon: str
    # Why the entry cannot be opened. Empty when its tool is installed.
    notice: str


@dataclass(frozen=True)
class Answer:
    """What happened when the user opened an entry."""

    started: bool
    message: str


class ControlCenter:
    def __init__(
        self, catalog: Catalog, translations: gettext.NullTranslations, desktops: Sequence[str]
    ) -> None:
        self._catalog = catalog
        self._translations = translations
        self._desktops = desktops
        self._launcher = Launcher()

    def categories(self) -> list[Category]:
        """Every category, with its translated name."""
        return [
            Category(category.id, self._translations.gettext(category.name), category.icon)
            for category in self._catalog.categories
        ]

    def entries(self, category_id: str) -> list[Item]:
        """The entries of a category."""
        return [self._item(entry) for entry in self._catalog.entries if entry.category == category_id]

    def search(self, query: str) -> list[Item]:
        """The entries of every category whose translated name or description holds the words.

        A name says more than a description: the entries whose name holds the words come first.
        """
        items = map(self._item, self._catalog.entries)
        found = [item for item in items if matches(query, item.name, item.description)]
        # sorted() keeps the order of the catalog among equals.
        return sorted(found, key=lambda item: not matches(query, item.name))

    def open(self, entry_id: str) -> Answer:
        """Start the tool of an entry."""
        entry = next(entry for entry in self._catalog.entries if entry.id == entry_id)
        # Looked up again: the user may have installed the tool since the entry was displayed.
        tool = choose(entry, self._desktops)
        if tool is None:
            return Answer(False, self._missing(suggest(entry, self._desktops)))
        try:
            self._launcher.start(tool)
        except OSError as error:
            message = self._translations.gettext(
                "{tool} could not start. Reason given by the system: {reason}"
            )
            return Answer(False, message.format(tool=tool.tool, reason=error.strerror))
        return Answer(True, self._translations.gettext("Opening {tool}...").format(tool=tool.tool))

    @property
    def is_waiting(self) -> bool:
        """Tell whether a tool is still open: only then can ``errors`` find something."""
        return self._launcher.is_waiting

    def errors(self) -> list[str]:
        """Messages about the tools that stopped with an error since the last call."""
        return [
            self._error(tool, status)
            for tool, status in self._launcher.ended()
            if status not in (0, PASSWORD_WINDOW_CLOSED)
        ]

    def _item(self, entry: Entry) -> Item:
        return Item(
            id=entry.id,
            name=self._translations.gettext(entry.name),
            description=self._translations.gettext(entry.description),
            icon=entry.icon,
            notice=self._notice(entry),
        )

    def _notice(self, entry: Entry) -> str:
        if choose(entry, self._desktops):
            return ""
        package = suggest(entry, self._desktops).package
        if package is None:
            return self._translations.gettext("Not installed")
        return self._translations.gettext("Not installed (Mageia package: {package})").format(package=package)

    def _missing(self, tool: Alternative) -> str:
        if tool.package is None:
            return self._translations.gettext("{tool} is not installed.").format(tool=tool.tool)
        message = self._translations.gettext(
            "{tool} is not installed. The Mageia package to install is: {package}"
        )
        return message.format(tool=tool.tool, package=tool.package)

    def _error(self, tool: Alternative, status: int) -> str:
        if status == NOT_STARTED:
            message = self._translations.gettext(
                "{tool} did not start: permission was refused, or an error prevented it."
            )
            return message.format(tool=tool.tool)
        message = self._translations.gettext(
            "{tool} stopped with an error (status {status}). "
            "To see the details, run this command in a terminal: {command}"
        )
        return message.format(tool=tool.tool, status=status, command=shlex.join(tool.command))
