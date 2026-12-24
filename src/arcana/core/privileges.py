# SPDX-License-Identifier: GPL-2.0-or-later
"""Privileges of the current process."""

from __future__ import annotations

import os


def is_root() -> bool:
    """Tell whether the process has the rights of the administrator."""
    return os.geteuid() == 0
