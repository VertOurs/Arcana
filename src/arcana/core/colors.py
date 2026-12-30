# SPDX-License-Identifier: GPL-2.0-or-later
"""The files of KDE that hold colours: the colour schemes (ADR 0010)."""

from __future__ import annotations

from collections.abc import Mapping
from pathlib import Path

# Each part of the file by its header, "[Colors:Window]" for example: its names and their values.
type Parts = Mapping[str, Mapping[str, str]]


def read_parts(file: Path) -> Parts:
    """What a configuration file of KDE holds. A file that cannot be read holds nothing."""
    try:
        text = file.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return {}
    parts: dict[str, dict[str, str]] = {}
    part: dict[str, str] = {}
    for line in text.splitlines():
        if line.startswith("["):
            part = parts.setdefault(line.strip(), {})
        elif "=" in line and not line.startswith("#"):
            name, _, value = line.partition("=")
            part[name.strip()] = value.strip()
    return parts


def color(parts: Parts, group: str, name: str) -> tuple[int, int, int] | None:
    """A colour of a scheme, or None when the scheme does not have it as three numbers."""
    try:
        red, green, blue = map(int, parts[f"[Colors:{group}]"][name].split(","))
    except (KeyError, ValueError):
        return None
    return red, green, blue
