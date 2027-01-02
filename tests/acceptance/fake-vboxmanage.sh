#!/usr/bin/env bash
# SPDX-FileCopyrightText: 2026 VertOurs
# SPDX-License-Identifier: GPL-2.0-or-later AND BSD-3-Clause
# From tools/tests/vm-acceptance-mock.sh of Emporium, https://github.com/VertOurs/Emporium,
# commit cb6c3e1a6e73a3118c4d11b9d33b5a1d68c4d7ee, BSD-3-Clause (LICENSES/BSD-3-Clause.txt), changed for Arcana.
#
# A fake VBoxManage: the VM, its guest additions and vm-acceptance-guest.sh. test_vm_acceptance.py
# puts it first in PATH. Its state is in $MOCK_STATE; every call is written to calls.log.
set -uo pipefail
state=$MOCK_STATE
printf '%s\n' "$*" | sed -E 's/--passwordfile [^ ]+/--passwordfile FILE/' >> "$state/calls.log"
png() { printf '%s' 'iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mNk+M9QDwADhgGAWjR9awAAAABJRU5ErkJggg==' | base64 -d > "$1"; }

case $1 in
    showvminfo)
        [ "$2" = Mageia-arcana ] || { echo "VBoxManage: error: Could not find a registered machine named '$2'" >&2; exit 1; }
        printf 'name="%s"\nVMState="%s"\n' "$2" "$(cat "$state/vmstate")"
        ;;
    snapshot)
        case $3 in
            list) printf 'SnapshotName="arcana-base-0"\nSnapshotName-1="arcana-base-1"\nCurrentSnapshotName="arcana-base-1"\n'
                # A long history of snapshots
                seq -f 'SnapshotName-1-%.0f="later"' "${MOCK_SNAPSHOTS:-0}" ;;
            restore) [ "$4" = arcana-base-1 ] || exit 1; echo saved > "$state/vmstate" ;;
            *) echo "the mock does not know: $*" >&2; exit 2 ;;
        esac
        ;;
    startvm) echo running > "$state/vmstate" ;;
    controlvm)
        [ "$(cat "$state/vmstate")" = running ] || { echo "VBoxManage: error: Machine is not running" >&2; exit 1; }
        case $3 in
            screenshotpng) png "$4" ;;
            keyboardputfile)
                # What a person would see typed: the mock only says that the file was typed
                [ "$(stat -c %a "$4")" = 600 ] || exit 1
                echo typed >> "$state/keyboard.log"
                ;;
            keyboardputscancode) echo "scancode ${*:4}" >> "$state/keyboard.log" ;;
            poweroff) echo poweroff > "$state/vmstate" ;;
            *) echo "the mock does not know: $*" >&2; exit 2 ;;
        esac
        ;;
    guestcontrol)
        [ "$(cat "$state/vmstate")" = running ] || exit 1
        # The file "silent": the guest additions stopped with the session that "prepare gnome" ended
        if [ -f "$state/silent" ]; then
            echo "VBoxManage: error: The guest execution service is not ready (yet)" >&2
            exit 1
        fi
        shift 3
        passwordfile=
        while [ $# -gt 0 ] && [ "$1" != -- ]; do
            case $1 in
                --passwordfile) passwordfile=$2; shift 2 ;;
                --username | --putenv | --timeout) shift 2 ;;
                *) shift ;;
            esac
        done
        shift
        # The guest checks the password as the user logs in
        [ "$(head -n 1 "$passwordfile")" = "$MOCK_PASSWORD" ] || { echo "authentication failed" >&2; exit 1; }
        guest() {
            local count
            case $1 in
                /bin/true) return 0 ;;
                /usr/bin/id)
                    count=$(($(cat "$state/id-calls" 2> /dev/null || echo 0) + 1))
                    echo "$count" > "$state/id-calls"
                    # MOCK_ID: thrice-first, the first output three times
                    # (one guess of the first run of 18 Dec.); whole, "id"
                    # without its "-u" (the other guess)
                    case ${MOCK_ID:-} in
                        thrice-first) if [ "$count" = 1 ]; then printf '1000\n1000\n1000\n'; else echo 1000; fi ;;
                        whole) echo "uid=1000(vertours) gid=1000(vertours) groupes=1000(vertours),10(wheel)" ;;
                        *) if [ "${2:-}" = -u ]; then echo 1000; else echo "uid=1000(vertours) gid=1000(vertours) groupes=1000(vertours)"; fi ;;
                    esac
                    ;;
                /usr/bin/getent) echo "vertours:x:1000:1000::/home/vertours:/bin/bash" ;;
                /usr/bin/sudo | /usr/bin/pgrep) return 0 ;;
                /usr/bin/loginctl)
                    # show-user|show-session NAME --property=P... [--value]
                    local argument value=0 property answer properties=()
                    for argument in "${@:4}"; do
                        case $argument in
                            --property=*) properties+=("${argument#--property=}") ;;
                            --value) value=1 ;;
                        esac
                    done
                    for property in "${properties[@]}"; do
                        case $2/$property in
                            # The file "desktop": the session that "prepare gnome" or "prepare xfce" opened
                            show-user/Display) if [ -f "$state/desktop" ]; then answer=c3; else answer=c2; fi ;;
                            show-session/Desktop) answer=$(cat "$state/desktop" 2> /dev/null || echo KDE) ;;
                            show-session/Type) if [ "$(cat "$state/desktop" 2> /dev/null)" = XFCE ]; then answer=x11; else answer=wayland; fi ;;
                            show-session/Active) answer=yes ;;
                            # MOCK_LOCKED=start: locked from the start; the file "locked": locked since
                            show-session/LockedHint) if [ "${MOCK_LOCKED:-}" = start ] || [ -f "$state/locked" ]; then answer=yes; else answer=no; fi ;;
                            *) echo "the mock does not know: loginctl ${*:2}" >&2; return 1 ;;
                        esac
                        if [ "$value" = 1 ]; then echo "$answer"; else echo "$property=$answer"; fi
                    done
                    ;;
                /usr/bin/kreadconfig6)
                    # --file FILE --group G... --key K: the keyboard, or what kwriteconfig6 wrote (default true)
                    if [ "$3" = kxkbrc ]; then
                        echo "${MOCK_LAYOUT:-fr}"
                    elif [ "${MOCK_SCREEN_FAIL:-}" = readback ]; then
                        echo true
                    else
                        grep -x -F -- "${*:2}" "$state/written" > /dev/null 2>&1 && echo false || echo true
                    fi
                    ;;
                /usr/bin/kwriteconfig6)
                    # the same arguments as kreadconfig6, then --type bool false
                    [ "${MOCK_SCREEN_FAIL:-}" != kwrite ] || { echo "kwriteconfig6: could not write" >&2; return 2; }
                    local wanted=("${@:2}")
                    printf '%s\n' "${wanted[*]:0:$((${#wanted[@]} - 3))}" >> "$state/written"
                    ;;
                /usr/bin/busctl)
                    # --user call SERVICE OBJECT INTERFACE METHOD
                    echo "${7:-}" >> "$state/screen.log"
                    if [ "${MOCK_SCREEN_FAIL:-}" = busctl ] && [ "${7:-}" = configure ]; then
                        echo "Call failed: The name org.freedesktop.ScreenSaver was not provided by any .service files" >&2
                        return 1
                    fi
                    ;;
                /usr/bin/env)
                    # env NAME=VALUE... PROGRAM ARGUMENT...
                    shift
                    while [ $# -gt 0 ] && [[ $1 == *=* ]]; do shift; done
                    guest "$@"
                    ;;
                /usr/bin/git)
                    case $4 in
                        log) echo "$MOCK_SHA test: the commit of the mock" ;;
                        ls-remote)
                            # MOCK_NETWORK: how many tries fail before origin
                            # answers, or "never"
                            count=$(($(cat "$state/ls-remote-calls" 2> /dev/null || echo 0) + 1))
                            echo "$count" > "$state/ls-remote-calls"
                            if [ "${MOCK_NETWORK:-0}" = never ] || [ "$count" -le "${MOCK_NETWORK:-0}" ]; then
                                echo "fatal: unable to access 'https://github.com/VertOurs/Arcana.git/': Could not resolve host: github.com" >&2
                                return 128
                            fi
                            if [ "$5" = --heads ]; then printf '%s\trefs/heads/%s\n' "$MOCK_SHA" "$7"; else printf '%s\tHEAD\n' "$MOCK_SHA"; fi
                            ;;
                        fetch)
                            # MOCK_FETCH_FAILS: how many tries of git fetch fail first
                            count=$(($(cat "$state/fetch-calls" 2> /dev/null || echo 0) + 1))
                            echo "$count" > "$state/fetch-calls"
                            if [ "$count" -le "${MOCK_FETCH_FAILS:-0}" ]; then
                                echo "fatal: unable to access 'https://github.com/VertOurs/Arcana.git/': Failed to connect to github.com port 443 after 20 ms: Could not connect to server" >&2
                                return 128
                            fi
                            ;;
                        *) return 0 ;;
                    esac
                    ;;
                # The network of a VM whose link is down: no IPv4 address, no route
                /usr/sbin/ip)
                    case "${*:2}" in
                        "-4 -br addr") printf 'lo               UNKNOWN        127.0.0.1/8 \n' ;;
                        "-4 route") ;;
                        *) echo "the mock does not know: ip ${*:2}" >&2; return 1 ;;
                    esac
                    ;;
                /bin/cat)
                    [ "$2" = /etc/resolv.conf ] || return 1
                    printf '# Generated by dhcpcd\n# /etc/resolv.conf.head can replace this line\n'
                    ;;
                /bin/bash) shift 2; helper "$@" ;;
                *) echo "the mock does not know the program $1" >&2; return 1 ;;
            esac
        }
        # The scenario of the mock: each line is given once the answer it waits for is there
        # (0: at once, N: after the answer number N, 99: never)
        scenario_lines() {
            printf '%s\n' "0|vm: SHOT: first" "1|vm: PASSWORD: type" "2|vm: WINDOWS: 1-1" \
                "2|vm: KEYS: Down Left AltF4" "3|vm: TYPE: date" "4|vm: INFO: a fact <escaped> of the VM" \
                "4|vm: TOOL: Pare-feu | drakfirewall | pas encore connue | drakfw | Titre | 0 | - | à compléter : classe à écrire"
            case ${MOCK_SCENARIO:-} in
                judge) printf '%s\n' "4|vm: JUDGE: a point <judged> by a person" ;;
                leak) printf '%s\n' "4|the search field says: $MOCK_PASSWORD" ;;
                leak-word) printf '%s\n' "4|a longer word of the log: un${MOCK_PASSWORD}ed" ;;
                bad-keys) printf '%s\n' "4|vm: KEYS: Delete" ;;
                orders) printf '%s\n' "4|vm: SHOT: ../../out" '4|vm: TYPE: $(reboot)' ;;
                hang) printf '%s\n' "99|never" ;;
                fail) printf '%s\n' "4|vm: RESULT: 1 échec(s) sur 2 vérifications : HardDrake ne se ferme pas"; return ;;
            esac
            printf '%s\n' "4|vm: RESULT: PASS (2 vérifications)"
        }
        helper() {
            local dir=$state/scenario-${2:-none}
            case $1 in
                version) echo "arcana-vm-acceptance-guest ${MOCK_PROTOCOL:-1}" ;;
                status) printf 'sudo: yes\nsession: 2 wayland active=yes\nNetworkManager: inactive\n' ;;
                install)
                    [ "${MOCK_INSTALL_FAIL:-0}" = 0 ] || { echo "rpmbuild failed (see install.log)" >&2; return 1; }
                    printf 'rpm -V arcana : aucune différence\n'
                    ;;
                show) echo "the log of dnf and rpmbuild" ;;
                prepare)
                    # MOCK_DESKTOP=refused: the packages of gnome are not there; lost: its session never
                    # opens; silent: the VM gives no answer once the session of Plasma has ended
                    case ${MOCK_DESKTOP:-}/$2 in
                        refused/gnome) echo "vm-acceptance-guest: il manque de la place pour task-gnome-minimal" >&2; return 1 ;;
                        lost/gnome) ;;
                        silent/gnome) : > "$state/silent" ;;
                        */gnome | */xfce) echo "${2^^}" > "$state/desktop" ;;
                    esac
                    echo "prepared: $2"
                    ;;
                start)
                    rm -rf "$dir"
                    mkdir -p "$dir/ack"
                    # A clock of the VM of its own: 1000 s a scenario, so that the windows are apart
                    echo $(($(cat "$state/clock" 2> /dev/null || echo 1700000000) + 1000)) > "$state/clock"
                    cp "$state/clock" "$dir/start-time"
                    echo "started: $2"
                    ;;
                poll)
                    local released=0 total=0 windows=0 line gate text
                    : > "$dir/log"
                    while IFS= read -r line; do
                        gate=${line%%|*}
                        text=${line#*|}
                        total=$((total + 1))
                        if [ "$gate" = 0 ] || [ -f "$dir/ack/$gate" ]; then
                            printf '%s\n' "$text" >> "$dir/log"
                            released=$((released + 1))
                            [[ $text != "vm: PASSWORD:"* ]] || windows=$((windows + 1))
                            # MOCK_LOCKED=password: the screen locks while the window is open
                            if [ "${MOCK_LOCKED:-}" = password ] && [[ $text == *"PASSWORD:"* ]]; then : > "$state/locked"; fi
                            # A window that the scenario does not ask for
                            if [ "${MOCK_UNASKED:-0}" = 1 ] && [[ $text == *"SHOT: first"* ]]; then windows=$((windows + 1)); fi
                        else
                            break
                        fi
                    done < <(scenario_lines)
                    if [ "$released" = "$total" ]; then echo "STATE ended 0 $windows"; else echo "STATE running - $windows"; fi
                    tail -c +"$(($3 + 1))" "$dir/log"
                    ;;
                ack) echo "$4" > "$dir/ack/$3"; echo "answered $3: $4" ;;
                stop) echo "stopped: $2" ;;
                after)
                    printf '== password windows\norg.mageia.drakfirewall.pkexec.run\n== polkitd since the start of the scenario\n'
                    printf 'Operator of unix-session:2 successfully authenticated as unix-user:vertours to gain TEMPORARY authorization\n'
                    # MOCK_CRASH=late: a tool crashed during the first scenario, and its
                    # entry reaches the journal only after the checks of that scenario
                    # and one between the two scenarios (a starting state), counted for none
                    if [ "${MOCK_CRASH:-}" = late ] && [ "$(cat "$dir/start-time")" = 1700002000 ]; then
                        printf '%s\n' "CRASH 1700001050 4242 SIGABRT /usr/bin/systemdgenie" "CRASH 1700001950 4343 SIGSEGV /usr/bin/systemdgenie" >> "$state/crashes"
                    fi
                    printf '== crashes of the boot (time of the crash, systemd-coredump)\n'
                    cat "$state/crashes" 2> /dev/null
                    printf '== the scenario\nWINDOW %s %s\n' "$(cat "$dir/start-time")" "$(($(cat "$dir/start-time") + 900))"
                    ;;
                crashes) printf '== crashes of the boot (time of the crash, systemd-coredump)\n'; cat "$state/crashes" 2> /dev/null; true ;;
                theme)
                    if [ "${MOCK_THEME_FAIL:-0}" = 1 ]; then
                        echo 'Could not find theme "Breeze". The theme should be one of the following options: BreezeClassic, BreezeDark, BreezeLight'
                        echo "vm-acceptance-guest: plasma-apply-colorscheme Breeze failed (code 255)" >&2
                        return 1
                    fi
                    echo 'the colour scheme of the start, "Breeze", is not in plasma-apply-colorscheme --list-schemes: BreezeLight instead'
                    echo "colour scheme: BreezeLight (kdeglobals: BreezeLight)"
                    ;;
                *) echo "the mock does not know the command $1 of the helper" >&2; return 1 ;;
            esac
        }
        rc=0
        guest "$@" || rc=$?
        # Guest codes 1 to 93 come back as 33 to 125, 94 and above as 126
        if [ "$rc" -ge 94 ]; then exit 126; elif [ "$rc" != 0 ]; then exit $((rc + 32)); fi
        ;;
    *) echo "the mock does not know: $*" >&2; exit 2 ;;
esac
