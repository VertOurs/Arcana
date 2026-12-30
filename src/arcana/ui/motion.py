# SPDX-License-Identifier: GPL-2.0-or-later
"""Whether something may move in the window, outside Plasma (ADR 0011).

On Plasma, Kirigami follows the settings of the animations by itself: all its durations become almost
nothing. Elsewhere it knows nothing of them, and Qt 6.10 neither.
"""

from __future__ import annotations

import subprocess
from collections.abc import Mapping

from arcana.core.commands import find_command
from arcana.core.selection import current_desktops
from arcana.ui.colors import PLASMA

# The setting "Animation Effects" of GNOME, which the other desktops made with GTK read too.
SETTING = ("org.gnome.desktop.interface", "enable-animations")


def allows_animations(environment: Mapping[str, str]) -> bool:
    """Tell whether the user left the animations of the desktop on. Read once, when Arcana starts."""
    command = find_command("gsettings")
    if PLASMA in current_desktops(environment) or command is None:
        return True
    try:
        answer = subprocess.run(
            [command, "get", *SETTING], capture_output=True, text=True, timeout=2, check=False
        )
    except (OSError, subprocess.TimeoutExpired):
        return True
    return answer.stdout.strip() != "false"
