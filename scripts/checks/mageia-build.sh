#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-2.0-or-later
# Inside a Mageia 10 container: run the tests with the packages of Mageia, then build the RPM.
set -euo pipefail
cd /source
source scripts/checks/mageia-common.sh

title "Packages"
fix_locales
mapfile -t packages < <(grep -Ev '^(#|$)' packaging/ci/mageia-packages.txt)
mageia_dnf install "${packages[@]}"
rpm -q --whatprovides "${packages[@]}"

title "Tests, with the window"
as_user true
chown -R tester /source
# Here Kirigami must be present: a missing one is an error, not a skipped test.
export ARCANA_REQUIRE_KIRIGAMI=1 QT_QPA_PLATFORM=offscreen
as_user python3 -m pytest -q

title "QML, full check"
as_user bash scripts/checks/qmllint.sh

title "RPM"
top=/home/tester/rpmbuild
as_user mkdir -p "$top/SOURCES"
cp /work/arcana-*.tar.gz "$top/SOURCES/"
as_user rpmbuild -ba --define "_topdir $top" packaging/arcana.spec
cp "$top"/RPMS/noarch/*.rpm "$top"/SRPMS/*.rpm /work/rpms/

title "rpmlint"
rpmlint --file packaging/ci/rpmlint.conf /work/rpms/*.rpm packaging/arcana.spec
