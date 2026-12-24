# SPDX-License-Identifier: GPL-2.0-or-later
from __future__ import annotations

import sys
from pathlib import Path

import pytest

from arcana.core import i18n


@pytest.mark.parametrize(
    ("language", "expected"),
    [("en", "Control Center"), ("fr", "Centre de contrôle"), ("eo", "Stircentro"), ("xx", "Control Center")],
)
def test_reads_the_requested_language(locale_dir: Path, language: str, expected: str) -> None:
    translations = i18n.load_translations(locale_dir, [language])
    assert translations.gettext("Control Center") == expected


def test_reads_the_language_of_the_session(locale_dir: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("LANGUAGE", "eo:fr")
    assert i18n.load_translations(locale_dir).gettext("Control Center") == "Stircentro"


def test_default_directory_follows_the_installation(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    monkeypatch.setattr(sys, "prefix", str(tmp_path))
    assert i18n.locale_directory() == tmp_path / "share" / "locale"
    assert i18n.load_translations().gettext("Control Center") == "Control Center"
