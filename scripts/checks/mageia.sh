#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-2.0-or-later
# Test Arcana on Mageia 10, build its RPM, then prove that the RPM works on a bare system.
# CI job "mageia". Anyone with Docker can run it: bash scripts/checks/mageia.sh
# The RPM ends up in build/mageia/rpms.
#
# CONTAINER_ENGINE: docker by default. CONTAINER_ARGS: more options for "run" (a proxy, for example).
set -euo pipefail
cd "$(dirname "$0")/../.."

engine=${CONTAINER_ENGINE:-docker}
read -r -a extra <<<"${CONTAINER_ARGS:-}"
image=$(grep -v '^#' packaging/ci/image.txt)
version=$(sed -n 's/^__version__ = "\(.*\)"$/\1/p' src/arcana/__init__.py)
work=build/mageia

rm -rf build/mageia
mkdir -p "$work/rpms"
# The files of the repository as they are now, committed or not. Never the build leftovers.
git ls-files -z --cached --others --exclude-standard |
    tar --create --gzip --null --files-from=- --ignore-failed-read \
        --owner=0 --group=0 --transform "s,^,arcana-$version/," --file "$work/arcana-$version.tar.gz"

in_container() {
    "$engine" run --rm "${extra[@]}" --volume "$PWD/$work:/work" "$image" \
        bash -c 'set -e; mkdir /source; tar -xzf /work/arcana-*.tar.gz -C /source --strip-components=1; exec bash "$0"' "$1"
}

in_container /source/scripts/checks/mageia-build.sh
in_container /source/scripts/checks/mageia-install.sh
