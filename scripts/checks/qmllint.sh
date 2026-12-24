#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-2.0-or-later
# Check the QML files with qmllint.
# With Kirigami on the system: full check, any warning is an error. Without it (PySide6 from
# PyPI): syntax only, because every type of Kirigami would be unknown. The output says so
# (ADR 0007, ADR 0008).
set -euo pipefail

mapfile -t files < <(find src -name '*.qml' | sort)

for qt in /usr/lib64/qt6 /usr/lib/qt6 /usr/lib/x86_64-linux-gnu/qt6; do
    if [[ -x $qt/bin/qmllint && -f $qt/qml/org/kde/kirigami/qmldir ]]; then
        echo "full check with $qt/bin/qmllint"
        exec "$qt/bin/qmllint" --max-warnings 0 -I "$qt/qml" "${files[@]}"
    fi
done

if [[ -n ${ARCANA_REQUIRE_KIRIGAMI:-} ]]; then
    echo "qmllint or Kirigami is not installed on this system" >&2
    exit 1
fi
if ! command -v pyside6-qmllint >/dev/null; then
    echo "SKIPPED qmllint: not installed"
    exit 0
fi
echo "SKIPPED qmllint, everything but the syntax: Kirigami is not installed on this system"
if ! output=$(pyside6-qmllint --silent "${files[@]}" 2>&1); then
    pyside6-qmllint "${files[@]}" >&2 || true
    echo "$output" >&2
    exit 1
fi
