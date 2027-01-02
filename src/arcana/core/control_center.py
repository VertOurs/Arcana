# SPDX-License-Identifier: GPL-2.0-or-later
"""What the window shows and does, in the language of the user. The interface only displays it."""

from __future__ import annotations

import gettext
import os
import shlex
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, replace
from pathlib import Path

from arcana.core.awaited import Awaited
from arcana.core.catalog import Alternative, Catalog, Category, Entry
from arcana.core.launcher import Launcher
from arcana.core.privileges import can_show_root_window
from arcana.core.search import search
from arcana.core.selection import (
    choose,
    exists,
    installation,
    is_incomplete,
    is_installed,
    is_shown,
    listed,
    suggest,
)
from arcana.core.settings import choose_view, chosen_view, forget_tools, prefer_tool, preferred_tools

# Exit statuses of pkexec, passed on by the tools that use it. Both can mean that the user closed
# the password window: 126 by its manual page, 127 with the password window of Plasma (ADR 0009).
NOT_OPENED = (126, 127)


@dataclass(frozen=True)
class Item:
    """An entry, ready to be displayed."""

    id: str
    name: str
    description: str
    # Why the entry cannot be opened. Empty when its tool is installed.
    notice: str
    # Whether several tools can open it, installed or not: the entry is then in tasks().
    can_change: bool = False
    # Whether the tool that opens it asks for a password. Never when nothing is installed.
    asks_password: bool = False


@dataclass(frozen=True)
class Tool:
    """A tool of an entry, in the window "Choose the tools"."""

    # The first word of its command: what the settings of the user keep.
    command: str
    name: str
    # A few words that help to choose.
    note: str
    # Why it cannot be chosen. Empty when it is installed.
    notice: str
    # Whether install_tool() can open something for it.
    can_install: bool
    # Whether it asks for a password when it opens.
    asks_password: bool
    # Whether it is the one that the entry opens now, and the one that it opens without any choice.
    current: bool
    default: bool


@dataclass(frozen=True)
class Task:
    """An entry that several tools can open, in the window "Choose the tools"."""

    id: str
    name: str
    # The name of the tool that opens it now, or that nothing is installed.
    current: str
    # What to know before another tool is chosen, and whether that can do harm.
    about_change: str
    change_is_risky: bool
    tools: tuple[Tool, ...]


@dataclass(frozen=True)
class Answer:
    """What happened when the user opened an entry, or asked to install its tool."""

    started: bool
    message: str
    # Whether install() can open something for the missing tool.
    can_install: bool = False
    # Something went wrong. A tool that is only missing is not an error.
    error: bool = False
    # What the user must do before the tool that opens is of any use. Most often empty.
    advice: str = ""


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
            return Answer(False, self._missing(entry, missing, installer), installer is not None)
        if self._awaited and self._awaited.opens and self._awaited.entry == entry:
            # Opened by the user before Arcana did it.
            self._awaited = None
        answer = self._start(tool)
        return replace(answer, advice=self._advice(entry)) if answer.started else answer

    def install(self, entry_id: str) -> Answer:
        """Start what installs the missing tool of an entry. The user decides there.

        Once it is installed, arrival() opens it.
        """
        entry = self._entry(entry_id)
        return self._install(entry, suggest(entry, self._desktops), opens=True)

    def install_tool(self, entry_id: str, command: str) -> Answer:
        """Start what installs a tool that the user would like for an entry.

        Once it is installed, arrival() makes it the tool of the entry, without opening it.
        """
        entry = self._entry(entry_id)
        tool = next(tool for tool in entry.alternatives if tool.command[0] == command)
        return self._install(entry, tool, opens=False)

    def _install(self, entry: Entry, tool: Alternative, opens: bool) -> Answer:
        installer = installation(self._catalog.installers, tool)
        if installer is None:
            # Removed since the button was displayed.
            return Answer(False, self._missing(entry, tool, installer))
        answer = self._start(installer)
        if answer.started:
            # The last tool that the user asked for wins.
            self._awaited = Awaited(entry, tool, installer, opens)
        return answer

    def arrival(self) -> Answer | None:
        """Look for the tool that the user asked to install, and open it, or prefer it, once it is there.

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
        if not awaited.opens:
            problem = self.prefer(awaited.entry.id, awaited.tool.command[0])
            if awaited.was_incomplete:
                message = self._translations.gettext(
                    'The missing component is installed. {tool} now opens "{entry}".'
                )
            else:
                message = self._translations.gettext('{tool} is installed. It now opens "{entry}".')
            return Answer(
                False, problem or self._fill(message, awaited.tool, awaited.entry), error=problem != ""
            )
        answer = self._start(awaited.tool)
        if not answer.started:
            return answer
        if awaited.was_incomplete:
            message = self._translations.gettext('The missing component is installed, and "{entry}" opens.')
        else:
            message = self._translations.gettext("{tool} is installed and opens.")
        sentences = [self._fill(message, awaited.tool, awaited.entry)]
        if awaited.tool.asks_password:
            sentences.append(self._translations.gettext("A password may be asked for."))
        sentences.append(
            self._translations.gettext("You can close {installer}.").format(
                installer=self._name(awaited.installer)
            )
        )
        sentences.append(self._advice(awaited.entry))
        return Answer(True, " ".join(filter(None, sentences)))

    def tasks(self) -> list[Task]:
        """The entries that several tools can open, in the order of the categories."""
        preferred = preferred_tools(self._settings)
        order = [category.id for category in self._catalog.categories]
        tasks = []
        for entry in sorted(self._shown, key=lambda entry: order.index(entry.category)):
            current = choose(entry, self._desktops, preferred.get(entry.id))
            tools = listed(entry, self._desktops, current)
            if len(tools) > 1:
                tasks.append(self._task(entry, tools, current))
        return tasks

    def prefer(self, entry_id: str, command: str) -> str:
        """Keep the tool that the user prefers for an entry, by the first word of its command.

        The default one is not a choice to keep: a better one may come later. Returns what to say when the
        choice could not be kept, or an empty text.
        """
        entry = self._entry(entry_id)
        default = choose(entry, self._desktops)
        if self._awaited and self._awaited.entry == entry:
            # What the user chose since wins over what was to be installed.
            self._awaited = None
        try:
            is_default = default is not None and default.command[0] == command
            prefer_tool(self._settings, entry_id, None if is_default else command)
        except OSError as error:
            return self._not_saved(error)
        return ""

    def has_choices(self) -> bool:
        """Tell whether the user prefers a tool somewhere, even one that is not offered now."""
        preferred = preferred_tools(self._settings)
        return any(entry.id in preferred for entry in self._catalog.entries)

    def forget_choices(self) -> str:
        """Go back to the default tools everywhere. Returns the same as prefer()."""
        self._awaited = None
        try:
            forget_tools(self._settings)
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
        message = self._translations.gettext("Opening {tool}...").format(tool=self._name(tool))
        if tool.asks_password:
            # Not certain: an administrator can change the rules of polkit.
            message += " " + self._translations.gettext("A password may be asked for.")
        return Answer(True, message)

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

    def _fill(self, message: str, tool: Alternative, entry: Entry) -> str:
        """Put the names in a message about the tool of an entry."""
        return message.format(tool=self._name(tool), entry=self._translations.gettext(entry.name))

    def _translate(self, text: str) -> str:
        """Translate an optional text: gettext answers an empty one with the header of its file."""
        return self._translations.gettext(text) if text else ""

    def _item(self, entry: Entry, preferred: Mapping[str, str]) -> Item:
        # The same rule as open(): a tool that is not offered any more leaves the default one.
        current = choose(entry, self._desktops, preferred.get(entry.id))
        return Item(
            id=entry.id,
            name=self._translations.gettext(entry.name),
            description=self._translations.gettext(entry.description),
            notice="" if current else self._notice(suggest(entry, self._desktops)),
            can_change=len(listed(entry, self._desktops, current)) > 1,
            asks_password=current is not None and current.asks_password,
        )

    def _task(self, entry: Entry, tools: Sequence[Alternative], current: Alternative | None) -> Task:
        default = choose(entry, self._desktops)
        return Task(
            id=entry.id,
            name=self._translations.gettext(entry.name),
            current=self._name(current) if current else self._translations.gettext("Not installed"),
            about_change=self._translate(entry.about_change)
            or self._translations.gettext("Changing the tool changes no setting of the computer."),
            change_is_risky=entry.change_is_risky,
            tools=tuple(self._tool(tool, tool == current, tool == default) for tool in tools),
        )

    def _tool(self, tool: Alternative, current: bool, default: bool) -> Tool:
        installed = is_installed(tool)
        can_install = not installed and installation(self._catalog.installers, tool) is not None
        if installed:
            notice = ""
        elif can_install:
            # The button "Install" knows the package.
            notice = (
                self._translations.gettext("A component is missing")
                if is_incomplete(tool)
                else self._translations.gettext("Not installed")
            )
        else:
            notice = self._notice(tool)
        return Tool(
            command=tool.command[0],
            name=self._name(tool),
            note=self._note(tool),
            notice=notice,
            can_install=can_install,
            asks_password=tool.asks_password,
            current=current,
            default=default,
        )

    def _note(self, tool: Alternative) -> str:
        if tool.note:
            return self._translations.gettext(tool.note)
        if set(tool.desktops) & set(self._desktops):
            return self._translations.gettext("Tool of your desktop")
        if tool.root_window:
            return self._translations.gettext("Tool of Mageia")
        return self._translations.gettext("Works on every desktop")

    def _notice(self, tool: Alternative) -> str:
        if tool.package is None:
            return self._translations.gettext("Not installed")
        return self._translations.gettext("Not installed (Mageia package: {package})").format(
            package=tool.package
        )

    def _missing(self, entry: Entry, tool: Alternative, installer: Alternative | None) -> str:
        """What to say of a tool that cannot open: what is missing, then how to get it."""
        if is_incomplete(tool):
            # The user may have this tool open every day: only the part for this entry is missing.
            missing = self._translations.gettext('A component is missing for "{entry}".')
        else:
            missing = self._translations.gettext("{tool} is not installed.")
        sentences = [self._fill(missing, tool, entry)]
        if installer and installer.steps:
            sentences.append(
                self._translations.gettext(
                    '"Install" opens {installer}: {steps}. The tool will then open by itself.'
                ).format(installer=self._name(installer), steps=self._translations.gettext(installer.steps))
            )
        elif installer:
            sentences.append(
                self._translations.gettext(
                    '"Install" opens {installer}, then the tool will open by itself.'
                ).format(installer=self._name(installer))
            )
        elif tool.package:
            sentences.append(
                self._translations.gettext("The Mageia package to install is: {package}").format(
                    package=tool.package
                )
            )
        return " ".join(sentences)

    def _advice(self, entry: Entry) -> str:
        """The advice of the catalog, while it is of use. Arcana only looks, and sets nothing."""
        useful = entry.advice != "" and not exists(entry.advice_without)
        return self._translate(entry.advice) if useful else ""

    def _ending(self, tool: Alternative, status: int) -> Ending:
        if status == 0:
            return Ending(False, "")
        if status in NOT_OPENED:
            message = self._translations.gettext("{tool} was not opened.")
            return Ending(False, message.format(tool=self._name(tool)))
        if status == tool.cancel_status:
            # The user said no, or the tool crashed: it gives the same status, and this is true for both.
            message = self._translations.gettext("{tool} closed before the end.")
            return Ending(False, message.format(tool=self._name(tool)))
        message = self._translations.gettext(
            "{tool} stopped with an error (status {status}). "
            "To see the details, run this command in a terminal: {command}"
        )
        text = message.format(tool=self._name(tool), status=status, command=shlex.join(tool.command))
        return Ending(True, text)
