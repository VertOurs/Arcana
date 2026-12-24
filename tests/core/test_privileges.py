# SPDX-License-Identifier: GPL-2.0-or-later
from __future__ import annotations

import pytest

from arcana.core.privileges import is_root


@pytest.mark.parametrize(("uid", "expected"), [(0, True), (1000, False)])
def test_is_root(monkeypatch: pytest.MonkeyPatch, uid: int, expected: bool) -> None:
    monkeypatch.setattr("os.geteuid", lambda: uid)
    assert is_root() is expected
