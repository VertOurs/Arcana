# SPDX-License-Identifier: GPL-2.0-or-later
"""Choice of the tool that opens an entry on the current desktop (docs/SPEC.md)."""

from __future__ import annotations

import shutil
from collections.abc import Mapping, Sequence

from arcana.core.catalog import Alternative, Entry


def current_desktops(environment: Mapping[str, str]) -> tuple[str, ...]:
    """Names of the current desktop, from the most precise to the most general."""
    return tuple(filter(None, environment.get("XDG_CURRENT_DESKTOP", "").split(":")))


def is_installed(alternative: Alternative) -> bool:
    """Tell whether the command of a tool is in the PATH."""
    return shutil.which(alternative.command[0]) is not None


def by_preference(entry: Entry, desktops: Sequence[str]) -> list[Alternative]:
    """The tools of the current desktop, then the others in the order of the catalog."""
    chosen = [tool for desktop in desktops for tool in entry.alternatives if desktop in tool.desktops]
    # dict.fromkeys removes the duplicates and keeps the order.
    return list(dict.fromkeys([*chosen, *entry.alternatives]))


def choose(entry: Entry, desktops: Sequence[str]) -> Alternative | None:
    """The best installed tool of an entry, or None when nothing is installed."""
    return next(filter(is_installed, by_preference(entry, desktops)), None)


def suggest(entry: Entry, desktops: Sequence[str]) -> Alternative:
    """The tool to name when nothing is installed: the best one that has a Mageia package."""
    tools = by_preference(entry, desktops)
    return next((tool for tool in tools if tool.package), tools[0])
