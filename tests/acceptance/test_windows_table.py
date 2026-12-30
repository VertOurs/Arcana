# SPDX-License-Identifier: GPL-2.0-or-later
"""The lines of scripts/acceptance/windows.toml are about tools that the catalog may open on Plasma.

A tool without a line is not a mistake: its window was never seen, and the report of the acceptance
test says so ("à compléter").
"""

from __future__ import annotations

import tomllib
from pathlib import Path

from arcana.core.catalog import load_catalog

TABLE = Path(__file__).resolve().parents[2] / "scripts" / "acceptance" / "windows.toml"


def test_the_table_only_has_tools_of_the_catalog() -> None:
    rows = tomllib.loads(TABLE.read_text(encoding="utf-8"))["tool"]
    assert all(set(row) == {"entry", "command", "class"} and all(row.values()) for row in rows)
    # One class, or the list of those that the same window has in different sessions.
    assert all(isinstance(row["class"], str) or all(row["class"]) for row in rows)
    table = [(row["entry"], row["command"]) for row in rows]
    assert len(set(table)) == len(table)
    # The tools of another desktop never open on Plasma.
    catalog = {
        (entry.id, tool.command[0])
        for entry in load_catalog().entries
        for tool in entry.alternatives
        if not tool.desktops or "KDE" in tool.desktops
    }
    assert set(table) - catalog == set()
