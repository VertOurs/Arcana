#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-2.0-or-later
# Every check of the project, in one command. CI and the git hook run this same script.
# It runs all the steps even when one fails, then lists what failed and what was skipped.
set -uo pipefail
cd "$(dirname "$0")/.." || exit 1

if [[ -d .venv/bin ]]; then
    PATH="$PWD/.venv/bin:$PATH"
fi
export QT_QPA_PLATFORM="${QT_QPA_PLATFORM:-offscreen}"

log=$(mktemp)
trap 'rm -f "$log"' EXIT
failed=()

step() {
    local name=$1
    shift
    echo "== $name"
    if ! "$@" 2>&1 | tee -a "$log"; then
        failed+=("$name")
    fi
}

# Run a tool that a development machine may miss. CI must have them all.
run_tool() {
    if command -v "$1" >/dev/null; then
        "$@"
    elif [[ -n ${CI:-} ]]; then
        echo "$1 is not installed: add its package to packaging/ci/" >&2
        return 1
    else
        echo "SKIPPED $1: not installed"
    fi
}

check_packaging() {
    local directory status=0
    directory=$(mktemp -d)
    python3 scripts/translations.py merge "$directory" || status=1
    run_tool desktop-file-validate "$directory"/*.desktop || status=1
    run_tool appstreamcli validate --no-net "$directory"/*.metainfo.xml || status=1
    rm -r "$directory"
    return "$status"
}

# The branch must not touch the safeguards nor the locked files (ADR 0005).
check_guard() {
    if git rev-parse --verify --quiet origin/main >/dev/null; then
        python3 .claude/hooks/guard.py --ci-diff origin/main
    elif [[ -n ${CI:-} ]]; then
        echo "origin/main is missing: CI must fetch the whole history" >&2
        return 1
    else
        echo "SKIPPED guard: origin/main is not known here"
    fi
}

mapfile -t shell_scripts < <(git ls-files --cached --others --exclude-standard '*.sh' '.githooks/*')

step "Format (ruff)" ruff format --check
step "Lint (ruff)" ruff check
step "Types (mypy)" mypy
step "Tests (pytest)" python3 -m pytest -q --cov --cov-config=.coveragerc
step "QML (qmllint)" bash scripts/checks/qmllint.sh
step "Translations" python3 scripts/checks/check_translations.py
step "Version numbers" python3 scripts/checks/check_versions.py
step "Licence headers" python3 scripts/checks/check_spdx.py
step "Names and addresses in the history" python3 scripts/checks/check_identities.py
step "Desktop and AppStream files" check_packaging
step "Shell scripts (shellcheck)" run_tool shellcheck --severity=warning "${shell_scripts[@]}"
step "Safeguards (tests)" python3 -m pytest .claude/hooks -q
step "Safeguards (changed files)" check_guard

echo
echo "== Summary"
grep '^SKIPPED' "$log" || echo "Nothing was skipped."
if ((${#failed[@]})); then
    printf 'FAILED %s\n' "${failed[@]}"
    exit 1
fi
echo "All checks passed."
