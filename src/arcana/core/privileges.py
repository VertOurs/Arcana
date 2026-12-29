# SPDX-License-Identifier: GPL-2.0-or-later
"""Privileges of the current process."""

from __future__ import annotations

import os
from collections.abc import Mapping


def is_root() -> bool:
    """Tell whether the process has the rights of the administrator."""
    return os.geteuid() == 0


def can_show_root_window(environment: Mapping[str, str]) -> bool:
    """Tell whether the window of a program that runs as root can open in this session (ADR 0009).

    Such a program uses X11. In a Wayland session, the X server only lets the user in, and root when
    XAUTHORITY names the file with the key: Plasma and GNOME set it, a session with labwc does not.
    """
    on_wayland = environment.get("WAYLAND_DISPLAY") or environment.get("XDG_SESSION_TYPE") == "wayland"
    return not on_wayland or bool(environment.get("XAUTHORITY"))
