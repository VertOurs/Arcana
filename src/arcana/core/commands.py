# SPDX-License-Identifier: GPL-2.0-or-later
"""Where the command of a tool is: Arcana opens the tools of the system (ADR 0009)."""

from __future__ import annotations

import os
import shutil
from pathlib import Path


def is_personal(folder: Path) -> bool:
    """Tell whether a folder is in the home of the user, by its name or by the place it leads to."""
    home = Path.home()
    return folder.is_relative_to(home) or folder.resolve().is_relative_to(home.resolve())


def find_command(name: str) -> str | None:
    """The full path of a command, or None when the system does not have it.

    The PATH of the user, without its personal folders: on Mageia 10 it ends with ~/.local/bin and
    ~/bin. An empty item and a relative one mean the current folder, whatever it is: not looked at.
    """
    folders = [item for item in os.environ.get("PATH", "").split(os.pathsep) if Path(item).is_absolute()]
    return shutil.which(name, path=os.pathsep.join(item for item in folders if not is_personal(Path(item))))
