# SPDX-License-Identifier: GPL-2.0-or-later
"""The files of KDE that hold colours."""

from __future__ import annotations

from pathlib import Path

import pytest

from arcana.core.colors import color, has_colors, read_parts, user_file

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


def test_finds_the_file_of_the_user() -> None:
    assert user_file({"XDG_CONFIG_HOME": "/a", "HOME": "/b"}) == Path("/a/kdeglobals")
    assert user_file({"XDG_CONFIG_HOME": "a", "HOME": "/b"}) == Path("/b/.config/kdeglobals")
    assert user_file({"HOME": "/b"}) == Path("/b/.config/kdeglobals")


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


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("", False),
        ("[General]\nfont=Any\n[KDE]\nwidgetStyle=breeze\n", False),
        ("[General]\nColorScheme=BreezeLight\n", True),
        ("[Colors:View]\nBackgroundNormal=1,2,3\n", True),
    ],
)
def test_tells_whether_the_user_chose_colours(tmp_path: Path, text: str, expected: bool) -> None:
    file = tmp_path / "kdeglobals"
    file.write_text(text, encoding="utf-8")
    assert has_colors(read_parts(file)) is expected
