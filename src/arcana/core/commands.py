# SPDX-License-Identifier: GPL-2.0-or-later
"""Where the command of a tool is: Arcana opens the tools of the system (ADR 0009)."""

from __future__ import annotations

import functools
import os
import shutil
from pathlib import Path


def is_personal(folder: Path, home: Path) -> bool:
    """Tell whether a folder is in the home of the user, by its name or by the place it leads to."""
    return folder.is_relative_to(home) or folder.resolve().is_relative_to(home.resolve())


@functools.cache
def _system_folders(path: str, home: Path) -> str:
    """A PATH without the folders of this home. Kept: the window looks for many commands at once."""
    folders = [item for item in path.split(os.pathsep) if Path(item).is_absolute()]
    return os.pathsep.join(item for item in folders if not is_personal(Path(item), home))


def find_command(name: str) -> str | None:
    """The full path of a command, or None when the system does not have it.

    The PATH of the user, without its personal folders: on Mageia 10 it ends with ~/.local/bin and
    ~/bin. An empty item and a relative one mean the current folder, whatever it is: not looked at.
    """
    return shutil.which(name, path=_system_folders(os.environ.get("PATH", ""), Path.home()))
