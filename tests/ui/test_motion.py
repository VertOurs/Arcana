# SPDX-License-Identifier: GPL-2.0-or-later
"""The setting of the animations, read with a fake gsettings."""

from __future__ import annotations

from collections.abc import Callable
from pathlib import Path

import pytest

from arcana.ui.motion import allows_animations

GNOME = {"XDG_CURRENT_DESKTOP": "GNOME"}


@pytest.fixture
def gsettings(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Callable[[str], None]:
    """A PATH without any command, and a function that puts gsettings there with this content."""
    monkeypatch.setenv("PATH", str(tmp_path))

    def add(content: str) -> None:
        (tmp_path / "gsettings").write_text(content, encoding="utf-8")
        (tmp_path / "gsettings").chmod(0o755)

    return add


@pytest.mark.parametrize(
    ("answer", "expected"),
    [
        ("echo true", True),
        ("echo false", False),
        # The setting is not there, or the answer is not one.
        ("exit 1", True),
        ("echo 'No such schema' >&2; exit 1", True),
    ],
)
def test_follows_the_setting_of_the_desktop(
    gsettings: Callable[[str], None], answer: str, expected: bool
) -> None:
    asked = '[ "$*" = "get org.gnome.desktop.interface enable-animations" ] || exit 2'
    gsettings(f"#!/bin/sh\n{asked}\n{answer}\n")
    assert allows_animations(GNOME) is expected


def test_does_not_ask_on_plasma(gsettings: Callable[[str], None]) -> None:
    """Kirigami follows Plasma by itself, and the setting of GNOME is not the one of its user."""
    gsettings("#!/bin/sh\necho false\n")
    assert allows_animations({"XDG_CURRENT_DESKTOP": "KDE"})


def test_without_an_answer_things_move(gsettings: Callable[[str], None]) -> None:
    # The command is not there.
    assert allows_animations(GNOME)
    gsettings("not a program")
    assert allows_animations(GNOME)
