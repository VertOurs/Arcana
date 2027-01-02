#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-2.0-or-later
# The life of the RPM on Mageia 10, in containers: the update from an older version, the removal,
# and what dnf adds on a system that only has one desktop. Needs Docker. The CI does not run it:
# scripts/checks/mageia.sh proves the first installation, this script proves what comes after.
#
# Usage: bash scripts/rpm-lifecycle.sh [STEP...]
#   update   install the RPM of OLD_REF, prefer another tool, then "dnf install" the new RPM
#   remove   install the new RPM, then "dnf remove arcana": no file of the package is left,
#            and the file of the user stays
#   plasma, gnome, xfce
#            install the smallest task of that desktop, then the new RPM: how many packages
#            and megabytes dnf adds, the tools that are still missing, then "rpm -V" and the window
#   Default: update remove gnome xfce. The RPMs are built first, and checked by rpmlint.
#
# OLD_REF: the commit whose RPM is updated (default: origin/main). When it already has the version of
# this tree, there is nothing to update: the step "update" is not tried, and the script says so.
# CONTAINER_ENGINE, CONTAINER_ARGS: as for scripts/checks/mageia.sh.
# Everything that a step printed is in build/lifecycle/<step>.log.
set -euo pipefail

app_id=io.github.vertours.Arcana

# --- Inside a Mageia 10 container ------------------------------------------------------------

# The repositories of the CI, and the optional packages as a user gets them: the command of the README.
user_dnf() {
    dnf --assumeyes --quiet --setopt=reposdir=/source/packaging/ci "$@"
}

new_rpm() {
    echo /work/new/arcana-*.noarch.rpm
}

inside_build() {
    local name top
    title "Packages to build"
    fix_locales
    mageia_dnf install rpm-build rpm-mageia-setup-build rpmlint
    as_user true
    for name in old new; do
        as_user mkdir -p "/home/tester/$name/SOURCES"
        cp "/work/$name"/arcana-*.tar.gz "/home/tester/$name/SOURCES/"
        as_user tar -xzf "/home/tester/$name/SOURCES/"arcana-*.tar.gz -C "/home/tester/$name" --strip-components=1
        # Each version is built with its own spec file.
        sed -n 's/^BuildRequires: *//p' "/home/tester/$name/packaging/arcana.spec"
    done | sort -u >/tmp/build-requires
    xargs -a /tmp/build-requires dnf --assumeyes --quiet --setopt=reposdir=/source/packaging/ci \
        --setopt=install_weak_deps=False install
    for name in old new; do
        title "RPM ($name)"
        top=/home/tester/$name
        (cd "$top" && as_user rpmbuild -bb --quiet --define "_topdir $top" packaging/arcana.spec)
        cp "$top"/RPMS/noarch/*.rpm "/work/$name/"
        rpm -qp "/work/$name"/*.rpm
    done
    title "rpmlint"
    rpmlint --file /source/packaging/ci/rpmlint.conf /work/new/*.rpm /source/packaging/arcana.spec
}

# The choice of the user, written and read by the installed Arcana itself.
prefer() {
    as_user python3 -c '
import os, sys
from arcana.core.settings import prefer_tool, settings_file
prefer_tool(settings_file(os.environ), sys.argv[1], sys.argv[2])' "$@"
}

preferred() {
    as_user python3 -c '
import json, os
from arcana.core.settings import preferred_tools, settings_file
print(json.dumps(preferred_tools(settings_file(os.environ)), sort_keys=True))'
}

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

inside_update() {
    local old new before
    title "The older version"
    fix_locales
    user_dnf install /work/old/arcana-*.noarch.rpm
    old=$(rpm -q arcana)
    echo "$old"
    prefer date-time drakclock
    before=$(preferred)
    echo "Choice of the user, written by the older version: $before"
    [[ $before == '{"date-time": "drakclock"}' ]]

    title "dnf install, with the new RPM"
    user_dnf install "$(new_rpm)"
    new=$(rpm -q arcana)
    echo "$new"
    # One package, and not the same one.
    [[ $(wc -l <<<"$new") == 1 && $new != "$old" ]]
    [[ $new == "$(rpm -qp "$(new_rpm)")" ]]
    rpm -V arcana
    echo "Choice of the user, read by the new version: $(preferred)"
    [[ $(preferred) == "$before" ]]
    opens_window
    echo "RESULT update: $old replaced by $new, the choice of the user is kept"
}

inside_remove() {
    local file left=0 settings=/home/tester/.config/arcana/settings.json
    title "Installation"
    fix_locales
    rpm -qa | sort >/tmp/packages-before
    user_dnf install "$(new_rpm)"
    rpm -ql arcana >/tmp/files
    echo "$(rpm -q arcana): $(wc -l </tmp/files) files and folders"
    prefer date-time drakclock
    # Used once, as a user does: what Arcana and Qt write in the home folder shows below.
    opens_window

    title "dnf remove arcana"
    user_dnf remove arcana
    if rpm -q arcana; then
        echo "arcana is still installed" >&2
        return 1
    fi
    while IFS= read -r file; do
        if [[ -e $file || -L $file ]]; then
            echo "left behind: $file" >&2
            left=1
        fi
    done </tmp/files
    ((left == 0))
    echo "No file of the package is left."
    [[ $(cat "$settings") == *'"date-time": "drakclock"'* ]]
    echo "The choice of the user stays: $settings"
    echo "In the home folder of the user, what names Arcana:"
    find /home/tester -iname '*arcana*' | sort
    echo "Packages that came with Arcana and that dnf left: $(rpm -qa | sort | comm -13 /tmp/packages-before - | wc -l)"
    echo "RESULT remove: no file of the package is left, the choice of the user stays"
}

# What "dnf install" would add: the lines of its summary, without installing.
would_add() {
    local said
    # dnf ends with status 1 when the answer is no.
    said=$(dnf --assumeno --setopt=reposdir=/source/packaging/ci "$@" install "$(new_rpm)" 2>&1 || true)
    grep -E '^ *Installing: +[0-9]|^Total size|^After this operation' <<<"$said" | sed 's/^ */    /'
}

inside_desktop() {
    local desktop=$1 task=$2 current=$3
    title "$task, without its optional packages"
    fix_locales
    mageia_dnf install "$task"
    echo "$(rpm -qa | wc -l) packages installed"

    title "What dnf adds for Arcana on $desktop"
    echo "With the recommended packages, as dnf does by default:"
    would_add
    echo "Without them:"
    would_add --setopt=install_weak_deps=False
    user_dnf install "$(new_rpm)"
    rpm -q arcana
    rpm -V arcana
    echo "Packages of the tools that are still missing:" \
        "$(as_user env "XDG_CURRENT_DESKTOP=$current" python3 /source/scripts/acceptance/scenarios.py missing-packages | xargs)"
    test -f "/usr/share/applications/$app_id.desktop"
    opens_window "XDG_CURRENT_DESKTOP=$current"
    echo "RESULT $desktop: installed beside $task, rpm -V says nothing, the window opens"
}

if [[ ${1:-} == --inside ]]; then
    cd /
    source /source/scripts/checks/mageia-common.sh
    step=$2
    shift 2
    "inside_$step" "$@"
    exit
fi

# --- On the computer that has Docker ---------------------------------------------------------

cd "$(dirname "$0")/.."
engine=${CONTAINER_ENGINE:-docker}
read -r -a extra <<<"${CONTAINER_ARGS:-}"
image=$(grep -v '^#' packaging/ci/image.txt)
old_ref=${OLD_REF:-origin/main}
work=build/lifecycle
steps=("$@")
((${#steps[@]})) || steps=(update remove gnome xfce)

version_at() {
    sed -n 's/^__version__ = "\(.*\)"$/\1/p'
}

# in_container NAME STEP [ARGUMENT...]: one step in a new container, its output in NAME.log
in_container() {
    local name=$1 log=$work/$1.log
    shift
    echo "== $name (details: $log)"
    if "$engine" run --rm "${extra[@]}" --volume "$PWD/$work:/work" --volume "$PWD:/source:ro" "$image" \
        bash /source/scripts/rpm-lifecycle.sh --inside "$@" >"$log" 2>&1; then
        grep '^RESULT' "$log" || true
    else
        tail -n 20 "$log"
        echo "FAILED $name"
        failed+=("$name")
    fi
}

for step in "${steps[@]}"; do
    case $step in
        update | remove | plasma | gnome | xfce) ;;
        *)
            echo "Unknown step: $step (update, remove, plasma, gnome, xfce)" >&2
            exit 2
            ;;
    esac
done

rm -rf "$work"
mkdir -p "$work/old" "$work/new"
old_version=$(git show "$old_ref:src/arcana/__init__.py" | version_at)
new_version=$(version_at <src/arcana/__init__.py)
git archive --format=tar.gz --prefix="arcana-$old_version/" -o "$work/old/arcana-$old_version.tar.gz" "$old_ref"
# The files of the repository as they are now, committed or not. Never the build leftovers.
git ls-files -z --cached --others --exclude-standard |
    tar --create --gzip --null --files-from=- --ignore-failed-read \
        --owner=0 --group=0 --transform "s,^,arcana-$new_version/," --file "$work/new/arcana-$new_version.tar.gz"

failed=()
not_tried=
echo "From $old_version ($old_ref) to $new_version"
if [[ $old_version == "$new_version" && " ${steps[*]} " == *" update "* ]]; then
    not_tried="update: NOT TRIED, $old_ref already has the version $new_version. Give an older commit: OLD_REF=..."
    echo "$not_tried"
fi
in_container build build
if ((${#failed[@]} == 0)); then
    for step in "${steps[@]}"; do
        case $step in
            plasma) in_container plasma desktop Plasma task-plasma-minimal KDE ;;
            gnome) in_container gnome desktop GNOME task-gnome-minimal GNOME ;;
            xfce) in_container xfce desktop Xfce task-xfce-minimal XFCE ;;
            update) [[ $not_tried ]] || in_container update update ;;
            *) in_container "$step" "$step" ;;
        esac
    done
fi

echo
if ((${#failed[@]})); then
    printf 'FAILED %s\n' "${failed[@]}"
    exit 1
fi
if [[ $not_tried ]]; then
    echo "$not_tried"
    echo "The other steps passed."
else
    echo "All steps passed."
fi
