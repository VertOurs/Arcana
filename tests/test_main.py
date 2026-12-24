# SPDX-License-Identifier: GPL-2.0-or-later
"""The ``arcana`` command."""

from __future__ import annotations

import gettext
import sys
import types
from collections.abc import Sequence

import pytest

from arcana.__main__ import main


@pytest.fixture(autouse=True)
def english(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("LANGUAGE", "en")


def test_refuses_to_start_as_root(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    monkeypatch.setattr("os.geteuid", lambda: 0)
    # None makes any import of the interface fail: as root, Qt must never be loaded.
    monkeypatch.setitem(sys.modules, "arcana.ui", None)
    assert main() == 1
    assert "does not run as root" in capsys.readouterr().err


def test_opens_the_window_as_an_ordinary_user(monkeypatch: pytest.MonkeyPatch) -> None:
    calls: list[list[str]] = []

    def run(argv: Sequence[str], translations: gettext.NullTranslations) -> int:
        calls.append(list(argv))
        return 7

    fake = types.ModuleType("arcana.ui.application")
    fake.run = run  # type: ignore[attr-defined]  # a stand-in for the real module
    monkeypatch.setitem(sys.modules, "arcana.ui.application", fake)
    monkeypatch.setattr("arcana.ui.application", fake, raising=False)
    monkeypatch.setattr("os.geteuid", lambda: 1000)
    monkeypatch.setattr(sys, "argv", ["arcana"])
    assert main() == 7
    assert calls == [["arcana"]]
