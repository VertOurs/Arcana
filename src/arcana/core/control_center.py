# SPDX-License-Identifier: GPL-2.0-or-later
"""What the window shows and does, in the language of the user. The interface only displays it."""

from __future__ import annotations

import gettext
import os
import shlex
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path

from arcana.core.awaited import Awaited
from arcana.core.catalog import Alternative, Catalog, Category, Entry
from arcana.core.launcher import Launcher
from arcana.core.privileges import can_show_root_window
from arcana.core.search import search
from arcana.core.selection import choose, installation, is_shown, offered, suggest
from arcana.core.settings import choose_view, chosen_view, prefer_tool, preferred_tools

# Exit statuses of pkexec, passed on by the tools that use it. Both can mean that the user closed
# the password window: 126 by its manual page, 127 with the password window of Plasma (ADR 0009).
NOT_OPENED = (126, 127)


@dataclass(frozen=True)
class Choice:
    """A tool that the user may prefer for an entry."""

    # The first word of its command: what the settings of the user keep.
    command: str
    name: str
    # Whether it is the one that the entry opens now.
    current: bool


@dataclass(frozen=True)
class Item:
    """An entry, ready to be displayed."""

    id: str
    name: str
    description: str
    # Why the entry cannot be opened. Empty when its tool is installed.
    notice: str
    # The tools that the user may prefer, the default one first. Empty without a choice to make.
    choices: tuple[Choice, ...] = ()
    # Whether the user chose a tool for this entry, even one that is not offered now.
    has_choice: bool = False


@dataclass(frozen=True)
class Answer:
    """What happened when the user opened an entry, or asked to install its tool."""

    started: bool
    message: str
    # Whether install() can open something for the missing tool.
    can_install: bool = False
    # Something went wrong. A tool that is only missing is not an error.
    error: bool = False


@dataclass(frozen=True)
class Ending:
    """What to say about a tool that ended."""

    # An error stays on the screen. The rest is only a reminder that goes away.
    error: bool
    # Empty after a normal end.
    message: str


class ControlCenter:
    def __init__(
        self,
        catalog: Catalog,
        translations: gettext.NullTranslations,
        desktops: Sequence[str],
        settings: Path,
    ) -> None:
        self._catalog = catalog
        self._translations = translations
        self._desktops = desktops
        # The file that keeps the tools that the user prefers. It may not exist.
        self._settings = settings
        # An entry that has nothing to open on this desktop is not there at all.
        self._shown = [entry for entry in catalog.entries if is_shown(entry, desktops)]
        self._launcher = Launcher()
        # The last tool that the user asked to install, as long as it is not there.
        self._awaited: Awaited | None = None

    def categories(self) -> list[Category]:
        """Every category that has something to show, with its translated name."""
        used = {entry.category for entry in self._shown}
        return [
            Category(category.id, self._translations.gettext(category.name), category.icon)
            for category in self._catalog.categories
            if category.id in used
        ]

    def entries(self, category_id: str) -> list[Item]:
        """The entries of a category."""
        # The file is read once for the whole list.
        preferred = preferred_tools(self._settings)
        return [self._item(entry, preferred) for entry in self._shown if entry.category == category_id]

    def search(self, query: str) -> list[Item]:
        """The entries of every category that answer a query, by their translated texts, the best first."""
        preferred = preferred_tools(self._settings)
        items = [(self._item(entry, preferred), self._translate(entry.keywords)) for entry in self._shown]
        # In this order of importance (search.py).
        return search(query, ((item, (item.name, words, item.description)) for item, words in items))

    def open(self, entry_id: str) -> Answer:
        """Start the tool of an entry."""
        entry = self._entry(entry_id)
        # Looked up again: the user may have installed the tool since the entry was displayed.
        tool = choose(entry, self._desktops, preferred_tools(self._settings).get(entry_id))
        if tool is None:
            missing = suggest(entry, self._desktops)
            installer = installation(self._catalog.installers, missing)
            return Answer(False, self._missing(missing, installer), installer is not None)
        if self._awaited and self._awaited.entry == entry:
            # Opened by the user before Arcana did it.
            self._awaited = None
        return self._start(tool)

    def install(self, entry_id: str) -> Answer:
        """Start what installs the missing tool of an entry. The user decides there.

        Once it is installed, arrival() opens it.
        """
        entry = self._entry(entry_id)
        missing = suggest(entry, self._desktops)
        installer = installation(self._catalog.installers, missing)
        if installer is None:
            # Removed since the button was displayed.
            return Answer(False, self._missing(missing, installer))
        answer = self._start(installer)
        if answer.started:
            # The last tool that the user asked for wins.
            self._awaited = Awaited(entry, missing, installer)
        return answer

    def arrival(self) -> Answer | None:
        """Look for the tool that the user asked to install, and open it once it is there.

        Returns what to say then, and None the rest of the time: nothing is said of an installer that
        was closed without installing anything.
        """
        awaited = self._awaited
        if awaited is None:
            return None
        arrived = awaited.is_there()
        if arrived or awaited.is_too_late:
            self._awaited = None
        if not arrived:
            return None
        answer = self._start(awaited.tool)
        if not answer.started:
            return answer
        message = self._translations.gettext("{tool} is installed and opens. You can close {installer}.")
        return Answer(
            True, message.format(tool=self._name(awaited.tool), installer=self._name(awaited.installer))
        )

    def prefer(self, entry_id: str, command: str) -> str:
        """Keep the tool that the user prefers for an entry, by the first word of its command.

        An empty command goes back to the default choice. Returns what to say when the choice could
        not be kept, or an empty text.
        """
        try:
            prefer_tool(self._settings, entry_id, command or None)
        except OSError as error:
            return self._not_saved(error)
        return ""

    def view(self) -> str:
        """How the window shows the entries: a value of VIEWS (settings.py)."""
        return chosen_view(self._settings)

    def choose_view(self, view: str) -> str:
        """Keep the view that the user chose. Returns the same as prefer()."""
        try:
            choose_view(self._settings, view)
        except OSError as error:
            return self._not_saved(error)
        return ""

    def _not_saved(self, error: OSError) -> str:
        message = self._translations.gettext(
            "Your choice could not be saved. Reason given by the system: {reason}"
        )
        return message.format(reason=error.strerror)

    def _entry(self, entry_id: str) -> Entry:
        return next(entry for entry in self._shown if entry.id == entry_id)

    def _start(self, tool: Alternative) -> Answer:
        # The tool gets the same variables. It would end with status 0, or stay without a window.
        if tool.root_window and not can_show_root_window(os.environ):
            message = self._translations.gettext(
                "{tool} cannot open in this Wayland session. "
                "Log out, choose an X11 session on the login screen, then try again."
            )
            return Answer(False, message.format(tool=self._name(tool)), error=True)
        try:
            self._launcher.start(tool)
        except OSError as error:
            message = self._translations.gettext(
                "{tool} could not start. Reason given by the system: {reason}"
            )
            return Answer(False, message.format(tool=self._name(tool), reason=error.strerror), error=True)
        return Answer(True, self._translations.gettext("Opening {tool}...").format(tool=self._name(tool)))

    @property
    def is_waiting(self) -> bool:
        """Tell whether a tool is still open or awaited: only then can ``endings`` and ``arrival`` find
        something."""
        return self._launcher.is_waiting or self._awaited is not None

    def endings(self) -> list[Ending]:
        """What to say about each tool that ended since the last call."""
        return [self._ending(tool, status) for tool, status in self._launcher.ended()]

    def _name(self, tool: Alternative) -> str:
        """The name of a tool, as its own window has it. Only displayed: the settings keep its command."""
        return self._translations.gettext(tool.tool)

    def _translate(self, text: str) -> str:
        """Translate an optional text: gettext answers an empty one with the header of its file."""
        return self._translations.gettext(text) if text else ""

    def _item(self, entry: Entry, preferred: Mapping[str, str]) -> Item:
        tools = offered(entry, self._desktops)
        # The same rule as open(): a tool that is not offered any more leaves the default one.
        current = choose(entry, self._desktops, preferred.get(entry.id))
        choices = [Choice(tool.command[0], self._name(tool), tool == current) for tool in tools]
        return Item(
            id=entry.id,
            name=self._translations.gettext(entry.name),
            description=self._translations.gettext(entry.description),
            notice="" if tools else self._notice(entry),
            choices=tuple(choices) if len(choices) > 1 else (),
            has_choice=entry.id in preferred,
        )

    def _notice(self, entry: Entry) -> str:
        package = suggest(entry, self._desktops).package
        if package is None:
            return self._translations.gettext("Not installed")
        return self._translations.gettext("Not installed (Mageia package: {package})").format(package=package)

    def _missing(self, tool: Alternative, installer: Alternative | None) -> str:
        if installer:
            message = self._translations.gettext(
                '{tool} is not installed. "Install" opens {installer}, then {tool} will open by itself.'
            )
            return message.format(tool=self._name(tool), installer=self._name(installer))
        if tool.package is None:
            return self._translations.gettext("{tool} is not installed.").format(tool=self._name(tool))
        message = self._translations.gettext(
            "{tool} is not installed. The Mageia package to install is: {package}"
        )
        return message.format(tool=self._name(tool), package=tool.package)

    def _ending(self, tool: Alternative, status: int) -> Ending:
        if status == 0:
            return Ending(False, "")
        if status in (*NOT_OPENED, tool.cancel_status):
            message = self._translations.gettext("{tool} was not opened.")
            return Ending(False, message.format(tool=self._name(tool)))
        message = self._translations.gettext(
            "{tool} stopped with an error (status {status}). "
            "To see the details, run this command in a terminal: {command}"
        )
        text = message.format(tool=self._name(tool), status=status, command=shlex.join(tool.command))
        return Ending(True, text)
