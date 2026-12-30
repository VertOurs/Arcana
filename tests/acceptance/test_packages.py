# SPDX-License-Identifier: GPL-2.0-or-later
"""The packages that vm-acceptance-guest.sh asks scenarios.py for, before a scenario."""

from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SCENARIOS = ROOT / "scripts" / "acceptance" / "scenarios.py"


def packages(*arguments: str) -> list[str]:
    command = [sys.executable, str(SCENARIOS), *arguments]
    environment = os.environ | {
        "PYTHONPATH": str(ROOT / "src"),
        "PATH": "/nothing",
        "XDG_CURRENT_DESKTOP": "KDE",
    }
    return subprocess.run(command, env=environment, capture_output=True, text=True, check=True).stdout.split()


def test_every_tool_to_remove_for_the_button_install() -> None:
    """One left, and the entry would open it instead of showing the button."""
    expected = [
        *("baobab", "bleachbit", "filelight", "gnome-disk-utility", "gparted"),
        *("mate-disk-usage-analyzer", "partitionmanager"),
    ]
    assert packages("packages", "disks", "free-space") == expected


def test_the_tools_to_install_are_those_of_plasma() -> None:
    missing = packages("missing-packages")
    assert {"partitionmanager", "filelight", "skanpage", "sddm-kcm"} <= set(missing)
    # Of another desktop, or for a service that does not run.
    assert not {"gparted", "gnome-control-center", "manafirewall", "cinnamon", "baobab"} & set(missing)
