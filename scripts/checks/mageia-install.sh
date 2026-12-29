#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-2.0-or-later
# Inside a new Mageia 10 container: install the RPM with nothing else, then start Arcana.
# This proves that the package asks for everything it needs.
set -euo pipefail
cd /
source /source/scripts/checks/mageia-common.sh

title "Installation of the RPM alone"
fix_locales
mageia_dnf install /work/rpms/arcana-*.noarch.rpm
rpm -q arcana
rpm -V arcana

title "Arcana refuses to start as root"
refuses_root() {
    local language=$1 expected=$2 output
    if output=$(LANGUAGE=$language arcana 2>&1); then
        echo "arcana started as root" >&2
        return 1
    fi
    echo "$output"
    grep -q "$expected" <<<"$output"
}
refuses_root en "does not run as root"
refuses_root fr "ne se lance pas" # the translations are installed

opens_window() {
    local status=0 log
    log=$(mktemp)
    as_user env QT_QPA_PLATFORM=offscreen QT_FORCE_STDERR_LOGGING=1 "$@" timeout 15 arcana >"$log" 2>&1 || status=$?
    cat "$log"
    # Arcana ends at once when it cannot open its window: still running after 15 seconds is a success.
    if ((status != 124)); then
        echo "arcana ended by itself, status $status" >&2
        return 1
    fi
    if grep -q '\.qml:' "$log"; then
        echo "QML warnings, see above" >&2
        return 1
    fi
    echo "The window stayed open for 15 seconds, without any QML warning."
}

title "Arcana opens its window as an ordinary user"
opens_window

title "The same, with the theme of Plasma"
mageia_dnf install plasma-integration qqc2-breeze-style
# kguiaddons would hide the error that the Breeze style gives without it.
if rpm -q kguiaddons; then exit 1; fi
opens_window QT_QPA_PLATFORMTHEME=kde XDG_CURRENT_DESKTOP=KDE
