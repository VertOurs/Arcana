# SPDX-License-Identifier: GPL-2.0-or-later
"""Every tool that the catalog may open on Plasma has a line in scripts/acceptance/windows.toml."""

from __future__ import annotations

import tomllib
from pathlib import Path

from arcana.core.catalog import load_catalog

TABLE = Path(__file__).resolve().parents[2] / "scripts" / "acceptance" / "windows.toml"


def test_the_table_and_the_catalog_have_the_same_tools() -> None:
    rows = tomllib.loads(TABLE.read_text(encoding="utf-8"))["tool"]
    assert all(set(row) == {"entry", "command", "class"} and all(row.values()) for row in rows)
    # One class, or the list of those that the same window has in different sessions.
    assert all(isinstance(row["class"], str) or all(row["class"]) for row in rows)
    table = sorted((row["entry"], row["command"]) for row in rows)
    # The tools of another desktop never open on Plasma.
    catalog = sorted(
        (entry.id, tool.command[0])
        for entry in load_catalog().entries
        for tool in entry.alternatives
        if not tool.desktops or "KDE" in tool.desktops
    )
    assert table == catalog
