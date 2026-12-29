# SPDX-License-Identifier: GPL-2.0-or-later
"""What the menu of the desktop shows: the desktop file, with its translations."""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def test_the_name_is_arcana_and_the_subtitle_is_translated(tmp_path: Path) -> None:
    command = [sys.executable, str(ROOT / "scripts" / "translations.py"), "merge", str(tmp_path)]
    subprocess.run(command, check=True)
    (file,) = tmp_path.glob("*.desktop")
    texts = dict(line.split("=", 1) for line in file.read_text(encoding="utf-8").splitlines() if "=" in line)
    # The name is the same in every language.
    assert {key: text for key, text in texts.items() if key.startswith("Name")} == {"Name": "Arcana"}
    assert texts["GenericName"] == "Alternative control center for Mageia"
    assert texts["GenericName[fr]"] == "Centre de contrôle alternatif pour Mageia"
    # The other file says that the project is not made by Mageia.
    (information,) = tmp_path.glob("*.metainfo.xml")
    assert "Arcana is an unofficial project" in information.read_text(encoding="utf-8")
