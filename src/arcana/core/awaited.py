# SPDX-License-Identifier: GPL-2.0-or-later
"""The tool that the user asked to install, until it is there (ADR 0009, "Missing tool")."""

from __future__ import annotations

import time

from arcana.core.catalog import Alternative, Entry
from arcana.core.selection import is_incomplete, is_installed

# An installer puts the files one after the other: the tool must be there at that many looks in a row.
LOOKS = 3
# In seconds. Later, a window that opens by itself would be a surprise.
PATIENCE = 30 * 60


class Awaited:
    """What the user asked to install, and what installs it. Nobody tells when it is done: Arcana looks."""

    def __init__(self, entry: Entry, tool: Alternative, installer: Alternative, opens: bool) -> None:
        self.entry = entry
        self.tool = tool
        self.installer = installer
        # Whether it opens once it is there. Otherwise it becomes the tool of the entry.
        self.opens = opens
        # Whether the tool was already there, without a part of it: what to say then is not the same.
        self.was_incomplete = is_incomplete(tool)
        self._until = time.monotonic() + PATIENCE
        self._seen = 0

    def is_there(self) -> bool:
        """Look once. True when the tool was there at each of the last looks."""
        self._seen = self._seen + 1 if is_installed(self.tool) else 0
        return self._seen >= LOOKS

    @property
    def is_too_late(self) -> bool:
        """Tell whether the user has most likely given up."""
        return time.monotonic() > self._until
