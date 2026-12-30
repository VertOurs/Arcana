# SPDX-License-Identifier: GPL-2.0-or-later
"""Starts the tools, and notices the ones that stop with an error (ADR 0009)."""

from __future__ import annotations

import errno
import os
import subprocess
import time
from subprocess import DEVNULL

from arcana.core.catalog import Alternative
from arcana.core.commands import find_command

# A second activation within this time, in seconds, is a double click.
DOUBLE_CLICK = 1.0


class Launcher:
    """The tools started by Arcana. They go on when Arcana closes."""

    def __init__(self) -> None:
        self._running: list[tuple[Alternative, subprocess.Popen[bytes]]] = []
        self._last: tuple[Alternative, float] | None = None

    def start(self, tool: Alternative) -> None:
        """Start a tool, without waiting for it. Raises OSError when the system refuses."""
        now = time.monotonic()
        if self._last and self._last[0] == tool and now - self._last[1] < DOUBLE_CLICK:
            return
        name, *arguments = tool.command
        # The full path, the same one that said "installed": the system does not look for it again.
        command = find_command(name)
        if command is None:
            raise FileNotFoundError(errno.ENOENT, os.strerror(errno.ENOENT), name)
        # No shell, and nothing in common with Arcana: neither the session, nor the input and output.
        process = subprocess.Popen(
            [command, *arguments], stdin=DEVNULL, stdout=DEVNULL, stderr=DEVNULL, start_new_session=True
        )
        self._running.append((tool, process))
        self._last = (tool, now)

    @property
    def is_waiting(self) -> bool:
        """Tell whether a started tool is still open."""
        return bool(self._running)

    def ended(self) -> list[tuple[Alternative, int]]:
        """The tools that ended since the last call, with their exit status. Never waits."""
        statuses = [(tool, process, process.poll()) for tool, process in self._running]
        self._running = [(tool, process) for tool, process, status in statuses if status is None]
        return [(tool, status) for tool, _, status in statuses if status is not None]
