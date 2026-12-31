# SPDX-License-Identifier: GPL-2.0-or-later
"""The host refuses a picture whose name it does not know: the scenario is then KO for nothing.

tests/ui/test_scenarios.py and tests/ui/test_other_desktops.py look at the names that the scenarios really
ask for. This test needs no window: it reads the scripts.
"""

from __future__ import annotations

import ast
import re
from pathlib import Path

import pytest

from arcana.core.catalog import load_catalog

FOLDER = Path(__file__).resolve().parents[2] / "scripts" / "acceptance"
IDS = [item.id for items in (load_catalog().categories, load_catalog().entries) for item in items]


def names_in(source: str) -> list[str]:
    """The names of the pictures in a script. What is only known later becomes the longest id."""
    calls = [node for node in ast.walk(ast.parse(source)) if isinstance(node, ast.Call)]
    names = [
        call.args[0] for call in calls if isinstance(call.func, ast.Attribute) and call.func.attr == "shot"
    ]
    parts = [name.values if isinstance(name, ast.JoinedStr) else [name] for name in names]
    longest = max(IDS, key=len)
    return [
        "".join(str(part.value) if isinstance(part, ast.Constant) else longest for part in name)
        for name in parts
    ]


def test_the_rule_is_the_one_of_the_host(picture_name: re.Pattern[str]) -> None:
    assert picture_name.search("dark")
    # What was wrong until 0.8.1.
    assert not picture_name.search("measured-BreezeLight")


@pytest.mark.parametrize("script", ["scenarios.py", "fresh.py", "other_desktops.py"])
def test_the_host_accepts_every_name(picture_name: re.Pattern[str], script: str) -> None:
    names = names_in((FOLDER / script).read_text(encoding="utf-8"))
    assert len(names) > 5
    assert [name for name in names + IDS if not picture_name.search(name)] == []
