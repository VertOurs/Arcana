# SPDX-License-Identifier: GPL-2.0-or-later
"""The core never imports Qt nor the interface (ADR 0001)."""

from __future__ import annotations

import ast
import subprocess
import sys
from pathlib import Path

import arcana.core

CORE = Path(arcana.core.__file__).parent
FORBIDDEN = ("PySide6", "shiboken6", "PyQt6", "arcana.ui")


def imported_modules(path: Path) -> set[str]:
    modules: set[str] = set()
    for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
        if isinstance(node, ast.Import):
            modules.update(alias.name for alias in node.names)
        elif isinstance(node, ast.ImportFrom):
            base = "." * node.level + (node.module or "")
            modules.add(base)
            modules.update(f"{base}.{alias.name}" for alias in node.names)
    return modules


def is_forbidden(module: str) -> bool:
    return any(module == name or module.startswith(f"{name}.") for name in FORBIDDEN)


def test_core_files_do_not_mention_qt() -> None:
    files = sorted(CORE.rglob("*.py"))
    assert files
    for path in files:
        found = {
            module for module in imported_modules(path) if is_forbidden(module) or module.startswith("..")
        }
        assert not found, f"{path} imports {found}"


def test_importing_the_core_does_not_load_qt() -> None:
    names = [".".join(path.relative_to(CORE).with_suffix("").parts) for path in CORE.rglob("*.py")]
    modules = [f"arcana.core.{name}" for name in names if not name.endswith("__init__")]
    code = (
        "import importlib, sys\n"
        f"for name in {modules!r}: importlib.import_module(name)\n"
        "sys.exit(any(name.split('.')[0] in {'PySide6', 'shiboken6'} for name in sys.modules))"
    )
    assert subprocess.run([sys.executable, "-c", code], check=False).returncode == 0
