# SPDX-License-Identifier: GPL-2.0-or-later
"""Smoke test of the window. It needs Kirigami, which only exists as a system package (ADR 0007)."""

from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path

import pytest
from PySide6.QtCore import QLibraryInfo

PROBE = Path(__file__).with_name("window_probe.py")


def has_kirigami() -> bool:
    imports = Path(QLibraryInfo.path(QLibraryInfo.LibraryPath.QmlImportsPath))
    return (imports / "org" / "kde" / "kirigami" / "qmldir").is_file()


def probe(*arguments: str | Path) -> subprocess.CompletedProcess[str]:
    environment = os.environ | {"QT_QPA_PLATFORM": "offscreen", "QT_FORCE_STDERR_LOGGING": "1"}
    command = [sys.executable, str(PROBE), *map(str, arguments)]
    return subprocess.run(command, env=environment, capture_output=True, text=True, timeout=60, check=False)


@pytest.mark.parametrize(
    ("language", "title"), [("en", "Control Center"), ("fr", "Centre de contrôle"), ("eo", "Stircentro")]
)
def test_window_opens_with_a_translated_title(locale_dir: Path, language: str, title: str) -> None:
    if not has_kirigami():
        reason = "window smoke test: Kirigami is not installed for this Qt"
        if os.environ.get("ARCANA_REQUIRE_KIRIGAMI"):
            pytest.fail(reason)
        pytest.skip(reason)
    result = probe(locale_dir, language)
    assert result.returncode == 0, result.stderr
    assert result.stdout.splitlines() == [title]
    assert ".qml:" not in result.stderr, result.stderr


def test_a_broken_window_gives_a_readable_error(locale_dir: Path, tmp_path: Path) -> None:
    result = probe(locale_dir, "en", tmp_path / "Missing.qml")
    assert result.returncode == 1
    assert result.stdout == ""
    assert "could not open its window" in result.stderr
