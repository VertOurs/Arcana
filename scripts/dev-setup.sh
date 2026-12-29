#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-2.0-or-later
# Prepare a development environment in .venv. Safe to run again at any time.
set -euo pipefail
cd "$(dirname "$0")/.."

# Mageia 10 ships Python 3.13, and its version of PySide6 does not exist for newer ones.
python=${PYTHON:-python3.13}
if ! command -v "$python" >/dev/null; then
    echo "$python not found: install Python 3.13, the version of Mageia 10." >&2
    exit 1
fi

# On a system with PySide6 and Kirigami (Mageia 10), use them: the window can then be opened.
# Elsewhere, take PySide6 from PyPI: everything works except the window.
has_system_qt() {
    "$python" - 2>/dev/null <<'PYTHON'
import sys
from pathlib import Path

from PySide6 import QtQml, QtQuick, QtQuickControls2
from PySide6.QtCore import QLibraryInfo

imports = Path(QLibraryInfo.path(QLibraryInfo.LibraryPath.QmlImportsPath))
sys.exit(not (imports / "org/kde/kirigami/qmldir").is_file())
PYTHON
}

# The PySide6 packages of Mageia 10 have their type stubs without the file "py.typed", so mypy does
# not read them, and fails. A folder "PySide6-stubs" in .venv, with links to these stubs, is a
# stub-only package: mypy reads those (PEP 561).
link_system_stubs() {
    local source target
    source=$("$python" -c 'import PySide6, pathlib; print(pathlib.Path(PySide6.__file__).parent)')
    if [[ -e $source/py.typed ]]; then
        return
    fi
    target=$(.venv/bin/python -c 'import sysconfig; print(sysconfig.get_paths()["purelib"])')/PySide6-stubs
    mkdir -p "$target"
    ln -sf "$source"/*.pyi "$target/"
    touch "$target/__init__.pyi"
}

if has_system_qt; then
    echo "PySide6 and Kirigami: from the system"
    options=(--system-site-packages)
    requirements=(-r requirements-dev.txt)
    system_qt=1
else
    echo "PySide6: from PyPI, without Kirigami (the window cannot be opened on this system)"
    options=()
    requirements=(-r requirements-dev.txt -r requirements-qt.txt)
    system_qt=0
fi

"$python" -m venv "${options[@]}" .venv
if ((system_qt)); then
    link_system_stubs
fi
.venv/bin/python -m pip install --quiet --disable-pip-version-check "${requirements[@]}"
.venv/bin/python -m pip install --quiet --disable-pip-version-check --no-deps --editable .
.venv/bin/python scripts/translations.py compile .venv/share/locale
git config core.hooksPath .githooks

echo "Ready. Check everything: bash scripts/check.sh. Start Arcana: .venv/bin/arcana"
