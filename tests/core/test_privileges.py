# SPDX-License-Identifier: GPL-2.0-or-later
from __future__ import annotations

import pytest

from arcana.core.privileges import can_show_root_window, is_root


@pytest.mark.parametrize(("uid", "expected"), [(0, True), (1000, False)])
def test_is_root(monkeypatch: pytest.MonkeyPatch, uid: int, expected: bool) -> None:
    monkeypatch.setattr("os.geteuid", lambda: uid)
    assert is_root() is expected


@pytest.mark.parametrize(
    ("environment", "expected"),
    [
        # X11, or no session at all.
        ({}, True),
        ({"XDG_SESSION_TYPE": "x11", "DISPLAY": ":0"}, True),
        # Plasma and GNOME.
        ({"XDG_SESSION_TYPE": "wayland", "WAYLAND_DISPLAY": "wayland-0", "XAUTHORITY": "/run/key"}, True),
        # labwc: Xfce and LXQt on Wayland.
        ({"XDG_SESSION_TYPE": "wayland", "WAYLAND_DISPLAY": "wayland-0"}, False),
        ({"XDG_SESSION_TYPE": "wayland"}, False),
        ({"WAYLAND_DISPLAY": "wayland-0", "XAUTHORITY": ""}, False),
    ],
)
def test_the_session_that_refuses_the_windows_of_root(environment: dict[str, str], expected: bool) -> None:
    assert can_show_root_window(environment) is expected
