# SPDX-License-Identifier: GPL-2.0-or-later
"""Fixtures shared by the tests of the interface."""

from __future__ import annotations

import os
from collections.abc import Callable
from pathlib import Path

import pytest
from PySide6.QtCore import QLibraryInfo


@pytest.fixture
def require() -> Callable[[bool, str], None]:
    """Skip a test that this system cannot run. In the CI job of Mageia, nothing may be missing."""

    def check(present: bool, reason: str) -> None:
        if present:
            return
        if os.environ.get("ARCANA_REQUIRE_KIRIGAMI"):
            pytest.fail(reason)
        pytest.skip(reason)

    return check


@pytest.fixture
def qml_module() -> Callable[[str], bool]:
    """Tell whether a QML module, "org.kde.kirigami" for example, is installed for this Qt."""
    imports = Path(QLibraryInfo.path(QLibraryInfo.LibraryPath.QmlImportsPath))
    return lambda name: imports.joinpath(*name.split("."), "qmldir").is_file()


@pytest.fixture
def kirigami(require: Callable[[bool, str], None], qml_module: Callable[[str], bool]) -> None:
    require(qml_module("org.kde.kirigami"), "window test: Kirigami is not installed for this Qt")
