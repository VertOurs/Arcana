# SPDX-License-Identifier: GPL-2.0-or-later
from __future__ import annotations

from pathlib import Path

import check_spdx
import pytest

HEADER = "SPDX-License-Identifier: "


@pytest.mark.parametrize(
    ("name", "content"),
    [
        ("a.py", f"#!/usr/bin/env python3\n# {HEADER}GPL-2.0-or-later\n"),
        ("Main.qml", f"// {HEADER}GPL-2.0-or-later\n"),
        ("app.metainfo.xml.in", f"<?xml?>\n<!-- {HEADER}CC0-1.0 -->\n"),
        ("style.js", f"/* {HEADER}GPL-2.0-or-later */\n"),
        ("scripts/acceptance/vm-acceptance.sh", f"# {HEADER}GPL-2.0-or-later AND BSD-3-Clause\n"),
        ("README.md", "# Not a source file\n"),
        ("LICENSE", "text\n"),
    ],
)
def test_accepts(tmp_path: Path, name: str, content: str) -> None:
    (tmp_path / name).parent.mkdir(parents=True, exist_ok=True)
    (tmp_path / name).write_text(content, encoding="utf-8")
    assert check_spdx.find_problems(tmp_path, [name]) == []


@pytest.mark.parametrize(
    ("name", "content"),
    [
        ("a.py", "print()\n"),
        ("a.py", f"# {HEADER}GPL-3.0-or-later\n"),
        ("a.py", f"# {HEADER}GPL-2.0-or-later AND GPL-3.0-only\n"),
        ("a.py", f"# {HEADER}GPL-2.0-or-later AND BSD-3-Clause\n"),
        ("a.py", f"# {HEADER}\n"),
        ("a.py", "\n" * 10 + f"# {HEADER}GPL-2.0-or-later\n"),
        ("scripts/tool", "#!/bin/bash\n"),
        ("app.metainfo.xml.in", f"<!-- {HEADER}GPL-2.0-or-later -->\n"),
    ],
)
def test_reports(tmp_path: Path, name: str, content: str) -> None:
    (tmp_path / name).parent.mkdir(parents=True, exist_ok=True)
    (tmp_path / name).write_text(content, encoding="utf-8")
    assert len(check_spdx.find_problems(tmp_path, [name])) == 1


def test_ignores_a_deleted_file(tmp_path: Path) -> None:
    assert check_spdx.find_problems(tmp_path, ["gone.py"]) == []
