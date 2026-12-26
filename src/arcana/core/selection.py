# SPDX-License-Identifier: GPL-2.0-or-later
"""Choice of the tool that opens an entry on the current desktop (docs/SPEC.md)."""

from __future__ import annotations

import shutil
from collections.abc import Iterable, Mapping, Sequence
from pathlib import Path

from arcana.core.catalog import Alternative, Entry, Installer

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
    """Tell whether a tool can be used: its command is in the PATH, and what it needs is there."""
    return shutil.which(alternative.command[0]) is not None and all(map(exists, alternative.needs))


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


def is_shown(entry: Entry, desktops: Sequence[str]) -> bool:
    """Tell whether an entry has a tool for this desktop, installed or not."""
    return any(not tool.desktops or set(tool.desktops) & set(desktops) for tool in entry.alternatives)


def choose(entry: Entry, desktops: Sequence[str]) -> Alternative | None:
    """The best installed tool of an entry, or None when nothing is installed."""
    return next(filter(is_installed, by_preference(entry, desktops)), None)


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
            tool = Alternative(installer.tool, command)
            if is_installed(tool):
                return tool
    return None
