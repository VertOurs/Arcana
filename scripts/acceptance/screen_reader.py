# SPDX-License-Identifier: GPL-2.0-or-later
"""The screen reader Orca, started with a record of what it says.

Shared by the scenario "screen-reader" (scenarios.py) and by tests/ui/test_screen_reader.py.
"""

from __future__ import annotations

import os
import pty
import re
import subprocess
import threading
import tty
from collections.abc import Mapping
from pathlib import Path

# A line of the record: the time, the sentence, then the settings of the voice.
SPOKEN = re.compile(r"^[\d:.]+ - SPEECH OUTPUT: '(.*?)'(?: \{.*)?$", re.MULTILINE)
# The settings of the session "a screen reader is on" and "the programs describe their windows". The
# first one turns the second one on, and leaves it on when it is off again: every program that starts
# later then describes its window for nobody, and SystemdGenie crashes when it closes (README.md).
# In this order: the second one is written last.
SETTINGS = ("ScreenReaderEnabled", "IsEnabled")
STATUS = ("org.a11y.Bus", "/org/a11y/bus", "org.a11y.Status")


def settings(environment: Mapping[str, str]) -> dict[str, bool]:
    """The two settings of the session."""
    found = {}
    for name in SETTINGS:
        command = ["busctl", "--user", "get-property", *STATUS, name]
        result = subprocess.run(command, env=environment, check=True, capture_output=True, text=True)
        found[name] = result.stdout.split() == ["b", "true"]
    return found


def change(values: Mapping[str, bool], environment: Mapping[str, str]) -> None:
    """Write settings of the session, in the order given."""
    for name, on in values.items():
        command = ["busctl", "--user", "set-property", *STATUS, name, "b", "true" if on else "false"]
        subprocess.run(command, env=environment, check=True, capture_output=True)


def turn_on(environment: Mapping[str, str]) -> None:
    """Say to the session that a screen reader is on."""
    change({"ScreenReaderEnabled": True}, environment)


class ScreenReader:
    """Orca, and what it says since its start."""

    def __init__(self, environment: Mapping[str, str], log: Path) -> None:
        self.log = log
        log.touch()
        # A terminal and not the file itself: Orca would write in a file by blocks of 8 KB, so the
        # last sentences would come much later, or never. In a terminal, each line comes at once.
        reader, self.terminal = pty.openpty()
        tty.setraw(self.terminal)
        threading.Thread(target=self._read, args=(reader,), daemon=True).start()
        with log.with_suffix(".errors").open("w") as errors:
            self.process = subprocess.Popen(
                ["orca", "--debug", f"--debug-file={os.ttyname(self.terminal)}"],
                env=environment,
                stdout=errors,
                stderr=errors,
            )

    def _read(self, reader: int) -> None:
        with self.log.open("ab", buffering=0) as log:
            while True:
                try:
                    log.write(os.read(reader, 65536))
                except OSError:
                    # The other end is closed: see stop().
                    os.close(reader)
                    return

    def said(self) -> list[str]:
        """Every sentence, from the first one."""
        # The last line may not be whole yet.
        whole = self.log.read_bytes().rpartition(b"\n")[0]
        return SPOKEN.findall(whole.decode(errors="replace"))

    def stop(self) -> None:
        self.process.terminate()
        try:
            self.process.wait(timeout=20)
        except subprocess.TimeoutExpired:
            self.process.kill()
            self.process.wait()
        os.close(self.terminal)
