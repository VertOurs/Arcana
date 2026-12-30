# SPDX-License-Identifier: GPL-2.0-or-later
"""The ``arcana`` command."""

from __future__ import annotations

import gettext
import os
import subprocess
import sys
import types
from collections.abc import Sequence
from pathlib import Path

import pytest

from arcana import __version__
from arcana.__main__ import main
from arcana.core import catalog
from arcana.core.control_center import ControlCenter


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


def test_opens_the_window_as_an_ordinary_user(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    calls: list[list[str]] = []
    settings = tmp_path / "settings"
    monkeypatch.setenv("XDG_CONFIG_HOME", str(settings))

    def run(argv: Sequence[str], translations: gettext.NullTranslations, center: ControlCenter) -> int:
        assert center.categories()
        # The choices of the user are read in their settings: here, the folder of the test.
        assert center.prefer("disks", "gparted") == ""
        assert (settings / "arcana" / "settings.json").is_file()
        calls.append(list(argv))
        return 7

    fake = types.ModuleType("arcana.ui.application")
    fake.run = run  # type: ignore[attr-defined]  # a stand-in for the real module
    monkeypatch.setitem(sys.modules, "arcana.ui.application", fake)
    monkeypatch.setattr("arcana.ui.application", fake, raising=False)
    monkeypatch.setattr("os.geteuid", lambda: 1000)
    # The options of Qt go to Qt, and so does what Arcana does not know.
    argv = ["arcana", "-platform", "offscreen", "--unknown"]
    monkeypatch.setattr(sys, "argv", argv)
    assert main() == 7
    assert calls == [argv]


@pytest.mark.parametrize(
    ("language", "options", "expected"),
    [
        ("en", ["--version"], f"arcana {__version__}"),
        ("fr", ["-platform", "offscreen", "--version"], f"arcana {__version__}"),
        ("en", ["--help"], "Usage: arcana [options]"),
        ("en", ["-h", "--version"], "Usage: arcana [options]"),
        ("fr", ["--help"], "Utilisation\u00a0: arcana [options]"),
    ],
)
def test_describes_itself_without_qt(
    locale_dir: Path, language: str, options: list[str], expected: str
) -> None:
    """The real command, in a process of its own: Qt would stay loaded in this one."""
    code = (
        "import sys\n"
        "from pathlib import Path\n"
        "from arcana.__main__ import main\n"
        "from arcana.core import i18n\n"
        "i18n.locale_directory = lambda: Path(sys.argv.pop(1))\n"
        "status = main()\n"
        "assert not [name for name in sys.modules if name.startswith('PySide6')]\n"
        "sys.exit(status)\n"
    )
    command = [sys.executable, "-c", code, str(locale_dir), *options]
    result = subprocess.run(
        command, env=os.environ | {"LANGUAGE": language}, capture_output=True, text=True, check=True
    )
    first, *others = result.stdout.splitlines()
    assert (first, result.stderr) == (expected, "")
    # The usage names each option, in 80 columns.
    assert bool(others) is ("sage" in expected or "Utilisation" in expected)
    if others:
        assert all(option in result.stdout for option in ("-h, --help", "--version"))
        assert max(map(len, others)) < 80


def test_the_version_is_given_to_root_too(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    monkeypatch.setattr("os.geteuid", lambda: 0)
    monkeypatch.setitem(sys.modules, "arcana.ui", None)
    monkeypatch.setattr(sys, "argv", ["arcana", "--version"])
    assert main() == 0
    assert capsys.readouterr().out == f"arcana {__version__}\n"


def test_explains_a_broken_catalog(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str], tmp_path: Path
) -> None:
    path = tmp_path / "broken.toml"
    path.write_text("[[category]]\nid = 3\n", encoding="utf-8")
    monkeypatch.setattr("os.geteuid", lambda: 1000)
    monkeypatch.setattr("arcana.__main__.load_catalog", lambda: catalog.load_catalog(path))
    monkeypatch.setitem(sys.modules, "arcana.ui", None)
    assert main() == 1
    error = capsys.readouterr().err
    assert "could not read its list of tools" in error
    assert 'broken.toml, category "3", field "id": must be a text' in error
