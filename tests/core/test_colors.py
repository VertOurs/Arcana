# SPDX-License-Identifier: GPL-2.0-or-later
"""The files of KDE that hold colours."""

from __future__ import annotations

from pathlib import Path

from arcana.core.colors import color, read_parts

SCHEME = """\
# A comment with an = sign
Before=any part

[Colors:Window]
BackgroundNormal=1, 2,3
ForegroundNormal=#ffffff
Short=1,2

[Colors:Header][Inactive]
BackgroundNormal=4,5,6

[General]
Name[fr]=Été = chaud
A line without a value
"""


def test_reads_the_parts_of_a_file(tmp_path: Path) -> None:
    file = tmp_path / "scheme"
    file.write_text(SCHEME, encoding="utf-8")
    parts = read_parts(file)
    assert parts == {
        "[Colors:Window]": {
            "BackgroundNormal": "1, 2,3",
            "ForegroundNormal": "#ffffff",
            "Short": "1,2",
        },
        "[Colors:Header][Inactive]": {"BackgroundNormal": "4,5,6"},
        "[General]": {"Name[fr]": "Été = chaud"},
    }
    assert color(parts, "Window", "BackgroundNormal") == (1, 2, 3)
    # Not three numbers, or not there.
    for group, name in (("Window", "ForegroundNormal"), ("Window", "Short"), ("Window", "No"), ("No", "No")):
        assert color(parts, group, name) is None


def test_a_file_that_cannot_be_read_holds_nothing(tmp_path: Path) -> None:
    assert read_parts(tmp_path / "missing") == {}
    assert read_parts(tmp_path) == {}
    (tmp_path / "damaged").write_bytes(b"\xff\xfe[\x00")
    assert read_parts(tmp_path / "damaged") == {}
