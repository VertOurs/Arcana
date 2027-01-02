# SPDX-License-Identifier: GPL-2.0-or-later
"""Choice of the tool that opens an entry on the current desktop (docs/SPEC.md)."""

from __future__ import annotations

from collections.abc import Iterable, Mapping, Sequence
from pathlib import Path

from arcana.core.catalog import Alternative, Entry, Installer
from arcana.core.commands import find_command

# Where the files of the system are. Another folder in the tests.
ROOT = Path("/")
# What the running system writes there says what runs now: no package brings it.
RUNNING_SYSTEM = ("/run/", "/sys/")


def current_desktops(environment: Mapping[str, str]) -> tuple[str, ...]:
    """Names of the current desktop, from the most precise to the most general."""
    return tuple(filter(None, environment.get("XDG_CURRENT_DESKTOP", "").split(":")))


def exists(path: str) -> bool:
    """Tell whether a file or a folder that a tool needs is there. Only a look: nothing is started."""
    return any(ROOT.glob(path.removeprefix("/")))


def is_installed(alternative: Alternative) -> bool:
    """Tell whether a tool can be used: the system has its command and what it needs."""
    return find_command(alternative.command[0]) is not None and all(map(exists, alternative.needs))


def is_incomplete(alternative: Alternative) -> bool:
    """Tell whether the system has the command of a tool, but not everything that the tool needs."""
    return find_command(alternative.command[0]) is not None and not is_installed(alternative)


def is_installable(alternative: Alternative) -> bool:
    """Tell whether installing the package of a tool is enough to use it."""
    return alternative.package is not None and all(
        exists(path) for path in alternative.needs if path.startswith(RUNNING_SYSTEM)
    )


def by_preference(entry: Entry, desktops: Sequence[str]) -> list[Alternative]:
    """The tools of the current desktop, then the others in the order of the catalog."""
    chosen = [tool for desktop in desktops for tool in entry.alternatives if desktop in tool.desktops]
    # dict.fromkeys removes the duplicates and keeps the order.
    return list(dict.fromkeys([*chosen, *entry.alternatives]))


def works_here(tool: Alternative, desktops: Sequence[str]) -> bool:
    """Tell whether a tool does its work on this desktop: the settings of another desktop do not."""
    return not tool.desktops or tool.elsewhere or bool(set(tool.desktops) & set(desktops))


def needs_service(tool: Alternative) -> bool:
    """Tell whether a tool talks to a service, which must run for the tool to count as installed."""
    return any(path.startswith(RUNNING_SYSTEM) for path in tool.needs)


def offered(entry: Entry, desktops: Sequence[str]) -> list[Alternative]:
    """The installed tools that the user may prefer for an entry. The default one is the first.

    Two of them or more make a choice (ADR 0009, "Another tool").
    """
    installed = [tool for tool in by_preference(entry, desktops) if is_installed(tool)]
    tools = [tool for tool in installed if works_here(tool, desktops)]
    # While a service runs, only the tools that talk to it: Arcana never offers to leave firewalld
    # for Shorewall, nor NetworkManager for the service "network".
    tools = [tool for tool in tools if needs_service(tool)] or tools
    # The default tool is always there, even the settings of another desktop when nothing else is.
    return list(dict.fromkeys([*installed[:1], *tools]))


def listed(entry: Entry, desktops: Sequence[str], current: Alternative | None) -> list[Alternative]:
    """The tools to choose from for an entry, installed or not, the best ones first.

    The ones of offered(), and the ones that a Mageia package would bring. The rule of the services goes
    for all of them. ``current``, the tool that opens the entry now, is always there.
    """
    ready = offered(entry, desktops)
    tools = [
        tool
        for tool in by_preference(entry, desktops)
        if tool in ready or (works_here(tool, desktops) and is_installable(tool) and not is_installed(tool))
    ]
    with_service = [tool for tool in tools if needs_service(tool)]
    return [tool for tool in tools if tool in (with_service or tools) or tool == current]


def is_shown(entry: Entry, desktops: Sequence[str]) -> bool:
    """Tell whether an entry has a tool for this desktop, installed or not."""
    return any(not tool.desktops or set(tool.desktops) & set(desktops) for tool in entry.alternatives)


def choose(entry: Entry, desktops: Sequence[str], preferred: str | None = None) -> Alternative | None:
    """The tool that opens an entry, or None when nothing is installed.

    ``preferred`` is the command of the tool that the user chose. When that tool is not offered, or
    without a choice, the best installed tool of the entry.
    """
    tools = offered(entry, desktops)
    return next((tool for tool in tools if tool.command[0] == preferred), tools[0] if tools else None)


def suggest(entry: Entry, desktops: Sequence[str]) -> Alternative:
    """The tool to name when nothing is installed: the best one that a Mageia package brings."""
    tools = by_preference(entry, desktops)
    return next(filter(is_installable, tools), tools[0])


def installation(installers: Iterable[Installer], missing: Alternative) -> Alternative | None:
    """What to start to install a missing tool: the first installer that is there and knows it."""
    if not is_installable(missing):
        return None
    for installer in installers:
        name = {"package": missing.package, "appstream": missing.appstream}[installer.name]
        if name:
            command = tuple(item.replace(f"{{{installer.name}}}", name) for item in installer.command)
            tool = Alternative(installer.tool, command, steps=installer.steps)
            if is_installed(tool):
                return tool
    return None
