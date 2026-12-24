# shellcheck shell=bash
# SPDX-License-Identifier: GPL-2.0-or-later
# Shared by the scripts that run inside a Mageia 10 container (see mageia.sh). To be sourced.

# Only the repositories of packaging/ci/mageia.repo, and no optional package: a missing
# dependency must show.
mageia_dnf() {
    dnf --assumeyes --quiet --setopt=reposdir=/source/packaging/ci \
        --setopt=install_weak_deps=False "$@"
}

# The image has the locales package without its files, and the C locale has no UTF-8 there.
fix_locales() {
    mageia_dnf upgrade locales locales-en
    mageia_dnf reinstall locales locales-en
    export LANG=en_US.UTF-8
}

# Arcana refuses to start as root, and rpmbuild should not run as root either.
as_user() {
    id tester >/dev/null 2>&1 || useradd --create-home tester
    runuser --user tester -- "$@"
}

title() {
    echo
    echo "== $*"
}
