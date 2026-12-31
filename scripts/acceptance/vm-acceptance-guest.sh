#!/usr/bin/env bash
# SPDX-FileCopyrightText: 2026 VertOurs
# SPDX-License-Identifier: GPL-2.0-or-later AND BSD-3-Clause
# From tools/vm-acceptance-guest.sh of Emporium, https://github.com/VertOurs/Emporium,
# commit cb6c3e1a6e73a3118c4d11b9d33b5a1d68c4d7ee, BSD-3-Clause (LICENSES/BSD-3-Clause.txt), changed for Arcana.
#
# The part of vm-acceptance.sh that runs inside the Mageia 10 VM, one command at a time, through
# "VBoxManage guestcontrol run", as the user of the Plasma session. It is the copy of the commit
# under test: the host checks it out first, then asks for "version" and stops if it does not
# speak the same protocol. Not meant to be run by hand.
#
# Usage: vm-acceptance-guest.sh COMMAND [ARGUMENTS]
#   version                      the protocol it speaks
#   status                       sudo, session, agent, keyboard, environment, versions
#   install                      builds the RPM, installs it with dnf, verifies it (rpm -V), and
#                                notes the services and the open ports before and after
#   prepare SCENARIO             the starting state of one scenario
#   start SCENARIO               the level "info" of polkit, the recorder of the password windows,
#                                then the scenario (scenarios.py)
#   poll SCENARIO OFFSET         one line "STATE <running|ended|gone> <code> <windows>", then the
#                                log from byte OFFSET
#   ack SCENARIO NUMBER WORD     the answer to the request NUMBER of the scenario
#   stop SCENARIO                stops the scenario, what it left open, and the recorder
#   after SCENARIO               what the system says after the scenario
#   crashes                      the crashes of the boot, with their time
#   theme restore                the colour scheme of the start again
#   show install.log             prints that file
#   open-session USER SESSION    as root, by "prepare" of the scenarios gnome and xfce: ends the
#                                session of USER, then sddm opens the session of this file
#
# Everything it writes goes to <tree>/build/vm-acceptance/. Root (sudo -n) is used for: dnf,
# journalctl, ss (which program has each open port), mv (hides the command of Emporium, then puts it
# back), the level of polkitd, the recorder of the password windows (busctl monitor of the system
# bus), the tools that a scenario could not close, and the change of session.

set -euo pipefail

PROTOCOL=1
ROOT=$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)
RUN=$ROOT/build/vm-acceptance
SCENARIOS_PY=$ROOT/scripts/acceptance/scenarios.py
OTHER_DESKTOPS_PY=$ROOT/scripts/acceptance/other_desktops.py
FRESH_PY=$ROOT/scripts/acceptance/fresh.py
MONITOR_UNIT=arcana-vm-acceptance-monitor
# Arcana itself, when a scenario starts the installed command (scenarios.py)
ARCANA_UNIT=arcana-vm-acceptance-app
# The change of session, as root
SESSION_UNIT=arcana-vm-acceptance-session

# guestcontrol gives a short environment: what the commands below need
export PATH=/usr/local/bin:/usr/bin:/bin:/usr/sbin:/sbin
USER_ID=$(id -u)
USER_NAME=$(id -un)
if [ -z "${HOME:-}" ]; then
    HOME=$(getent passwd "$USER_NAME" | cut -d: -f6)
    export HOME
fi
export XDG_RUNTIME_DIR=${XDG_RUNTIME_DIR:-/run/user/$USER_ID}
export DBUS_SESSION_BUS_ADDRESS=${DBUS_SESSION_BUS_ADDRESS:-unix:path=$XDG_RUNTIME_DIR/bus}

fail() {
    printf 'vm-acceptance-guest: %s\n' "$*" >&2
    exit 1
}

# The arguments come from the host script; they are checked all the same
scenario_name() {
    [[ ${1:-} =~ ^[a-z0-9-]{1,40}$ ]] || fail "not a scenario name: ${1:-}"
    printf '%s' "$1"
}

unit_of() { printf 'arcana-vm-%s' "$1"; }

say() { printf '%s\n' "$*"; }

# --- The package -----------------------------------------------------------------

# dnf_log COMMAND...: dnf as root (never urpmi), its output in install.log
# shellcheck disable=SC2024  # the log belongs to the user on purpose
dnf_log() { sudo -n dnf -y "$@" >> "$RUN/install.log" 2>&1; }
# dnf_tools COMMAND...: the same for what the test adds, without the optional packages: a system
# with more packages than a user has could hide a missing one
dnf_tools() { dnf_log --setopt=install_weak_deps=False "$@"; }

# The VM is in French. rpm skips without an error, and without a word of "rpm -V", the languages that
# are not in %_install_langs, which the installer of Mageia writes in /etc/rpm/macros.
french_is_there() {
    [ -f /usr/share/locale/fr/LC_MESSAGES/arcana.mo ] \
        || fail "the French translation (arcana.mo) is not installed; %_install_langs is \"$(rpm --eval '%{?_install_langs}')\""
    say "traduction française d'Arcana : installée"
}

# The only RPM of Arcana that this run built
built_package() {
    local package
    package=$(find "$RUN/rpmbuild/RPMS" -name 'arcana-*.noarch.rpm')
    [ -f "$package" ] || fail "rpmbuild gave no package, or several (see install.log)"
    printf '%s' "$package"
}

# The same version may be there already, from another commit or without the optional packages: dnf
# would keep it.
remove_arcana() {
    rpm -q arcana > /dev/null 2>&1 || return 0
    say "retiré d'abord : $(rpm -q arcana)"
    dnf_log remove arcana || fail "dnf remove arcana failed (see install.log)"
}

# As a user does, with the optional packages, and verified
install_arcana() {
    local package=$1 differences
    dnf_log install "$package" || fail "dnf install of the RPM failed (see install.log)"
    say "installé : $(rpm -q arcana), construit depuis $(git -C "$ROOT" rev-parse HEAD)"
    french_is_there
    differences=$(rpm -V arcana 2>&1) || fail "rpm -V arcana: $differences"
    say "rpm -V arcana : aucune différence"
}

# The services that the packages recommended by Arcana may switch on, "UNIT ENABLED ACTIVE", then the
# open ports, "port PROTOCOL ADDRESS PROGRAM". Read by fresh.py.
services_now() {
    local unit
    for unit in avahi-daemon.service avahi-daemon.socket cups.service cups.socket cups.path cups-browsed.service; do
        printf '%s %s %s\n' "$unit" "$(systemctl is-enabled "$unit" 2> /dev/null || true)" "$(systemctl is-active "$unit" 2> /dev/null || true)"
    done
    sudo -n ss --tcp --udp --listening --processes --numeric --no-header \
        | awk '{ program = $7; sub(/^users:\(\("/, "", program); sub(/".*/, "", program); print "port", $1, $5, program }'
}

package_names() { rpm -qa --queryformat '%{NAME}\n' | grep -v -x gpg-pubkey | sort -u; }

cmd_install() {
    local version top package requires=() built=()
    mkdir -p "$RUN"
    : > "$RUN/install.log"
    rm -f "$RUN/proved-on-a-new-system.txt"
    package_names > "$RUN/packages-before.txt"
    top=$RUN/rpmbuild
    rm -rf "$top"
    mkdir -p "$top/SOURCES"
    cd "$ROOT"
    version=$(sed -n 's/^__version__ = "\(.*\)"$/\1/p' src/arcana/__init__.py)
    [[ $version =~ ^[0-9][0-9A-Za-z.]*$ ]] || fail "the version of Arcana could not be read"
    # Exactly the commit, whatever lies in the tree
    git archive --format=tar.gz --prefix="arcana-$version/" -o "$top/SOURCES/arcana-$version.tar.gz" HEAD
    # rpm-mageia-setup-build has the macro %mkrel of the spec file
    dnf_tools install rpm-build rpm-mageia-setup-build || fail "dnf install rpm-build failed (see install.log)"
    mapfile -t requires < <(rpmspec -q --buildrequires packaging/arcana.spec 2>> "$RUN/install.log")
    [ "${#requires[@]}" -gt 0 ] || fail "the BuildRequires of packaging/arcana.spec could not be read (see install.log)"
    dnf_tools install "${requires[@]}" || fail "dnf install of the BuildRequires failed (see install.log)"
    rpmbuild -bb --define "_topdir $top" packaging/arcana.spec >> "$RUN/install.log" 2>&1 || fail "rpmbuild failed (see install.log)"
    package=$(built_package)
    # A new Mageia has none of what the build needed: a package left here could hide one that the RPM of
    # Arcana should ask for
    mapfile -t built < <(package_names | comm -13 "$RUN/packages-before.txt" -)
    if [ "${#built[@]}" -gt 0 ]; then
        dnf_log --setopt=clean_requirements_on_remove=False remove "${built[@]}" || fail "dnf remove of the build packages failed (see install.log)"
    fi
    say "paquets de construction retirés : ${#built[@]}"
    remove_arcana
    services_now > "$RUN/services-before.txt"
    install_arcana "$package"
    services_now > "$RUN/services-after.txt"
}

# --- A new Mageia --------------------------------------------------------------------

# Emporium is in the snapshot, but not in a new Mageia. Its package has no repository, so it is never
# removed. Its command is hidden, which is what Arcana looks at, and it comes back whatever happens.
EMPORIUM=/usr/bin/emporium
HIDDEN=$EMPORIUM.hidden-by-the-acceptance-test
hide_emporium() {
    if [ -e "$EMPORIUM" ]; then
        sudo -n mv "$EMPORIUM" "$HIDDEN" || fail "Emporium could not be hidden"
        say "Emporium: hidden for this scenario"
    else
        say "Emporium: not installed"
    fi
}
show_emporium() {
    [ -e "$HIDDEN" ] || return 0
    sudo -n mv "$HIDDEN" "$EMPORIUM" || fail "Emporium is still hidden: $HIDDEN"
    say "Emporium: back"
}

# After "double-click", whatever it left: Arcana with every tool that dnf brings with it
restore_arcana() {
    [ -f "$RUN/double-click-played" ] || return 0
    remove_arcana
    install_arcana "$(built_package)"
    rm "$RUN/double-click-played"
}

# The tools of the catalog that the snapshot does not have: installed for the run (the next
# restore forgets them), so that every entry is tried. Only for the scenarios that open tools:
# start-light and start-dark must see the system as the RPM left it.
install_tools() {
    local packages=()
    mapfile -t packages < <(XDG_CURRENT_DESKTOP=${XDG_CURRENT_DESKTOP:-KDE} /usr/bin/python3 "$SCENARIOS_PY" missing-packages)
    if [ "${#packages[@]}" = 0 ]; then
        say "tools: every package of the catalog is there"
        return
    fi
    say "tools installed for this run, missing from the snapshot: ${packages[*]}"
    dnf_tools install "${packages[@]}" || fail "dnf install ${packages[*]} failed: $(tail -n 3 "$RUN/install.log" | tr '\n' ' ')"
}

# For the button "Install" with Emporium: no tool for the disks, whoever installed it.
prepare_missing() {
    local package wanted=() found=()
    mapfile -t wanted < <(/usr/bin/python3 "$SCENARIOS_PY" packages disks)
    [ "${#wanted[@]}" -gt 0 ] || fail "scenarios.py gave no package for the disks"
    for package in "${wanted[@]}"; do
        if rpm -q "$package" > /dev/null 2>&1; then found+=("$package"); fi
    done
    say "tools removed for this scenario: ${found[*]:-none was there}"
    if [ "${#found[@]}" -gt 0 ]; then
        dnf_log remove "${found[@]}" || fail "dnf remove ${found[*]} failed (see install.log)"
    fi
}

# The screen reader. Orca does not start without lib64louis20, and its package does not ask for it.
prepare_screen_reader() {
    dnf_tools install orca lib64louis20 || fail "dnf install orca failed (see install.log)"
    say "screen reader: $(rpm -q orca lib64louis20 | tr '\n' ' ')"
    { screen_reader_setting get-property ScreenReaderEnabled && screen_reader_setting get-property IsEnabled; } \
        > "$RUN/screen-reader-start" || fail "the settings of the screen reader could not be read"
}

# screen_reader_setting get-property NAME | set-property NAME b VALUE: for the session,
# ScreenReaderEnabled ("a screen reader is on") or IsEnabled ("the programs describe their windows")
screen_reader_setting() {
    local verb=$1
    shift
    busctl --user "$verb" org.a11y.Bus /org/a11y/bus org.a11y.Status "$@"
}

# As before the scenario, even when it was stopped before its end. Orca ends with its service.
# IsEnabled comes last: ScreenReaderEnabled turns it on, and leaves it on (screen_reader.py).
restore_screen_reader() {
    local start reader enabled
    [ -f "$RUN/screen-reader-start" ] || return 0
    start=$(tr '\n' ' ' < "$RUN/screen-reader-start")
    [[ $start =~ ^b\ (true|false)\ b\ (true|false)\ $ ]] || fail "not the settings of the screen reader: $start"
    reader=${BASH_REMATCH[1]} enabled=${BASH_REMATCH[2]}
    { screen_reader_setting set-property ScreenReaderEnabled b "$reader" \
        && screen_reader_setting set-property IsEnabled b "$enabled"; } || fail "the settings of the screen reader were not restored"
    rm "$RUN/screen-reader-start"
    say "screen reader: ScreenReaderEnabled is $reader and IsEnabled is $enabled again"
}

# --- Another desktop ----------------------------------------------------------------

# prepare_desktop PACKAGE SESSION: installs a small desktop (the next restore of the snapshot
# forgets it), then opens its session in the place of the one of Plasma. Until the packages are
# there, nothing has changed. The host waits for the new session.
prepare_desktop() {
    local package=$1 session=$2 free
    systemctl is-active --quiet sddm.service || fail "la session de cette VM n'est pas ouverte par sddm : elle n'est pas changée"
    free=$(df --output=avail -k /usr | tail -n 1 | tr -dc '0-9')
    [ "${free:-0}" -ge $((3 * 1024 * 1024)) ] || fail "il manque de la place pour $package : $((${free:-0} / 1024)) Mio libres, 3072 demandés"
    dnf_tools install "$package" || fail "$package n'a pas pu être installé (réseau ?) : $(tail -n 3 "$RUN/install.log" | tr '\n' ' ')"
    say "bureau installé : $(rpm -q "$package")"
    [ -n "$(find /usr/share/wayland-sessions /usr/share/xsessions -name "$session" 2> /dev/null)" ] || fail "le fichier de session $session n'existe pas"
    # Not a child of this command, which belongs to the session that ends
    sudo -n systemctl reset-failed "$SESSION_UNIT.service" > /dev/null 2>&1 || true
    sudo -n systemd-run --unit="$SESSION_UNIT" --collect --quiet \
        -- /bin/bash "$ROOT/scripts/acceptance/vm-acceptance-guest.sh" open-session "$USER_NAME" "$session" \
        || fail "le changement de session n'a pas pu être lancé"
    say "session demandée : $session"
}

# As root. Read in the package sddm 0.21.0 of Mageia 10: the files of sddm.conf.d are read first and
# /etc/sddm.conf wins (sddm.conf(5)); the automatic login only happens at the start of the service.
cmd_open_session() {
    local user=${1:-} session=${2:-} uid
    [ "$USER_ID" = 0 ] || fail "open-session: not root"
    [[ $user =~ ^[a-z_][a-z0-9_-]{0,31}$ ]] || fail "not a user name: $user"
    [[ $session =~ ^[a-z-]{1,40}\.desktop$ ]] || fail "not a session: $session"
    uid=$(id -u "$user")
    # The command that started this one has the time to end
    sleep 3
    mkdir -p /etc/sddm.conf.d
    printf '[Autologin]\nUser=%s\nSession=%s\n' "$user" "$session" > /etc/sddm.conf.d/zz-arcana-vm-acceptance.conf
    [ ! -f /etc/sddm.conf ] || sed -i -E '/^\[Autologin\]/,/^\[[^A]/ s/^(User|Session)[ =]/#&/' /etc/sddm.conf
    systemctl stop sddm.service
    # systemd --user too: it would give the variables of the old session to the new one
    loginctl terminate-user "$user" || true
    # Until it is really over, 30 seconds at most: "is-active --quiet" fails for "deactivating" too
    for _ in $(seq 60); do
        case $(systemctl is-active "user@$uid.service" || true) in
            inactive | failed) break ;;
        esac
        sleep 0.5
    done
    systemctl reset-failed sddm.service || true
    systemctl start sddm.service
    # The guest additions answer the host from inside the sessions of the user. For each command of
    # guestcontrol, VBoxService opens a PAM session (service "login") in its own process: pam_systemd
    # moves that process out of vboxguest.service, into a scope of the user, and "terminate-user"
    # above stops it with the rest. It ends without an error, and the unit of Mageia 10 only has
    # Restart=on-failure: nothing starts it again, and the host gets no answer any more (sixth run,
    # 2026-12-29). Not before this line: the host asks every 3 seconds, each question opens a session
    # of the user, and user@UID.service starts again before the wait above has seen it stop.
    systemctl restart vboxguest.service \
        || fail "vboxguest.service could not be started again: the host gets no answer from the VM any more"
}

cmd_prepare() {
    local name
    name=$(scenario_name "${1:-}")
    mkdir -p "$RUN"
    show_emporium
    restore_arcana
    case $name in
        fresh) hide_emporium ;;
        double-click)
            hide_emporium
            touch "$RUN/double-click-played"
            ;;
        start-light) theme_save; apply_scheme BreezeLight ;;
        start-dark) theme_save; apply_scheme BreezeDark ;;
        cancelled | tools | left-open | software | keyboard) install_tools ;;
        install-button) prepare_missing ;;
        screen-reader) prepare_screen_reader ;;
        # Not gnome.desktop: it exists for X11 too
        gnome) prepare_desktop task-gnome-minimal gnome-wayland.desktop ;;
        xfce) prepare_desktop task-xfce-minimal xfce.desktop ;;
        *) say "nothing to prepare" ;;
    esac
    say "prepared: $name"
}

# --- The colour scheme of the session ------------------------------------------

theme_save() {
    if [ ! -f "$RUN/theme-start" ]; then
        kreadconfig6 --file kdeglobals --group General --key ColorScheme > "$RUN/theme-start" 2> /dev/null || : > "$RUN/theme-start"
        say "colour scheme at the start: $(cat "$RUN/theme-start")"
    fi
}
apply_scheme() {
    [[ $1 =~ ^[A-Za-z0-9]+$ ]] || fail "not a colour scheme: $1"
    # plasma-apply-colorscheme makes a QGuiApplication (plasma-workspace 6.5.5,
    # kcms/colors/plasma-apply-colorscheme.cpp) and guestcontrol gives no
    # display: the platform "offscreen" is enough, it only writes kdeglobals
    # and tells the session over D-Bus
    local rc=0
    QT_QPA_PLATFORM=offscreen plasma-apply-colorscheme "$1" > "$RUN/theme.log" 2>&1 || rc=$?
    if [ "$rc" != 0 ]; then
        # Its message says why (for instance a scheme that does not exist, with the list of those that do)
        cat "$RUN/theme.log"
        fail "plasma-apply-colorscheme $1 failed (code $rc): $(head -c 600 "$RUN/theme.log" | tr '\n' ' ')"
    fi
    say "colour scheme: $1 (kdeglobals: $(kreadconfig6 --file kdeglobals --group General --key ColorScheme 2> /dev/null || true))"
}
# scheme_known NAME: whether plasma-apply-colorscheme --list-schemes lists
# NAME (lines " * NAME" or " * NAME (current color scheme)", the second one
# translated; plasma-workspace 6.5.5, plasma-apply-colorscheme.cpp)
scheme_known() {
    [[ $1 =~ ^[A-Za-z0-9]+$ ]] || return 1
    QT_QPA_PLATFORM=offscreen plasma-apply-colorscheme --list-schemes > "$RUN/theme-list.log" 2>&1 || return 1
    grep -q -E "^ \* $1( |\$)" "$RUN/theme-list.log"
}
cmd_theme() {
    mkdir -p "$RUN"
    case ${1:-} in
        restore)
            # The name kept at the start may not be one plasma-apply-colorscheme knows: in the
            # VM of Emporium it was "Breeze", and Breeze 6.5.5 has BreezeClassic, BreezeDark and
            # BreezeLight only (colors/ of plasma/breeze, tag v6.5.5).
            local start=
            [ -f "$RUN/theme-start" ] && start=$(head -n 1 "$RUN/theme-start")
            if [ -z "$start" ]; then
                say "no colour scheme kept at the start: BreezeLight"
                start=BreezeLight
            elif ! scheme_known "$start"; then
                say "the colour scheme of the start, \"$(printf '%s' "$start" | head -c 60)\", is not in plasma-apply-colorscheme --list-schemes: BreezeLight instead"
                start=BreezeLight
            fi
            apply_scheme "$start"
            ;;
        *) fail "theme restore" ;;
    esac
}

# --- Status ----------------------------------------------------------------------

# The first layout of the keyboard of the session: Plasma's own setting,
# else the one of the system
keyboard_layout() {
    local layout
    layout=$(kreadconfig6 --file kxkbrc --group Layout --key LayoutList 2> /dev/null | cut -d, -f1 || true)
    if [ -z "$layout" ]; then
        layout=$(localectl status 2> /dev/null | sed -n 's/^ *X11 Layout: *//p' | cut -d, -f1 || true)
    fi
    printf '%s' "${layout:-unknown}"
}

cmd_status() {
    local display type active
    if sudo -n true 2> /dev/null; then say "sudo: yes"; else say "sudo: no"; fi
    display=$(loginctl show-user "$USER_NAME" --property=Display --value 2> /dev/null || true)
    if [ -n "$display" ]; then
        type=$(loginctl show-session "$display" --property=Type --value 2> /dev/null || true)
        active=$(loginctl show-session "$display" --property=Active --value 2> /dev/null || true)
        say "session: $display $type active=$active"
    else
        say "session: none"
    fi
    if pgrep -u "$USER_ID" -f polkit-kde-authentication-agent-1 > /dev/null; then say "agent: yes"; else say "agent: no"; fi
    say "keyboard: $(keyboard_layout)"
    # The names of the variables of the user manager, and the values of a few
    say "environment: $(systemctl --user show-environment 2> /dev/null | cut -d= -f1 | tr '\n' ' ')"
    systemctl --user show-environment 2> /dev/null | grep -E '^(WAYLAND_DISPLAY|DISPLAY|XDG_CURRENT_DESKTOP|XDG_SESSION_TYPE|QT_QPA_PLATFORMTHEME|LANG)=' | sed 's/^/environment: /' || true
    say "versions: $(rpm -q polkit polkit-kde-agent-1 plasma-workspace kwin-wayland systemd emporium timeshift partitionmanager systemdgenie bleachbit 2>&1 | tr '\n' ' ')"
    # Arcana opens the page of Plasma only when NetworkManager runs, otherwise draknetcenter
    say "NetworkManager: $(systemctl is-active NetworkManager 2> /dev/null || true); network: $(systemctl is-active network 2> /dev/null || true)"
}

# --- One scenario ------------------------------------------------------------------

polkit_level() {
    sudo -n busctl set-property org.freedesktop.PolicyKit1 /org/freedesktop/LogControl1 org.freedesktop.LogControl1 LogLevel s info > /dev/null 2>&1 || true
    sudo -n busctl get-property org.freedesktop.PolicyKit1 /org/freedesktop/LogControl1 org.freedesktop.LogControl1 LogLevel 2> /dev/null || echo "unknown"
}

cmd_start() {
    local name dir unit
    name=$(scenario_name "${1:-}")
    dir=$RUN/$name
    unit=$(unit_of "$name")
    rm -rf "$dir" "$RUN/ack"
    mkdir -p "$dir" "$RUN/ack"
    date +%s > "$dir/start-time"
    say "polkit level: $(polkit_level)"
    # The recorder of the password windows: every call of polkitd to the agent.
    # stdbuf: one line at a time in the file, not a block
    sudo -n systemctl stop "$MONITOR_UNIT.service" > /dev/null 2>&1 || true
    sudo -n systemctl reset-failed "$MONITOR_UNIT.service" > /dev/null 2>&1 || true
    sudo -n systemd-run --unit="$MONITOR_UNIT" --collect --quiet \
        -p "StandardOutput=file:$dir/windows.log" -p "StandardError=file:$dir/windows.err" \
        -- /usr/bin/stdbuf -oL /usr/bin/busctl monitor --system \
        "--match=type='method_call',interface='org.freedesktop.PolicyKit1.AuthenticationAgent',member='BeginAuthentication'" \
        || fail "could not start the recorder of the password windows"
    systemctl --user stop "$unit.service" > /dev/null 2>&1 || true
    systemctl --user reset-failed "$unit.service" > /dev/null 2>&1 || true
    # By systemd --user, not by guestcontrol: only a program of the session gets a password window.
    # No ExitType=cgroup here: the end of the scenario must end what it left open.
    systemd-run --user --unit="$unit" --collect --quiet \
        -- /bin/bash "$ROOT/scripts/acceptance/vm-acceptance-guest.sh" run-scenario "$name" \
        || fail "systemd-run --user could not start the scenario"
    say "started: $unit"
}

# Run by systemd --user (cmd_start): the scenario, its output in its log, its exit code in a file
cmd_run_scenario() {
    local name dir rc=0 program=$SCENARIOS_PY
    name=$(scenario_name "${1:-}")
    dir=$RUN/$name
    case $name in
        gnome | xfce) program=$OTHER_DESKTOPS_PY ;;
        fresh | double-click) program=$FRESH_PY ;;
    esac
    # /usr/bin/python3 and the installed package: never the sources of the tree
    env -u PYTHONPATH /usr/bin/python3 "$program" run "$name" "$dir" "$RUN/ack" > "$dir/scenario.log" 2>&1 || rc=$?
    echo "$rc" > "$dir/exit-code"
}

cmd_poll() {
    local name dir offset state=gone code=- windows=0
    name=$(scenario_name "${1:-}")
    [[ ${2:-} =~ ^[0-9]{1,12}$ ]] || fail "not an offset: ${2:-}"
    offset=$2
    dir=$RUN/$name
    if [ -f "$dir/exit-code" ]; then
        state=ended
        code=$(head -c 8 "$dir/exit-code" | tr -dc '0-9')
    elif systemctl --user is-active --quiet "$(unit_of "$name").service"; then
        state=running
    fi
    if [ -f "$dir/windows.log" ]; then
        windows=$(grep -c 'Member=BeginAuthentication' "$dir/windows.log" || true)
    fi
    printf 'STATE %s %s %s\n' "$state" "${code:--}" "$windows"
    # At most 1 MiB at a time: the host asks again
    if [ -f "$dir/scenario.log" ]; then
        tail -c +"$((offset + 1))" "$dir/scenario.log" | head -c 1048576
    fi
}

cmd_ack() {
    local name number word
    name=$(scenario_name "${1:-}")
    [[ ${2:-} =~ ^[0-9]{1,4}$ ]] || fail "not a request number: ${2:-}"
    number=$2
    case ${3:-} in
        ok | typed | cancelled | none) word=$3 ;;
        *) fail "not an answer: ${3:-}" ;;
    esac
    mkdir -p "$RUN/ack"
    printf '%s\n' "$word" > "$RUN/ack/.$number"
    mv "$RUN/ack/.$number" "$RUN/ack/$number"
    say "answered $number: $word ($name)"
}

cmd_stop() {
    local name
    name=$(scenario_name "${1:-}")
    systemctl --user stop "$(unit_of "$name").service" "$ARCANA_UNIT.service" > /dev/null 2>&1 || true
    sudo -n systemctl stop "$MONITOR_UNIT.service" > /dev/null 2>&1 || true
    [ "$name" != screen-reader ] || restore_screen_reader
    show_emporium
    say "stopped: $name"
}

cmd_after() {
    local name dir start
    name=$(scenario_name "${1:-}")
    dir=$RUN/$name
    start=$(cat "$dir/start-time" 2> /dev/null || date +%s)
    {
        echo "== rpm -q"
        rpm -q arcana emporium 2>&1 || true
        echo "== NetworkManager, network"
        systemctl is-active NetworkManager network 2>&1 || true
        echo "== password windows (calls of polkitd to the agent: action)"
        if [ -f "$dir/windows.log" ]; then
            awk '/Member=BeginAuthentication/ { want = 1; next } want && /STRING "/ { sub(/^[^"]*"/, ""); sub(/".*$/, ""); print; want = 0 }' "$dir/windows.log"
        fi
        echo "== polkitd since the start of the scenario"
        sudo -n journalctl -b --since "@$start" -u polkit.service -o short-iso --no-pager 2>&1 | grep -E 'successfully authenticated|FAILED to authenticate' || true
        case $name in
            gnome | xfce)
                # Its output is in the journal only: the unit is forgotten when it ends
                echo "== the change of session (journal of $SESSION_UNIT)"
                sudo -n journalctl -b -u "$SESSION_UNIT.service" -o short-iso --no-pager 2>&1 | tail -n 12 || true
                ;;
        esac
        crash_list
        echo "== the scenario (start and now, seconds since 1970, clock of the VM)"
        echo "WINDOW $start $(date +%s)"
    } > "$dir/after.txt" 2>&1
    cat "$dir/after.txt"
}

# The crashes of the boot, one line each, "CRASH <time> <pid> <signal>
# <program>", the time being the one of the crash (seconds since 1970): the
# field COREDUMP_TIMESTAMP that systemd-coredump writes from the kernel ("%t:
# time of dump", coredump.c of systemd 258). The time of the entry in the
# journal is later: systemd-coredump writes it once the core is saved and
# read, and "coredumpctl list --since" and its column TIME use that one
# (sd_journal_seek_realtime_usec() and sd_journal_get_realtime_usec(),
# coredumpctl.c). The host gives each
# crash to the scenario that ran at its time. The services of systemd-coredump
# still at work are waited for first (2 minutes at most), so that a crash
# that already happened is in the journal.
crash_list() {
    local waited entry time pid signal program
    echo "== crashes of the boot (time of the crash, systemd-coredump)"
    for waited in $(seq 0 60); do
        # Not in a pipe to "grep -q", which may end before systemctl: with pipefail, it is then a failure
        [ -n "$(systemctl list-units --no-legend --plain --state=active,activating 'systemd-coredump@*' 2> /dev/null)" ] || break
        [ "$waited" -lt 60 ] || { echo "systemd-coredump still at work after 120 s"; break; }
        sleep 2
    done
    sudo -n journalctl -b MESSAGE_ID=fc2e22bc6ee647b6b90729ab34a250b1 -o json --no-pager \
        --output-fields=COREDUMP_TIMESTAMP,COREDUMP_PID,COREDUMP_SIGNAL_NAME,COREDUMP_EXE 2> /dev/null | head -n 200 \
        | while IFS= read -r entry; do
            # One JSON object a line (journalctl -o json); its fields are strings
            time=$(printf '%s\n' "$entry" | sed -n -E 's/.*"COREDUMP_TIMESTAMP" *: *"([0-9]{7,20})".*/\1/p')
            pid=$(printf '%s\n' "$entry" | sed -n -E 's/.*"COREDUMP_PID" *: *"([0-9]{1,10})".*/\1/p')
            signal=$(printf '%s\n' "$entry" | sed -n -E 's/.*"COREDUMP_SIGNAL_NAME" *: *"([A-Z0-9]{1,12})".*/\1/p')
            program=$(printf '%s\n' "$entry" | sed -n -E 's/.*"COREDUMP_EXE" *: *"([^"]{1,300})".*/\1/p')
            [ "${#time}" -gt 6 ] || continue
            echo "CRASH ${time%??????} ${pid:-0} ${signal:--} ${program:-?}"
        done || true
}

cmd_show() {
    [ "${1:-}" = install.log ] || fail "not a file of the run: ${1:-}"
    if [ -f "$RUN/install.log" ]; then cat "$RUN/install.log"; fi
}

case ${1:-} in
    version) say "arcana-vm-acceptance-guest $PROTOCOL" ;;
    status) cmd_status ;;
    install) cmd_install ;;
    prepare) shift; cmd_prepare "$@" ;;
    start) shift; cmd_start "$@" ;;
    run-scenario) shift; cmd_run_scenario "$@" ;;
    poll) shift; cmd_poll "$@" ;;
    ack) shift; cmd_ack "$@" ;;
    stop) shift; cmd_stop "$@" ;;
    after) shift; cmd_after "$@" ;;
    crashes) crash_list ;;
    open-session) shift; cmd_open_session "$@" ;;
    theme) shift; cmd_theme "$@" ;;
    show) shift; cmd_show "$@" ;;
    -h | --help) sed -n '7,/^$/{/^$/!p}' "${BASH_SOURCE[0]}" | sed 's/^# \{0,1\}//' ;;
    *) fail "unknown command: ${1:-} (see --help)" ;;
esac
