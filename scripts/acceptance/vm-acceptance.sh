#!/usr/bin/env bash
# SPDX-FileCopyrightText: 2026 VertOurs
# SPDX-License-Identifier: GPL-2.0-or-later AND BSD-3-Clause
# From tools/vm-acceptance.sh of Emporium, https://github.com/VertOurs/Emporium,
# commit cb6c3e1a6e73a3118c4d11b9d33b5a1d68c4d7ee, BSD-3-Clause (LICENSES/BSD-3-Clause.txt), changed for Arcana.
#
# The acceptance test of a commit of Arcana in the owner's Mageia 10 VM (VirtualBox), in the
# real Plasma session, with the real password window and the real tools. How to use it, and
# what the snapshot needs: scripts/acceptance/README.md.
#
# Run on the computer that hosts the VM, with bash, coreutils, grep, sed, find and tar. It
#   1. checks VBoxManage, the VM (powered off, saved or aborted: never running), the snapshot,
#      the password file and later the keyboard,
#   2. restores the snapshot and starts the VM in a window,
#   3. waits for the guest additions, reads the uid and the home of the user, waits for the
#      Plasma session and its polkit agent, and keeps the screen on and unlocked; the run
#      stops before a scenario, and before the password is typed, when the screen is locked,
#   4. waits until the clone in the VM reaches origin, checks out the commit, builds the RPM
#      with packaging/arcana.spec, installs it with sudo -n dnf and verifies it (rpm -V),
#   5. runs each scenario (fresh.py, scenarios.py and other_desktops.py of scripts/acceptance):
#      pictures, keys and password on request, and the checks of the system after each one,
#   6. powers the VM off, on an error and on Ctrl-C too, then writes one HTML report in French,
#      the pictures in it, and an archive of the report and the logs, to hand over.
# It never takes, deletes or edits a snapshot, never exports, never changes the settings of the
# VM: "snapshot restore" of the snapshot given is all it changes, and restoring drops the
# current state of the VM. The scenarios open tools and close them: they change nothing, except that
# fresh, double-click and install-button install packages, and fresh accepts the sources that Mageia
# Update offers. The last two, gnome and xfce, install another desktop and open its session in the
# place of Plasma.
#
# Usage: vm-acceptance.sh [OPTIONS] [SCENARIO...]
#   --vm NAME             the VM (default: Mageia-arcana)
#   --snapshot NAME       the snapshot to restore (default: arcana-base-1)
#   --commit SHA          the commit to test (default: HEAD of this tree, when it is a clone)
#   --branch NAME         or the last commit of this branch of origin
#   --password-file FILE  the password of the user of the VM, one line, not readable by the
#                         group or the others, outside the repository (default:
#                         ~/.config/arcana-vm-acceptance/password)
#   --user NAME           the user of the VM (default: vertours)
#   --tree PATH           the clone of Arcana in the VM (default: ~/Arcana of that user)
#   --out DIR             where the reports go (default: ~/arcana-vm-acceptance)
#   --keep-running        leave the VM running at the end (and on an error)
#   --list                list the scenarios
#   SCENARIO...           only these, in this order (default: all, see --list); gnome and xfce
#                         always come last: they end the session of Plasma. double-click needs
#                         fresh before it, which gives urpmi its sources
#
# Environment (for tuning; the defaults are the ones of a real run):
#   ARCANA_VM_VBOXMANAGE        the VBoxManage program (default: VBoxManage)
#   ARCANA_VM_POLL_SECONDS      how often the log of a scenario is read (1)
#   ARCANA_VM_SHOT_PAUSE        pause before a picture, in seconds (0.8)
#   ARCANA_VM_WINDOW_PAUSE      pause between the password window and its picture (1.5)
#   ARCANA_VM_WINDOW_WAIT       how long a password window is waited for (60)
#   ARCANA_VM_UNEXPECTED_WAIT   how long a password window that no scenario asked for stays
#                               open before Escape (30)
#   ARCANA_VM_SCENARIO_TIMEOUT  how long a scenario may last (3600)
#   ARCANA_VM_BOOT_TIMEOUT      how long the start of the VM may last (300)
#   ARCANA_VM_NETWORK_TIMEOUT   how long the VM may take to reach origin (180)
#   ARCANA_VM_NETWORK_POLL      seconds between two tries of origin (3)
#   ARCANA_VM_FETCH_PAUSE       seconds between two tries of git fetch (10)
#   ARCANA_VM_LOCK_PAUSE        seconds between two reads of the lock (2)
#   ARCANA_VM_KEY_PAUSE         pause after each real key, in seconds (0.3)

set -euo pipefail

ROOT=$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)
VBOXMANAGE=${ARCANA_VM_VBOXMANAGE:-VBoxManage}
POLL=${ARCANA_VM_POLL_SECONDS:-1}
SHOT_PAUSE=${ARCANA_VM_SHOT_PAUSE:-0.8}
WINDOW_PAUSE=${ARCANA_VM_WINDOW_PAUSE:-1.5}
# The scenario asks for the password once it has seen the window: this wait is short.
WINDOW_WAIT=${ARCANA_VM_WINDOW_WAIT:-60}
UNEXPECTED_WAIT=${ARCANA_VM_UNEXPECTED_WAIT:-30}
SCENARIO_TIMEOUT=${ARCANA_VM_SCENARIO_TIMEOUT:-3600}
BOOT_TIMEOUT=${ARCANA_VM_BOOT_TIMEOUT:-300}
NETWORK_TIMEOUT=${ARCANA_VM_NETWORK_TIMEOUT:-180}
NETWORK_POLL=${ARCANA_VM_NETWORK_POLL:-3}
FETCH_PAUSE=${ARCANA_VM_FETCH_PAUSE:-10}
LOCK_PAUSE=${ARCANA_VM_LOCK_PAUSE:-2}
KEY_PAUSE=${ARCANA_VM_KEY_PAUSE:-0.3}
# The language of vm-acceptance-guest.sh and scenarios.py. To raise when it changes.
PROTOCOL=1

VM=Mageia-arcana
SNAPSHOT=arcana-base-1
COMMIT=
BRANCH=
PASSWORD_FILE=$HOME/.config/arcana-vm-acceptance/password
GUEST_USER=vertours
GUEST_TREE=
OUT=$HOME/arcana-vm-acceptance
KEEP=0

# The order of a full run: the new system first, before the run installs anything else than Arcana, and
# the sources that it accepts serve the double-click. The scenarios that remove a tool come late, then
# the screen reader, which changes how the programs of the session start, and at the end those that end
# the session of Plasma.
SCENARIOS=(fresh double-click start-light start-dark cancelled keyboard other-tool tools left-open missing-tools install-button software screen-reader gnome xfce)
# The points of the report: title, then the scenarios that stand for it
POINTS=(
    "1. Démarrage par le menu, chaque catégorie, en clair puis en sombre|start-light start-dark"
    "2. Chaque outil : ouvrir, reconnaître sa fenêtre, comparer cadenas et mot de passe, fermer, aucun message|fresh tools"
    "3. Mot de passe annulé : HardDrake, puis KDE Partition Manager|cancelled"
    "4. Vrai clavier : chercher, Entrée, fermer, flèches|keyboard"
    "5. Arcana fermé pendant que HardDrake est ouvert|left-open"
    "6. Mises à jour et sources avec Emporium, fermé puis ouvert|software"
    "7. Outils absents|missing-tools"
    "8. Bouton « Installer » : dnfdragora annulé et accepté, puis Emporium ; l'outil s'ouvre tout seul|fresh install-button"
    "9. Choisir un autre outil : drakclock pour la date, puis retour au choix par défaut|other-tool"
    "10. Lecteur d'écran : ce que dit Orca d'une recherche, de la fenêtre des outils et d'un outil absent|screen-reader"
    "11. GNOME et Xfce : les catégories, l'outil pour la date, les couleurs mesurées en clair et en sombre|gnome xfce"
    "12. Mageia neuve, sans Emporium : outils absents, services allumés, premières ouvertures, mises à jour, sources|fresh"
    "13. Le RPM d'Arcana installé par un double-clic (gurpmi)|double-click"
)

usage() { sed -n '4,/^$/{/^$/!p}' "${BASH_SOURCE[0]}" | sed 's/^# \{0,1\}//'; }

WANTED=()
while [ $# -gt 0 ]; do
    case $1 in
        --vm) VM=${2:?--vm needs a name}; shift 2 ;;
        --snapshot) SNAPSHOT=${2:?--snapshot needs a name}; shift 2 ;;
        --commit) COMMIT=${2:?--commit needs a commit}; shift 2 ;;
        --branch) BRANCH=${2:?--branch needs a name}; shift 2 ;;
        --password-file) PASSWORD_FILE=${2:?--password-file needs a file}; shift 2 ;;
        --user) GUEST_USER=${2:?--user needs a name}; shift 2 ;;
        --tree) GUEST_TREE=${2:?--tree needs a path}; shift 2 ;;
        --out) OUT=${2:?--out needs a directory}; shift 2 ;;
        --keep-running) KEEP=1; shift ;;
        --list) printf '%s\n' "${SCENARIOS[@]}"; exit 0 ;;
        -h | --help) usage; exit 0 ;;
        -*) echo "Unknown option: $1 (see --help)" >&2; exit 2 ;;
        *) WANTED+=("$1"); shift ;;
    esac
done
[ "${#WANTED[@]}" -gt 0 ] || WANTED=("${SCENARIOS[@]}")
# No pipe into "grep -q" in this script: it stops at the first line that it finds, the command before it may
# then end with SIGPIPE, and pipefail makes a failure of it.
is_scenario() {
    local known
    for known in "${SCENARIOS[@]}"; do
        if [ "$known" = "$1" ]; then return 0; fi
    done
    return 1
}
for name in "${WANTED[@]}"; do
    is_scenario "$name" || { echo "Unknown scenario: $name (see --list)" >&2; exit 2; }
done
# is_other_desktop SCENARIO: whether it ends the session of Plasma to open another one
is_other_desktop() { [ "$1" = gnome ] || [ "$1" = xfce ]; }
with_plasma=() without_plasma=()
for name in "${WANTED[@]}"; do
    if is_other_desktop "$name"; then without_plasma+=("$name"); else with_plasma+=("$name"); fi
done
WANTED=("${with_plasma[@]}" "${without_plasma[@]}")
if [ -n "$COMMIT" ] && [ -n "$BRANCH" ]; then
    echo "--commit and --branch: one or the other" >&2
    exit 2
fi
[ -z "$COMMIT" ] || [[ $COMMIT =~ ^[0-9a-f]{7,40}$ ]] || { echo "Not a commit: $COMMIT" >&2; exit 2; }
[ -z "$BRANCH" ] || { [[ $BRANCH =~ ^[A-Za-z0-9._/-]{1,100}$ ]] && [[ $BRANCH != *..* ]]; } || { echo "Not a branch name: $BRANCH" >&2; exit 2; }
[[ $GUEST_USER =~ ^[a-z_][a-z0-9_-]{0,31}$ ]] || { echo "Not a user name: $GUEST_USER" >&2; exit 2; }

# --- Messages, stages and the end ------------------------------------------------------

STAGE="checks"
STAGE_FR="vérifications sur cet ordinateur"
STOP_REASON=
# The reason of a stop in French, for the report, when the owner must act on it
STOP_REASON_FR=
STARTED=0
RUN_DIR=
TMP=$(mktemp -d)
declare -A VERDICT=()
# The search for the password (set by the checks of the password file)
LEAK_GREP=(grep -F)
PASSWORD_SHORT=0
START_TIME=$(date '+%Y-%m-%d %H:%M')

log() {
    printf '%s\n' "$*"
    if [ -n "$RUN_DIR" ]; then printf '%s %s\n' "$(date +%H:%M:%S)" "$*" >> "$RUN_DIR/events.txt"; fi
}
# stage ENGLISH FRENCH: the step under way, for the terminal and for the report
stage() {
    STAGE=$1
    STAGE_FR=$2
    log ""
    log "==> $1"
}
# die REASON [ADVICE...]: stop here; the trap below powers off and writes the report
die() {
    STOP_REASON=$1
    shift
    printf '\nSTOPPED during "%s": %s\n' "$STAGE" "$STOP_REASON" >&2
    local line
    for line in "$@"; do printf '  %s\n' "$line" >&2; done
    if [ -n "$RUN_DIR" ]; then
        printf '%s STOPPED during "%s": %s\n' "$(date +%H:%M:%S)" "$STAGE" "$STOP_REASON" >> "$RUN_DIR/events.txt"
        if [ "$#" -gt 0 ]; then printf '  %s\n' "$@" >> "$RUN_DIR/events.txt"; fi
    fi
    exit 1
}

vm_state() {
    "$VBOXMANAGE" showvminfo "$VM" --machinereadable < /dev/null 2> /dev/null | sed -n 's/^VMState="\(.*\)"$/\1/p'
}

power_off() {
    local state
    [ "$STARTED" = 1 ] || return 0
    if [ "$KEEP" = 1 ]; then
        log "The VM is left running (--keep-running). To stop it: $VBOXMANAGE controlvm \"$VM\" poweroff"
        return 0
    fi
    state=$(vm_state || true)
    case $state in
        running | paused | gurumeditation | starting)
            log "Powering the VM off"
            "$VBOXMANAGE" controlvm "$VM" poweroff < /dev/null > /dev/null 2>&1 || log "VBoxManage controlvm poweroff failed: power the VM off by hand"
            ;;
    esac
}

# --- The guest -------------------------------------------------------------------------

GUEST_ENV=()
# grun OUTPUT SECONDS PROGRAM [ARGUMENT...]: runs PROGRAM in the VM as the
# user; its standard output goes to OUTPUT, its error output to OUTPUT.err.
# Status: the exit code of the program in the guest (0 to 93; 94 for 94 and
# above), 250 when VBoxManage itself failed, 251 when it timed out.
# VBoxManage maps a guest code of 1 to 93 to 33 to 125 (VBoxManageGuestCtrl.cpp).
grun() {
    local output=$1 seconds=$2 rc=0
    shift 2
    "$VBOXMANAGE" guestcontrol "$VM" run --username "$GUEST_USER" --passwordfile "$PASSWORD_FILE" \
        "${GUEST_ENV[@]}" --timeout "$((seconds * 1000))" -- "$@" < /dev/null > "$output" 2> "$output.err" || rc=$?
    if [ "$rc" = 0 ]; then return 0; fi
    if [ "$rc" -ge 33 ] && [ "$rc" -le 125 ]; then return $((rc - 32)); fi
    if [ "$rc" = 126 ]; then return 94; fi
    if [ "$rc" = 20 ]; then return 251; fi
    return 250
}
# guest OUTPUT SECONDS COMMAND [ARGUMENT...]: a command of the helper of the tested commit
guest() {
    local output=$1 seconds=$2
    shift 2
    grun "$output" "$seconds" /bin/bash "$GUEST_TREE/scripts/acceptance/vm-acceptance-guest.sh" "$@"
}
# what went wrong in the last call, for a message
last_error() {
    { tail -n 5 "$1.err"; tail -n 5 "$1"; } 2> /dev/null | tr -s '\n' ' ' | cut -c 1-400
}
# vbox_error OUTPUT: what the last call wrote on its error output, on one line: the error of
# VBoxManage when it is VBoxManage that failed (codes 250 and 251 of grun)
vbox_error() {
    local text
    text=$(head -n 4 "$1.err" 2> /dev/null | LC_ALL=C tr -d '\000-\011\013-\037\177' | tr -s '\n' ' ' | cut -c 1-400)
    text=${text% }
    printf '%s' "${text:-no error output}"
}
# fetch_origin OUTPUT [REF]: git fetch origin [REF] in the VM, up to 3 tries,
# FETCH_PAUSE seconds apart: a network that has just come back may still
# fail once. Each failed try goes to events.txt.
fetch_origin() {
    local output=$1 try code
    shift
    for try in 1 2 3; do
        code=0
        grun "$output" 900 /usr/bin/git -C "$GUEST_TREE" fetch --quiet origin "$@" || code=$?
        [ "$code" != 0 ] || return 0
        log "git fetch origin${*:+ $*}, try $try of 3: code $code, $(raw_call "$output")"
        [ "$try" = 3 ] || sleep "$FETCH_PAUSE"
    done
    return 1
}

# What a command of the VM prints is data. A value (the uid, the home, the
# session, the keyboard, the commit, a count, an answer of the helper) is
# taken only from an output of exactly one line in the expected form, never
# by keeping some characters of the whole output: on the first run of Emporium in its
# VM (18 Dec.), "tr -dc 0-9" on the output of "id -u" gave the uid
# 100010001000.
#
# one_line FILE PATTERN: prints the content of FILE when it is one line (its
# line feed or not), 1 KiB at most, without a NUL byte, that matches the
# extended regular expression PATTERN (anchored by the caller); else status 1
one_line() {
    local file=$1 pattern=$2 size content
    size=$(wc -c < "$file" 2> /dev/null) || return 1
    { [ "$size" -ge 1 ] && [ "$size" -le 1024 ]; } || return 1
    [ "$(LC_ALL=C tr -d '\000' < "$file" | wc -c)" -eq "$size" ] || return 1
    content=$(
        cat "$file"
        printf x
    )
    content=${content%x}
    content=${content%$'\n'}
    [[ $content != *$'\n'* ]] || return 1
    [[ $content =~ $pattern ]] || return 1
    printf '%s\n' "$content"
}
# escaped FILE: the bytes of FILE on one line, for events.txt and the report:
# "..." (N bytes), as in C (\n a line feed, \xHH a byte that is not
# printable ASCII), the first 160 bytes
escaped() {
    local byte out='' char size
    size=$(wc -c < "$1" 2> /dev/null) || size=0
    for byte in $(od -An -v -tx1 -N 160 "$1" 2> /dev/null); do
        case $byte in
            0a) out+='\n' ;;
            0d) out+='\r' ;;
            09) out+='\t' ;;
            5c) out+="\\\\" ;;
            22) out+='\"' ;;
            2[0-9a-f] | [3-6][0-9a-f] | 7[0-9a-e])
                printf -v char '%b' "\\x$byte"
                out+=$char
                ;;
            *) out+="\\x$byte" ;;
        esac
    done
    [ "$size" -le 160 ] || out+='...'
    printf '"%s" (%s bytes)' "$out" "$size"
}
# raw_call OUTPUT: what the last call printed, escaped: its output, and its
# error output when there is one
raw_call() {
    printf 'output %s' "$(escaped "$1")"
    if [ -s "$1.err" ]; then printf ', error output %s' "$(escaped "$1.err")"; fi
}

# log_lines PREFIX FILE...: each line of the files (text of the VM) in
# events.txt and the terminal, 10 lines a file and 300 characters a line at
# most, without the control characters
log_lines() {
    local prefix=$1 file line
    shift
    for file in "$@"; do
        [ -s "$file" ] || continue
        while IFS= read -r line; do
            log "$prefix$(printf '%s' "${line:0:300}" | LC_ALL=C tr -d '\000-\037\177')"
        done < <(head -n 10 "$file")
    done
}

# --- The screen of the VM ------------------------------------------------------------------

# On the first full run of Emporium (18 Dec.) Plasma locked the screen 5 minutes after
# the restore (no key and no mouse: the scenarios type nothing) and turned it
# off 60 s later: 34 pictures of 39 showed the lock screen or a black screen,
# and a password typed by keyboardputfile went into the lock screen.
GUEST_SESSION=
LOCKED=
# read_locked_hint: LockedHint of the session (logind; the screen locker of
# Plasma sets it when it locks, logind.cpp of kscreenlocker 6.5.5) into
# LOCKED, "yes" or "no"; status 1 when it is not one line yes or no after 3
# tries, 2 s apart (each failed try goes to events.txt)
read_locked_hint() {
    local try
    LOCKED=
    for try in 1 2 3; do
        [ "$try" = 1 ] || sleep "$LOCK_PAUSE"
        if grun "$TMP/locked" 20 /usr/bin/loginctl show-session "$GUEST_SESSION" --property=LockedHint --value; then
            LOCKED=$(one_line "$TMP/locked" '^(yes|no)$') || LOCKED=
            [ -z "$LOCKED" ] || return 0
        fi
        log "  LockedHint of session $GUEST_SESSION not read (try $try of 3): $(raw_call "$TMP/locked")"
    done
    return 1
}
# stop_locked WHEN WHEN_FR REASON REASON_FR: the stop of a run whose screen
# is locked, or whose lock cannot be read. The scenario under way is KO,
# with the reason in French; the trap powers the VM off and writes the report.
stop_locked() {
    local when=$1 when_fr=$2 reason=$3 reason_fr=$4
    STOP_REASON_FR="$reason_fr : le passage est arrêté $when_fr. Aucun mot de passe n'est tapé quand l'écran est verrouillé : il irait dans l'écran de verrouillage. Les scénarios qui suivent ne sont pas joués."
    if [ -n "${SCENARIO:-}" ] && [ -n "${SDIR:-}" ] && [ -d "$SDIR" ]; then
        VERDICT[$SCENARIO]=KO
        printf '%s : passage arrêté %s\n' "$reason_fr" "$when_fr" >> "$SDIR/reasons.txt"
    fi
    die "$reason: the run stops $when; no password is typed while the screen is locked (it would go into the lock screen)" \
        "The screen is kept on and unlocked at the start of the run (stage \"Keeping the screen of the VM on and unlocked\"):" \
        "something locked it since. Look at the VM, then run this again; give the archive of this run to a session."
}
# guard_unlocked WHEN WHEN_FR: stops the run unless LockedHint says "no"
guard_unlocked() {
    local when=$1 when_fr=$2
    if ! read_locked_hint; then
        stop_locked "$when" "$when_fr" "the lock state of the screen of the VM (LockedHint of session $GUEST_SESSION) could not be read" \
            "L'état de verrouillage de l'écran de la VM n'a pas pu être lu"
    fi
    if [ "$LOCKED" != no ]; then
        stop_locked "$when" "$when_fr" "the screen of the VM is locked (LockedHint=yes, session $GUEST_SESSION)" "L'écran de la VM est verrouillé"
    fi
}
# die_screen REASON: the screen of the VM could not be kept on and unlocked
die_screen() {
    STOP_REASON_FR="L'écran de la VM n'a pas pu être tenu allumé et déverrouillé (raison ci-dessus, en anglais) : sans cela, Plasma verrouille l'écran 5 minutes après la dernière touche et un passage complet ne vaut rien."
    die "$1" \
        "Without it, Plasma locks the screen of the VM 5 minutes after the last key, and a full run is worth nothing." \
        "In the VM, by hand: System Settings, Screen Locking: lock automatically off; Power Management: no dimming, screen never turned off; then take the snapshot again."
}
# screen_setting FILE KEY GROUP...: KEY=false in GROUP of FILE, in ~/.config
# of the user. Two groups are a group inside a group: kwriteconfig6 opens
# each --group inside the one before (kwriteconfig.cpp of KConfig 6.22,
# "use repeatedly for nested groups"). Then read back: kwriteconfig6 does
# not check that its file was written (it ignores what sync() returns).
screen_setting() {
    local file=$1 key=$2 code=0 label groups=() group
    shift 2
    label=$(printf '[%s]' "$@")
    for group in "$@"; do groups+=(--group "$group"); done
    grun "$TMP/kwrite" 20 /usr/bin/kwriteconfig6 --file "$file" "${groups[@]}" --key "$key" --type bool false || code=$?
    [ "$code" = 0 ] || die_screen "kwriteconfig6 could not write $key=false in $label of $file in the VM: code $code, $(raw_call "$TMP/kwrite")"
    grun "$TMP/kread" 20 /usr/bin/kreadconfig6 --file "$file" "${groups[@]}" --key "$key" || code=$?
    one_line "$TMP/kread" '^false$' > /dev/null \
        || die_screen "$key in $label of $file is not false after kwriteconfig6: kreadconfig6 code $code, $(raw_call "$TMP/kread")"
}
# screen_call OUTPUT SERVICE OBJECT INTERFACE METHOD: a method without
# arguments on the session bus of the user; stops the run when it fails
screen_call() {
    local output=$1 code=0
    shift
    grun "$output" 30 /usr/bin/busctl --user call "$@" || code=$?
    [ "$code" = 0 ] || die_screen "busctl --user call $* failed in the VM: code $code, $(raw_call "$output")"
}

# --- The session -----------------------------------------------------------------------------

# logind OUTPUT VERB NAME PROPERTY: one property of a user or of a session, its value alone.
# Status 1 when the call fails, with the reason at the end of SEEN_SESSION.
logind() {
    local output=$1 verb=$2 name=$3 property=$4 code=0
    grun "$output" 20 /usr/bin/loginctl "$verb" "$name" "--property=$property" --value || code=$?
    [ "$code" != 0 ] || return 0
    case $code in
        250 | 251) SEEN_SESSION="${SEEN_SESSION:+$SEEN_SESSION, then }no answer of the VM ($(vbox_error "$output"))" ;;
        *) SEEN_SESSION="${SEEN_SESSION:+$SEEN_SESSION, then }loginctl $verb --property=$property: code $code, $(raw_call "$output")" ;;
    esac
    return 1
}

# read_session: the graphical session of the user, as logind knows it, into SESSION_ID,
# SESSION_TYPE and SESSION_DESKTOP; status 1 when there is none yet or when it is not active.
# SEEN_SESSION: the answers, for a message. When a call fails, it says who failed: the VM, which
# gave no answer (with the error of VBoxManage), or loginctl in the VM
read_session() {
    local active
    SESSION_ID='' SESSION_TYPE='' SESSION_DESKTOP=''
    SEEN_SESSION=
    logind "$TMP/display" show-user "$GUEST_USER" Display || return 1
    SEEN_SESSION="Display $(escaped "$TMP/display")"
    SESSION_ID=$(one_line "$TMP/display" '^[A-Za-z0-9]{1,32}$') || return 1
    # One property a call, each its value alone on one line
    logind "$TMP/type" show-session "$SESSION_ID" Type || return 1
    logind "$TMP/active" show-session "$SESSION_ID" Active || return 1
    logind "$TMP/desktop" show-session "$SESSION_ID" Desktop || return 1
    SEEN_SESSION="$SEEN_SESSION, Type $(escaped "$TMP/type"), Active $(escaped "$TMP/active"), Desktop $(escaped "$TMP/desktop")"
    SESSION_TYPE=$(one_line "$TMP/type" '^(wayland|x11)$') || return 1
    active=$(one_line "$TMP/active" '^[a-z]{1,10}$') || return 1
    # Empty when the login screen does not say it
    SESSION_DESKTOP=$(one_line "$TMP/desktop" '^[A-Za-z0-9:_-]{1,60}$') || SESSION_DESKTOP=
    [ "$active" = yes ]
}
# wait_for_desktop NAME: waits for the session of another desktop (gnome, xfce), which
# "prepare" asked for. Status 1 when it does not come: only this scenario is lost.
wait_for_desktop() {
    local name=$1 started=$SECONDS
    until read_session && [[ ${SESSION_DESKTOP,,} == *"$name"* ]]; do
        if [ $((SECONDS - started)) -ge "$BOOT_TIMEOUT" ]; then
            log "  no session of $name after $BOOT_TIMEOUT s; last answers: $SEEN_SESSION"
            return 1
        fi
        sleep "$NETWORK_POLL"
    done
    GUEST_SESSION=$SESSION_ID
    log "session $SESSION_ID: Desktop=$SESSION_DESKTOP Type=$SESSION_TYPE, after $((SECONDS - started)) s"
}

# vm_answers: whether guestcontrol still runs a command in the VM. VM_ERROR: what VBoxManage said
# when it does not.
VM_ERROR=
vm_answers() {
    VM_ERROR=
    grun "$TMP/alive" 20 /bin/true && return 0
    VM_ERROR=$(vbox_error "$TMP/alive")
    return 1
}
# The scenarios that were not played, in the report, when the run stops for a reason that they share
NOT_PLAYED_FR=
# stop_silent: the VM gives no answer any more after the change of session of SCENARIO. Nothing
# tells whether the session came: the scenario is KO, and none of the next ones can be played.
stop_silent() {
    local name after=0 left=()
    for name in "${WANTED[@]}"; do
        [ "$after" = 0 ] || left+=("$name")
        [ "$name" != "$SCENARIO" ] || after=1
    done
    VERDICT[$SCENARIO]=KO
    printf '%s\n' "la VM ne répond plus depuis le changement de session (dernière erreur de VBoxManage : $VM_ERROR) : la capture dit si la session de $SCENARIO s'est ouverte, rien d'autre n'a pu être vérifié" >> "$SDIR/reasons.txt"
    NOT_PLAYED_FR="Non joué : la VM ne répondait plus après le changement de session du scénario $SCENARIO."
    STOP_REASON_FR="La VM ne répond plus depuis le changement de session du scénario $SCENARIO : ses additions invité ne lancent plus aucune commande (dernière erreur de VBoxManage : $VM_ERROR)."
    if [ "${#left[@]}" -gt 0 ]; then
        STOP_REASON_FR="$STOP_REASON_FR Les scénarios qui suivent n'ont pas été joués pour cette raison : ${left[*]}."
    fi
    die "the VM gives no answer any more since the change of session of $SCENARIO ($VM_ERROR)${left[*]:+; not played for that reason: ${left[*]}}" \
        "In the VM, as root: systemctl status vboxguest.service, and journalctl -b -u arcana-vm-acceptance-session.service." \
        "Give the archive of this run to a session."
}

# --- The scenarios ---------------------------------------------------------------------------

# The log of a scenario is written by scenarios.py in the VM: it is data, not orders. Only these
# lines are read, with fixed verbs and checked arguments; nothing of them is run.
#   SHOT: <name>                 a picture of the whole screen
#   PASSWORD: type|cancel        the password window is there: type the password, or press Escape
#   KEYS: <name> <name>...       real keys, by name (table SCANCODES)
#   TYPE: <letters>              real letter keys, a to z, for the layout of the VM
#   WINDOWS: <min>-<max>         the password windows that were expected
#   JUDGE: <text>                a point a person judges on a picture
#   INFO: <text>                 a fact for the report
#   TOOL: <9 fields, " | " between them>
#                                one line of the table of the tools: entry, tool, expected
#                                class, class seen, title, exit status, message of Arcana, verdict
#   RESULT: <text>               the verdict of the scenario itself, read whatever its length
#                                (its first 1000 characters)
# Every request (SHOT, PASSWORD, KEYS, TYPE) is answered with one word in the file
# build/vm-acceptance/ack/<number> of the tree, that the scenario waits for.
PROTOCOL_LINE='^vm: (SHOT|PASSWORD|KEYS|TYPE|WINDOWS|JUDGE|INFO|TOOL): (.{1,2000})$'
MAX_REQUESTS=300

# note TEXT: a remark for the report (in French) and the terminal. "KO: ..." makes the scenario KO.
note() {
    printf '%s\n' "$*" >> "$SDIR/notes.txt"
    log "  $*"
}
screenshot() {
    SHOTS=$((SHOTS + 1))
    local file
    file=$SDIR/$(printf '%02d' "$SHOTS")-$1.png
    if "$VBOXMANAGE" controlvm "$VM" screenshotpng "$file" < /dev/null > "$TMP/shot" 2>&1; then
        log "  picture: $(basename "$file")"
    else
        note "KO : la capture $1 n'a pas pu être prise : $(last_error "$TMP/shot")"
    fi
}
ack() {
    guest "$TMP/ack" 30 ack "$SCENARIO" "$1" "$2" || note "KO : la réponse $1 ($2) n'a pas pu être écrite dans la VM : $(last_error "$TMP/ack")"
}
# state_of OUTPUT: reads the first line of an answer of "poll" of the helper,
# "STATE <running|ended|gone> <code|-> <windows>", into RUN_STATE, RUN_CODE
# and BEGUN; status 1, and nothing changed, when it is not such a line
STATE_LINE='^STATE (running|ended|gone) (-|[0-9]{1,8}) (0|[1-9][0-9]{0,5})$'
state_of() {
    local first
    first=$(head -n 1 "$1" 2> /dev/null | head -c 100) || return 1
    [[ $first =~ $STATE_LINE ]] || return 1
    RUN_STATE=${BASH_REMATCH[1]}
    RUN_CODE=${BASH_REMATCH[2]}
    BEGUN=${BASH_REMATCH[3]}
}
# Reads the state of the scenario without its log: the number of password
# windows (BEGUN) and whether the scenario still runs (RUN_STATE)
poll_state() {
    if guest "$TMP/state" 60 poll "$SCENARIO" 999999999999; then
        state_of "$TMP/state" || log "  poll: not a state line: $(escaped "$TMP/state")"
    fi
}
# type_password: the password of the file, typed in the window SEEN
type_password() {
    # Never into the lock screen: stops the run when the screen is locked
    guard_unlocked "before the password of window $SEEN of $SCENARIO" "avant de taper le mot de passe (fenêtre $SEEN de $SCENARIO)"
    if "$VBOXMANAGE" controlvm "$VM" keyboardputfile "$PASSWORD_FILE" < /dev/null > "$TMP/type" 2>&1; then
        if [ "$PASSWORD_ENTER" = 1 ]; then
            "$VBOXMANAGE" controlvm "$VM" keyboardputscancode 1c 9c < /dev/null > /dev/null 2>&1 || note "KO : la touche Entrée n'a pas pu être envoyée"
        fi
        TYPED=$((TYPED + 1))
        log "  password typed in window $SEEN"
    else
        note "KO : le mot de passe n'a pas pu être tapé : $(last_error "$TMP/type")"
    fi
    HANDLED=$((HANDLED + 1))
}
password() {
    local verb=$1 waited=0
    if [ "$SEEN" -le "$HANDLED" ]; then
        poll_state
        while [ "${BEGUN:-0}" -le "$SEEN" ]; do
            if [ "$waited" -ge "$WINDOW_WAIT" ] || [ "$RUN_STATE" != running ]; then
                note "KO : aucune fenêtre de mot de passe en $waited s, alors que le scénario en a vu une (demande : $verb, scénario : $RUN_STATE)"
                ack "$REQUESTS" none
                return
            fi
            sleep "$POLL"
            waited=$((waited + 1))
            poll_state
        done
        SEEN=$((SEEN + 1))
        # The window exists (polkitd asked the agent): a moment for it to be drawn
        sleep "$WINDOW_PAUSE"
        screenshot "password-$SEEN"
    fi
    case $verb in
        type)
            type_password
            ack "$REQUESTS" typed
            ;;
        cancel)
            scancodes 01 81 || note "KO : la touche Échap n'a pas pu être envoyée"
            CANCELLED=$((CANCELLED + 1))
            HANDLED=$((HANDLED + 1))
            log "  Escape pressed in window $SEEN"
            ack "$REQUESTS" cancelled
            ;;
    esac
}

# --- Real keys ---------------------------------------------------------------------------

# "keyboardputscancode" gives the VM the place of a key, as the keyboard does: what it types
# depends on the layout of the VM. "keyboardputstring" would type for a US keyboard.
declare -A SCANCODES=(
    [Escape]="01 81" [Tab]="0f 8f" [Return]="1c 9c"
    [Up]="e0 48 e0 c8" [Down]="e0 50 e0 d0" [Left]="e0 4b e0 cb" [Right]="e0 4d e0 cd"
    [AltF4]="38 3e be b8" [Space]="39 b9"
    # Ctrl+F, the search of rpmdrake: F is at the same place on a French keyboard.
    [CtrlF]="1d 21 a1 9d"
    # The two keys of a context menu: Shift+F10, and the Menu key.
    [ShiftF10]="2a 44 c4 aa" [Menu]="e0 5d e0 dd"
)
# The place of each letter on a US keyboard, then what moves on a French one
declare -A LETTERS=(
    [q]=10 [w]=11 [e]=12 [r]=13 [t]=14 [y]=15 [u]=16 [i]=17 [o]=18 [p]=19
    [a]=1e [s]=1f [d]=20 [f]=21 [g]=22 [h]=23 [j]=24 [k]=25 [l]=26
    [z]=2c [x]=2d [c]=2e [v]=2f [b]=30 [n]=31 [m]=32
)
french_letters() { LETTERS[a]=10 LETTERS[z]=11 LETTERS[q]=1e LETTERS[w]=2c LETTERS[m]=27; }
scancodes() { "$VBOXMANAGE" controlvm "$VM" keyboardputscancode "$@" < /dev/null > "$TMP/keys" 2>&1; }
# press_keys NAME...: status 1 when a name is unknown or VBoxManage fails
press_keys() {
    local key codes
    for key in "$@"; do
        [ -n "${SCANCODES[$key]:-}" ] || return 1
        read -r -a codes <<< "${SCANCODES[$key]}"
        scancodes "${codes[@]}" || return 1
        # Plasma and the window have the time to follow
        sleep "$KEY_PAUSE"
    done
}
type_letters() {
    local text=$1 place i
    for ((i = 0; i < ${#text}; i++)); do
        place=${LETTERS[${text:i:1}]}
        scancodes "$place" "$(printf '%02x' $((16#$place + 16#80)))" || return 1
        sleep "$KEY_PAUSE"
    done
}
keyboard() {
    local verb=$1 argument=$2 names=()
    case $verb in
        KEYS)
            read -r -a names <<< "$argument"
            if press_keys "${names[@]}"; then
                log "  keys: $argument"
                ack "$REQUESTS" ok
                return
            fi
            ;;
        TYPE)
            if ! [[ $argument =~ ^[a-z]{1,20}$ ]]; then
                :
            elif [ "$KEYBOARD" = other ]; then
                note "KO : le clavier de la VM n'est ni français ni américain : les lettres « $argument » ne peuvent pas être tapées"
                ack "$REQUESTS" none
                return
            elif type_letters "$argument"; then
                log "  letters: $argument"
                ack "$REQUESTS" ok
                return
            fi
            ;;
    esac
    note "KO : des touches n'ont pas pu être envoyées ($verb $argument) : $(last_error "$TMP/keys")"
    ack "$REQUESTS" none
}

handle_line() {
    local line=${1%$'\r'} verb argument
    # The verdict of the scenario, whatever the length of its line. Only its start is kept,
    # without the control characters (text of the VM).
    if [[ ${line:0:12} == "vm: RESULT: " ]]; then
        RESULT_LINE=$(printf '%s' "${line:12:1000}" | LC_ALL=C tr -d '\000-\037\177')
        return 0
    fi
    [[ $line =~ $PROTOCOL_LINE ]] || return 0
    verb=${BASH_REMATCH[1]}
    argument=${BASH_REMATCH[2]}
    case $verb in
        SHOT | PASSWORD | KEYS | TYPE)
            REQUESTS=$((REQUESTS + 1))
            if [ "$REQUESTS" -gt "$MAX_REQUESTS" ]; then
                [ "$REQUESTS" != $((MAX_REQUESTS + 1)) ] || note "KO : plus de $MAX_REQUESTS demandes : les suivantes restent sans réponse"
                return 0
            fi
            ;;
    esac
    case $verb in
        SHOT)
            if [[ $argument =~ ^[a-z0-9-]{1,40}$ ]]; then
                sleep "$SHOT_PAUSE"
                screenshot "$argument"
                ack "$REQUESTS" ok
            else
                note "KO : une capture a été demandée avec un nom refusé"
                ack "$REQUESTS" none
            fi
            ;;
        PASSWORD)
            case $argument in
                type | cancel) password "$argument" ;;
                *) note "KO : PASSWORD avec un mot inconnu"; ack "$REQUESTS" none ;;
            esac
            ;;
        KEYS | TYPE) keyboard "$verb" "$argument" ;;
        WINDOWS)
            if [[ $argument =~ ^([0-9]{1,2})-([0-9]{1,2})$ ]]; then
                WINDOWS_MIN=${BASH_REMATCH[1]}
                WINDOWS_MAX=${BASH_REMATCH[2]}
            fi
            ;;
        JUDGE | INFO | TOOL)
            # Text of the VM: its control characters dropped, the terminal shows it
            argument=$(printf '%s' "${argument:0:1500}" | LC_ALL=C tr -d '\000-\037\177')
            [ "$(wc -l < "$SDIR/${verb,,}.txt")" -ge 60 ] || printf '%s\n' "$argument" >> "$SDIR/${verb,,}.txt"
            log "  ${verb,,}: ${argument:0:300}"
            ;;
    esac
}

# A password window that the scenario did not ask for, open for
# UNEXPECTED_WAIT seconds, or still open when the scenario ended: a picture, then
# Escape, so that it does not take the keys of the next scenario
close_unasked() {
    SEEN=$((SEEN + 1))
    HANDLED=$((HANDLED + 1))
    CANCELLED=$((CANCELLED + 1))
    screenshot "password-unasked-$SEEN"
    "$VBOXMANAGE" controlvm "$VM" keyboardputscancode 01 81 < /dev/null > /dev/null 2>&1 || true
    note "KO : $1 : fermée avec Échap"
}

play_scenario() {
    local number=$1 offset=0 processed=0 total started failures=0 line lines unasked_since=0 poll_error
    SDIR=$RUN_DIR/$(printf '%02d' "$number")-$SCENARIO
    mkdir -p "$SDIR"
    : > "$SDIR/notes.txt"
    : > "$SDIR/judge.txt"
    : > "$SDIR/info.txt"
    : > "$SDIR/tool.txt"
    : > "$SDIR/scenario.log"
    SHOTS=0 REQUESTS=0 SEEN=0 HANDLED=0 TYPED=0 CANCELLED=0 BEGUN=0
    WINDOWS_MIN='' WINDOWS_MAX='' RESULT_LINE='' RUN_STATE=running RUN_CODE=-
    stage "Scenario $SCENARIO ($number of ${#WANTED[@]})" "Scénario $SCENARIO"
    # The session of another desktop is a new one
    is_other_desktop "$SCENARIO" || guard_unlocked "before the scenario $SCENARIO" "avant le scénario $SCENARIO"
    if ! guest "$SDIR/prepare.txt" 1800 prepare "$SCENARIO"; then
        note "KO : la préparation a échoué : $(last_error "$SDIR/prepare.txt")"
        VERDICT[$SCENARIO]=KO
        return
    fi
    sed 's/^/  /' "$SDIR/prepare.txt"
    if is_other_desktop "$SCENARIO" && ! wait_for_desktop "$SCENARIO"; then
        screenshot no-session
        # Two different failures: the VM is silent, or it answers and the session is not there
        vm_answers || stop_silent
        note "KO : la session de $SCENARIO ne s'est pas ouverte en $BOOT_TIMEOUT s, alors que la VM répond toujours ; dernières réponses : $SEEN_SESSION"
        VERDICT[$SCENARIO]=KO
        return
    fi
    if ! guest "$SDIR/start.txt" 120 start "$SCENARIO"; then
        note "KO : le scénario n'a pas pu démarrer : $(last_error "$SDIR/start.txt")"
        guest "$TMP/stop" 60 stop "$SCENARIO" || true
        VERDICT[$SCENARIO]=KO
        return
    fi
    sed 's/^/  /' "$SDIR/start.txt"
    started=$SECONDS
    while :; do
        poll_error=
        if ! guest "$TMP/poll" 60 poll "$SCENARIO" "$offset"; then
            poll_error=$(last_error "$TMP/poll")
        elif ! state_of "$TMP/poll"; then
            # Not even the log is taken: the first line says where it starts
            poll_error="the answer does not start with a state line: $(head -c 100 "$TMP/poll" > "$TMP/poll-head"; escaped "$TMP/poll-head")"
            log "  poll: $poll_error"
        fi
        if [ -z "$poll_error" ]; then
            failures=0
            tail -n +2 "$TMP/poll" >> "$SDIR/scenario.log"
            offset=$(wc -c < "$SDIR/scenario.log")
            # Complete lines only: the last one may still be written
            total=$(wc -l < "$SDIR/scenario.log")
            if [ "$total" -gt "$processed" ]; then
                mapfile -t lines < <(sed -n "$((processed + 1)),${total}p" "$SDIR/scenario.log")
                processed=$total
                for line in "${lines[@]}"; do
                    handle_line "$line"
                done
            fi
        else
            failures=$((failures + 1))
            [ "$failures" -lt 5 ] || { note "KO : le journal n'a pas pu être lu 5 fois de suite : $poll_error"; break; }
        fi
        [ "$RUN_STATE" = running ] || break
        if [ "${BEGUN:-0}" -gt "$SEEN" ]; then
            [ "$unasked_since" -gt 0 ] || unasked_since=$SECONDS
            if [ $((SECONDS - unasked_since)) -ge "$UNEXPECTED_WAIT" ]; then
                close_unasked "une fenêtre de mot de passe que le scénario n'attendait pas, ouverte depuis $UNEXPECTED_WAIT s"
                unasked_since=0
            fi
        else
            unasked_since=0
        fi
        if [ $((SECONDS - started)) -ge "$SCENARIO_TIMEOUT" ]; then
            note "KO : le scénario n'est pas fini après $SCENARIO_TIMEOUT s"
            break
        fi
        if [ "$offset" -gt $((64 * 1024 * 1024)) ]; then
            note "KO : le journal dépasse 64 Mio : arrêt"
            break
        fi
        sleep "$POLL"
    done
    log "  scenario: $RUN_STATE (exit code $RUN_CODE) after $((SECONDS - started)) s"
    while [ "$HANDLED" -lt "$SEEN" ] || [ "${BEGUN:-0}" -gt "$SEEN" ]; do
        if [ "$HANDLED" -lt "$SEEN" ]; then
            # Seen already: close_unasked counts it again
            SEEN=$((SEEN - 1))
        fi
        close_unasked "une fenêtre de mot de passe encore ouverte à la fin du scénario"
    done
    guest "$TMP/stop" 60 stop "$SCENARIO" || true
    guest "$SDIR/after.txt" 300 after "$SCENARIO" || note "KO : les vérifications d'après le scénario ont échoué : $(last_error "$SDIR/after.txt")"
    judge
}

# The verdict of one scenario: OK, KO, or JUGER (the checks pass and a
# picture is to be judged by a person)
# The crashes already given to a scenario ("time pid"), the scenarios played
# in order, and the start and the end of each one (its start and
# the end of its checks, clock of the VM, the line WINDOW of after.txt)
declare -A CRASH_SEEN=()
declare -A SCENARIO_START=()
declare -A SCENARIO_END=()
PLAYED=()
# attribute_crashes FILE CURRENT: the lines "CRASH <time> <pid> <signal>
# <program>" of FILE (the helper, crash_list) not seen yet, each one written
# to crashes.txt of the scenario that ran at the time of the crash. A crash
# written in the journal after the checks of its own scenario is found by the next ones and goes back to its
# scenario, which becomes KO. Before the first scenario, or between two
# (a starting state): in events.txt only. CURRENT ("" at the end): the
# scenario that gets the crashes when its window is not known.
attribute_crashes() {
    local file=$1 current=$2 line time pid signal program owner name dir when
    while IFS= read -r line; do
        [[ $line =~ ^CRASH\ ([0-9]{1,12})\ ([0-9]{1,10})\ ([A-Z0-9-]{1,12})\ (.{1,300})$ ]] || continue
        time=${BASH_REMATCH[1]} pid=${BASH_REMATCH[2]} signal=${BASH_REMATCH[3]}
        program=$(printf '%s' "${BASH_REMATCH[4]}" | LC_ALL=C tr -d '\000-\037\177')
        [ -z "${CRASH_SEEN["$time $pid"]:-}" ] || continue
        CRASH_SEEN["$time $pid"]=1
        when=$(date -d "@$time" '+%H:%M:%S' 2> /dev/null || echo "$time")
        owner=
        if [ -n "$current" ] && [ -z "${SCENARIO_START[$current]:-}" ]; then
            owner=$current
        else
            for name in "${PLAYED[@]}"; do
                if [ -n "${SCENARIO_START[$name]:-}" ] && [ "${SCENARIO_START[$name]}" -le "$time" ] && [ "$time" -le "${SCENARIO_END[$name]}" ]; then
                    owner=$name
                fi
            done
        fi
        if [ -z "$owner" ]; then
            log "  crash outside the scenarios (before the first one, or in a starting state), not counted: $program (pid $pid, $signal) at $when"
            continue
        fi
        dir=$(scenario_dir "$owner")
        [ -n "$dir" ] || continue
        printf '%s à %s (pid %s, %s)\n' "$program" "$when" "$pid" "$signal" >> "$dir/crashes.txt"
        log "  crash of $program (pid $pid, $signal) at $when: scenario $owner"
        if [ "$owner" != "$current" ]; then
            # Its verdict is already given: it becomes KO, with the reason
            printf 'plantage pendant le scénario, trouvé après ses vérifications (heure du plantage) : %s à %s (pid %s, %s)\n' \
                "$program" "$when" "$pid" "$signal" >> "$dir/reasons.txt"
            VERDICT[$owner]=KO
            log "  (found after the checks of $owner: $owner is now KO)"
        fi
    done < <(grep -a -E '^CRASH ' "$file" 2> /dev/null | head -n 200)
}

judge() {
    local reasons=() validated failed window
    case $RUN_STATE in
        ended) [ "$RUN_CODE" = 0 ] || reasons+=("le scénario s'est terminé avec le code $RUN_CODE") ;;
        running) reasons+=("le scénario tournait encore à la fin du temps donné") ;;
        *) reasons+=("le scénario s'est arrêté sans code de sortie") ;;
    esac
    if [[ $RESULT_LINE != PASS* ]]; then
        reasons+=("${RESULT_LINE:-aucun verdict du scénario}")
    fi
    if grep -q '^KO' "$SDIR/notes.txt"; then
        reasons+=("l'outil a noté un problème (voir les notes)")
    fi
    if [ -n "$WINDOWS_MIN" ]; then
        if [ "$BEGUN" -lt "$WINDOWS_MIN" ] || [ "$BEGUN" -gt "$WINDOWS_MAX" ]; then
            reasons+=("$BEGUN fenêtre(s) de mot de passe, attendu de $WINDOWS_MIN à $WINDOWS_MAX")
        fi
    fi
    validated=$(grep -c 'successfully authenticated' "$SDIR/after.txt" 2> /dev/null || true)
    failed=$(grep -c 'FAILED to authenticate' "$SDIR/after.txt" 2> /dev/null || true)
    # The crashes, each one given to the scenario that ran at the time of the crash
    window=$(grep -a -E -x 'WINDOW [0-9]{1,12} [0-9]{1,12}' "$SDIR/after.txt" 2> /dev/null | head -n 2 || true)
    if [[ $window =~ ^WINDOW\ ([0-9]+)\ ([0-9]+)$ ]]; then
        SCENARIO_START[$SCENARIO]=${BASH_REMATCH[1]}
        SCENARIO_END[$SCENARIO]=${BASH_REMATCH[2]}
    else
        log "  after.txt has not one line WINDOW: the new crashes are given to $SCENARIO"
    fi
    PLAYED+=("$SCENARIO")
    attribute_crashes "$SDIR/after.txt" "$SCENARIO"
    if [ -s "$SDIR/crashes.txt" ]; then
        reasons+=("plantage pendant le scénario (heure du plantage) : $(head -n 3 "$SDIR/crashes.txt" | tr '\n' ';' | sed 's/;$//; s/;/ ; /g')")
    fi
    {
        echo "windows=$BEGUN"
        echo "validated=${validated:-0}"
        echo "failed=${failed:-0}"
        echo "typed=$TYPED"
        echo "cancelled=$CANCELLED"
        echo "expected=${WINDOWS_MIN:+$WINDOWS_MIN-$WINDOWS_MAX}"
    } > "$SDIR/windows.txt"
    if [ "${#reasons[@]}" -gt 0 ]; then
        VERDICT[$SCENARIO]=KO
        printf '%s\n' "${reasons[@]}" > "$SDIR/reasons.txt"
    elif [ -s "$SDIR/judge.txt" ]; then
        VERDICT[$SCENARIO]=JUGER
    else
        VERDICT[$SCENARIO]=OK
    fi
    log "  verdict: ${VERDICT[$SCENARIO]}${reasons[0]:+ (${reasons[0]})}"
}

# --- Report and archive (finish_report, called by the trap) ----------------------------------

# kv FILE KEY: the value of a line KEY=value
kv() { sed -n "s/^$2=//p" "$1" | head -n 1; }
escape() { sed -e 's/&/\&amp;/g' -e 's/</\&lt;/g' -e 's/>/\&gt;/g' -e 's/"/\&quot;/g'; }
verdict_label() {
    case ${1:-} in
        OK) echo "OK" ;;
        KO) echo "KO" ;;
        JUGER) echo "à juger sur la capture" ;;
        *) echo "non joué" ;;
    esac
}
verdict_class() {
    case ${1:-} in OK) echo ok ;; KO) echo ko ;; JUGER) echo judge ;; *) echo none ;; esac
}
# The verdict of a point: KO wins, then "not run", then "to judge"
point_verdict() {
    local scenario worst=OK missing=0
    for scenario in "$@"; do
        case ${VERDICT[$scenario]:-} in
            KO) worst=KO ;;
            JUGER) [ "$worst" = KO ] || worst=JUGER ;;
            OK) ;;
            *) missing=1 ;;
        esac
    done
    if [ "$worst" != KO ] && [ "$missing" = 1 ]; then worst=NONE; fi
    echo "$worst"
}
scenario_dir() {
    local dir
    for dir in "$RUN_DIR"/[0-9][0-9]-"$1"; do
        if [ -d "$dir" ]; then echo "$dir"; return; fi
    done
}
# The end of the log, for the report: 15 lines at most
log_excerpt() {
    [ -f "$1" ] || return 0
    grep -a '^vm: ' "$1" | tail -n 15
}

# list FILE: its lines as an HTML list
list() {
    echo '<ul>'
    escape < "$1" | sed 's/^/<li>/; s/$/<\/li>/'
    echo '</ul>'
}
# tools_table FILE: the lines TOOL of a scenario
tools_table() {
    local line cell
    echo '<table><tr><th>Entrée</th><th>Outil</th><th>Fenêtre attendue</th><th>Fenêtre vue</th><th>Titre</th><th>Mot de passe</th><th>Code de sortie</th><th>Message dans Arcana</th><th>Verdict</th></tr>'
    while IFS= read -r line; do
        printf '<tr>'
        while IFS= read -r cell; do
            case $cell in
                OK) printf '<td class="ok">OK</td>' ;;
                KO*) printf '<td class="ko">%s</td>' "$(escape <<< "$cell")" ;;
                'à compléter'*) printf '<td class="judge">%s</td>' "$(escape <<< "$cell")" ;;
                *) printf '<td>%s</td>' "$(escape <<< "$cell")" ;;
            esac
        done < <(sed 's/ | /\n/g' <<< "$line")
        echo '</tr>'
    done < "$1"
    echo '</table>'
}

# embed PICTURE: an <img> that holds the picture. With ImageMagick, a JPEG
# 1600 pixels wide at most (a picture of the whole screen in PNG is about
# ten times larger); without it, the PNG as it is. The PNG files stay next
# to the report.
IMAGEMAGICK=()
if command -v magick > /dev/null; then
    IMAGEMAGICK=(magick)
elif command -v convert > /dev/null; then
    IMAGEMAGICK=(convert)
fi
embed() {
    local picture=$1 name
    name=$(basename "$picture" .png)
    if [ "${#IMAGEMAGICK[@]}" -gt 0 ] && "${IMAGEMAGICK[@]}" "$picture" -resize '1600x>' -quality 85 "$TMP/picture.jpg" 2> /dev/null; then
        printf '<img alt="%s" src="data:image/jpeg;base64,' "$name"
        base64 -w 0 "$TMP/picture.jpg"
    else
        printf '<img alt="%s" src="data:image/png;base64,' "$name"
        base64 -w 0 "$picture"
    fi
    printf '">'
}

# Files that hold the password: deleted, and said
LEAKED=()
remove_leaks() {
    local file
    while IFS= read -r file; do
        [ -n "$file" ] || continue
        rm -f "$file"
        LEAKED+=("${file#"$RUN_DIR"/}")
        printf 'DELETED, it held the password: %s\n' "$file" >&2
    done < <(find "$RUN_DIR" -type f ! -name '*.png' -print0 | xargs -0 -r env LC_ALL=C "${LEAK_GREP[@]}" -l -f "$PASSWORD_FILE" -- 2> /dev/null || true)
}
# report_text REPORT: the text of the report searched for the password. The
# pictures are left out (base64 holds any short string by chance). With a
# short password, so are the parts that the script writes alone: the head
# (its style: "top", "font", "border") and the tags ("pre", "src", "code");
# every value inside a tag is also in the text (names of scenarios and of
# pictures), and the escaped characters are read back as they were.
report_text() {
    if [ "$PASSWORD_SHORT" = 1 ]; then
        sed -E 's/data:image\/[a-z]+;base64,[A-Za-z0-9+\/=]*//g' "$1" | sed -e '1,/<\/style>/d' -e 's/<[^>]*>/ /g' \
            -e 's/&lt;/</g' -e 's/&gt;/>/g' -e 's/&quot;/"/g' -e 's/&rsquo;/\x27/g' -e 's/&amp;/\&/g'
    else
        sed -E 's/data:image\/[a-z]+;base64,[A-Za-z0-9+\/=]*//g' "$1"
    fi
}
# The search, as the report says it
leak_check_label() {
    if [ "$PASSWORD_SHORT" = 1 ]; then
        echo "comme mot entier (<code>grep -w -F</code>), car il a moins de 8 caractères : seul ou entre des espaces ou des signes, il est trouvé ; collé à d&rsquo;autres lettres, chiffres ou « _ », il ne l&rsquo;est pas"
    else
        echo "partout, même au milieu d&rsquo;un mot (<code>grep -F</code>)"
    fi
}

write_report() {
    local report=$1 duration point title scenarios verdict scenario dir shot item
    duration=$((SECONDS / 60))
    {
        cat << EOF
<!DOCTYPE html>
<html lang="fr">
<head>
<meta charset="utf-8">
<title>Recette d'Arcana dans la VM</title>
<style>
body { font-family: sans-serif; margin: 1.5em; max-width: 1200px; }
table { border-collapse: collapse; }
th, td { border: 1px solid #999; padding: 4px 8px; text-align: left; vertical-align: top; }
.ok { background: #d4f4d4; } .ko { background: #f8d0d0; } .judge { background: #fff3c4; } .none { background: #e4e4e4; }
.warn { background: #fff3c4; padding: 0.5em; border: 1px solid #c9a227; }
img { max-width: 100%; height: auto; border: 1px solid #999; margin: 0.3em 0; }
pre { background: #f4f4f4; padding: 0.5em; overflow-x: auto; white-space: pre-wrap; }
</style>
</head>
<body>
<h1>Recette d'Arcana dans la VM</h1>
<p class="warn"><strong>Avant de partager : vérifier qu'aucune capture ne montre de compte.</strong></p>
EOF
        printf '<p>Commit : <code>%s</code><br>VM : %s, instantané %s<br>Début : %s, durée : %s min<br>Rapport écrit par <code>scripts/acceptance/vm-acceptance.sh</code> (protocole %s)</p>\n' \
            "$(printf '%s' "${TESTED:-$REF (pas encore extrait dans la VM)}" | escape)" "$(printf '%s' "$VM" | escape)" \
            "$(printf '%s' "$SNAPSHOT" | escape)" "$START_TIME" "$duration" "$PROTOCOL"
        if [ -n "$STOP_REASON" ]; then
            printf '<p class="ko"><strong>Arrêté pendant « %s ».</strong> Détail technique : %s</p>\n' "$(printf '%s' "$STAGE_FR" | escape)" "$(printf '%s' "$STOP_REASON" | escape)"
        fi
        if [ -n "$STOP_REASON_FR" ]; then
            printf '<p class="ko"><strong>%s</strong></p>\n' "$(printf '%s' "$STOP_REASON_FR" | escape)"
        fi
        printf '<p>Mot de passe cherché dans les fichiers écrits et dans ce rapport : %s.</p>\n' "$(leak_check_label)"
        if [ "${#LEAKED[@]}" -gt 0 ]; then
            printf '<p class="ko"><strong>Fichiers supprimés, ils contenaient le mot de passe :</strong> %s</p>\n' "$(printf '%s ' "${LEAKED[@]}" | escape)"
        fi
        if [ -s "$RUN_DIR/install.txt" ]; then
            echo '<h2>Le paquet installé</h2><pre>'
            head -n 40 "$RUN_DIR/install.txt" | cut -c 1-300 | escape
            echo '</pre>'
        fi
        echo '<h2>Verdict par point</h2>'
        echo '<table><tr><th>Point</th><th>Verdict</th><th>Scénarios</th></tr>'
        for point in "${POINTS[@]}"; do
            title=${point%%|*}
            scenarios=${point#*|}
            # shellcheck disable=SC2086  # a list of names
            verdict=$(point_verdict $scenarios)
            printf '<tr><td>%s</td><td class="%s">%s</td><td>' "$(printf '%s' "$title" | escape)" "$(verdict_class "$verdict")" "$(verdict_label "$verdict")"
            for scenario in $scenarios; do
                printf '<a href="#%s">%s</a> (%s) ' "$scenario" "$scenario" "$(verdict_label "${VERDICT[$scenario]:-}")"
            done
            echo '</td></tr>'
        done
        echo '</table>'
        echo '<p>Fenêtres de mot de passe : « ouvertes » compte les appels de polkitd à l&rsquo;agent de Plasma (<code>BeginAuthentication</code>), « validées » et « refusées » les lignes de polkitd au niveau info (<code>successfully authenticated</code>, <code>FAILED to authenticate</code>).</p>'
        for scenario in "${WANTED[@]}"; do
            dir=$(scenario_dir "$scenario")
            printf '<h2 id="%s">%s : %s</h2>\n' "$scenario" "$scenario" "$(verdict_label "${VERDICT[$scenario]:-}")"
            if [ -z "$dir" ]; then
                printf '<p>%s</p>\n' "$(printf '%s' "${NOT_PLAYED_FR:-Non joué.}" | escape)"
                continue
            fi
            if [ -s "$dir/reasons.txt" ]; then
                echo '<p><strong>Pourquoi KO :</strong></p>'
                list "$dir/reasons.txt"
            fi
            if [ -s "$dir/judge.txt" ]; then
                echo '<p><strong>À juger sur les captures :</strong></p>'
                list "$dir/judge.txt"
            fi
            if [ -s "$dir/tool.txt" ]; then tools_table "$dir/tool.txt"; fi
            if [ -s "$dir/info.txt" ]; then
                echo '<p>Relevé dans la VM :</p>'
                list "$dir/info.txt"
            fi
            if [ -f "$dir/windows.txt" ]; then
                printf '<p>Fenêtres de mot de passe : %s ouverte(s)%s, %s validée(s), %s refusée(s) ; mot de passe tapé %s fois, Échap %s fois.</p>\n' \
                    "$(kv "$dir/windows.txt" windows)" "$(kv "$dir/windows.txt" expected | sed 's/^./ (attendu : &/; s/.$/&)/')" \
                    "$(kv "$dir/windows.txt" validated)" "$(kv "$dir/windows.txt" failed)" \
                    "$(kv "$dir/windows.txt" typed)" "$(kv "$dir/windows.txt" cancelled)"
            fi
            if [ -s "$dir/notes.txt" ]; then
                echo '<p>Notes de l&rsquo;outil :</p><pre>'
                escape < "$dir/notes.txt"
                echo '</pre>'
            fi
            for shot in "$dir"/*.png; do
                [ -f "$shot" ] || continue
                printf '<p>%s' "$(basename "$shot" .png)"
                printf '<br>'
                embed "$shot"
                echo '</p>'
            done
            echo '<p>Journal (15 lignes au plus) :</p><pre>'
            log_excerpt "$dir/scenario.log" | cut -c 1-400 | escape
            echo '</pre>'
            if [ -s "$dir/after.txt" ]; then
                echo '<details><summary>Le système après le scénario</summary><pre>'
                head -n 80 "$dir/after.txt" | cut -c 1-300 | escape
                echo '</pre></details>'
            fi
        done
        echo '<h2>Préparation</h2>'
        for item in status.txt theme-restore.txt theme-restore.txt.err; do
            if [ -s "$RUN_DIR/$item" ]; then
                printf '<p>%s</p><pre>' "$item"
                head -n 40 "$RUN_DIR/$item" | cut -c 1-300 | escape
                echo '</pre>'
            fi
        done
        if [ -n "$STOP_REASON" ] && [ -s "$RUN_DIR/install.log" ]; then
            echo '<p>Fin de install.log :</p><pre>'
            tail -n 30 "$RUN_DIR/install.log" | cut -c 1-300 | escape
            echo '</pre>'
        fi
        echo '<p>Déroulement :</p><pre>'
        tail -n 200 "$RUN_DIR/events.txt" | cut -c 1-300 | escape
        echo '</pre>'
        echo '<p>Les captures sont dans ce rapport ; les journaux complets sont dans l&rsquo;archive, à côté.</p>'
        echo '</body></html>'
    } > "$report"
}

finish_report() {
    local report=$RUN_DIR/rapport.html archive scenario
    # Pictures still pending in the VM are not waited for: what is there is reported
    remove_leaks
    write_report "$report"
    # The report without its pictures must not hold the password either
    if report_text "$report" | LC_ALL=C "${LEAK_GREP[@]}" -q -f "$PASSWORD_FILE"; then
        rm -f "$report"
        echo "DELETED: the report held the password; nothing was archived. The logs are in $RUN_DIR." >&2
        if [ "$PASSWORD_SHORT" = 1 ]; then
            echo "A short password that is a common word may be a word of the report itself: then choose another one." >&2
        fi
        return
    fi
    # Everything but the PNG files, which the report holds: the archive is
    # what the owner hands over, it stays small
    archive=$RUN_DIR.tar.gz
    if tar -czf "$archive" --exclude='*.png' -C "$(dirname "$RUN_DIR")" "$(basename "$RUN_DIR")" 2> /dev/null; then
        log "Archive (the report, the logs; the pictures are in the report): $archive"
    else
        log "The archive could not be written"
    fi
    echo
    echo "Verdict by point:"
    for point in "${POINTS[@]}"; do
        # shellcheck disable=SC2086  # a list of names
        printf '  %-24s %s\n' "$(verdict_label "$(point_verdict ${point#*|})")" "${point%%|*}"
    done
    for scenario in "${WANTED[@]}"; do
        printf '  scenario %-24s %s\n' "$scenario" "$(verdict_label "${VERDICT[$scenario]:-}")"
    done
    [ -z "$STOP_REASON" ] || echo "Stopped during \"$STAGE\": $STOP_REASON"
    echo "Report: $report"
}
on_exit() {
    local rc=$?
    trap - EXIT INT TERM
    set +e
    if [ "$rc" != 0 ] && [ -z "$STOP_REASON" ]; then
        STOP_REASON="unexpected error (code $rc) during \"$STAGE\""
    fi
    # The VM first: a second Ctrl-C while the report is written must not leave it running
    power_off
    if [ -n "$RUN_DIR" ] && [ -d "$RUN_DIR" ]; then
        finish_report
    fi
    rm -rf "$TMP"
    exit "$rc"
}
trap on_exit EXIT
trap 'STOP_REASON="interrupted (Ctrl-C)"; exit 130' INT
trap 'STOP_REASON="terminated by a signal"; exit 143' TERM


# --- 1. Checks on this computer -------------------------------------------------------

stage "Checks on this computer" "Vérifications sur cet ordinateur"
command -v "$VBOXMANAGE" > /dev/null || die "VBoxManage not found" "Install VirtualBox, or give its path in ARCANA_VM_VBOXMANAGE."
"$VBOXMANAGE" showvminfo "$VM" --machinereadable < /dev/null > "$TMP/vminfo" 2> "$TMP/vminfo.err" \
    || die "no VM named \"$VM\" ($(last_error "$TMP/vminfo"))" "VBoxManage list vms lists the names; give it with --vm."
state=$(sed -n 's/^VMState="\(.*\)"$/\1/p' "$TMP/vminfo")
case $state in
    poweroff | saved | aborted) log "VM \"$VM\": $state" ;;
    *) die "the VM \"$VM\" is \"$state\", not powered off" "Close it first (in VirtualBox: power off), then run this again. This script never touches a running VM." ;;
esac
"$VBOXMANAGE" snapshot "$VM" list --machinereadable < /dev/null > "$TMP/snapshots" 2> /dev/null || true
sed -n 's/^SnapshotName[-0-9]*="\(.*\)"$/\1/p' "$TMP/snapshots" > "$TMP/snapshot-names"
grep -q -x -F -- "$SNAPSHOT" "$TMP/snapshot-names" \
    || die "the VM \"$VM\" has no snapshot named \"$SNAPSHOT\"" "VBoxManage snapshot \"$VM\" list lists them; give the name with --snapshot."

# The password: given to VBoxManage as a file only, never as an argument,
# never printed, never read into a variable of this script
[ -f "$PASSWORD_FILE" ] || die "no password file: $PASSWORD_FILE" \
    "mkdir -p ~/.config/arcana-vm-acceptance" \
    "(umask 077; printf '%s\\n' 'the-password' > ~/.config/arcana-vm-acceptance/password)" \
    "or give another file with --password-file."
# Outside the repository, which is public: a file inside it could be committed one day
password_folder=$(cd "$(dirname "$PASSWORD_FILE")" && pwd -P)
case $password_folder/ in
    "$(cd "$ROOT" && pwd -P)"/*) die "the password file is inside the repository: $PASSWORD_FILE" "Move it out, for example to ~/.config/arcana-vm-acceptance/password." ;;
esac
mode=$(stat -L -c %a "$PASSWORD_FILE")
if (((8#$mode & 8#077) != 0)); then
    die "the password file can be read by others (mode $mode): $PASSWORD_FILE" "chmod 600 $PASSWORD_FILE"
fi
password_newlines=$(wc -l < "$PASSWORD_FILE")
password_bytes=$(wc -c < "$PASSWORD_FILE")
if [ "$password_newlines" -gt 1 ] || { [ "$password_newlines" = 1 ] && [ "$(tail -c 1 "$PASSWORD_FILE" | od -An -tx1 | tr -d ' ')" != 0a ]; }; then
    die "the password file has more than one line" "It must hold the password and nothing else (one line): the whole file is typed."
fi
password_length=$((password_bytes - password_newlines))
[ "$password_length" -ge 1 ] || die "the password file is empty"
if LC_ALL=C grep -q '[^ -~]' "$PASSWORD_FILE"; then
    die "the password holds a character that is not printable ASCII" "VBoxManage only types ASCII (keyboardputfile skips the other bytes and the carriage return)."
fi
# The search for the password in the files written and in the report. From
# 8 characters: everywhere, even inside a word (grep -F). Shorter: as a
# whole word only (grep -w -F: not preceded or followed by a letter, a digit
# or "_"): inside other words, 3 letters are in most logs by chance, and the
# file, or the report, would be deleted for nothing. A short password typed
# into a field shows as a word of its own; typed after other text, it is not
# found (the limit of this choice, said in the report).
if [ "$password_length" -lt 8 ]; then
    LEAK_GREP=(grep -w -F)
    PASSWORD_SHORT=1
    log "Note: the password is short ($password_length characters): the files written are searched for it as a whole word only (grep -w); a file that holds it as a word, by chance, is deleted."
else
    LEAK_GREP=(grep -F)
    PASSWORD_SHORT=0
fi
# keyboardputfile types the line feed as Enter; without one, Enter is pressed after
PASSWORD_ENTER=0
[ "$password_newlines" = 1 ] || PASSWORD_ENTER=1
PASSWORD_NEUTRAL=0
if ! LC_ALL=C grep -q -v -x '[bcdefghijklnoprstuvxyBCDEFGHIJKLNOPRSTUVXY]*' "$PASSWORD_FILE"; then
    PASSWORD_NEUTRAL=1
fi

# The commit to test
if [ -z "$COMMIT" ] && [ -z "$BRANCH" ]; then
    COMMIT=$(git -C "$ROOT" rev-parse HEAD 2> /dev/null) || die "this tree is not a git clone" "Give --commit SHA or --branch NAME."
    if [ -n "$(git -C "$ROOT" status --porcelain --untracked-files=no 2> /dev/null)" ]; then
        log "Note: this tree has changes that are not committed; the VM tests the commit $COMMIT, without them."
    fi
fi
REF=${COMMIT:-$BRANCH}
log "To test: ${COMMIT:+commit }${BRANCH:+branch }$REF; scenarios: ${WANTED[*]}"

mkdir -p "$OUT" || die "cannot create $OUT"
RUN_DIR=$OUT/$(date +%Y%m%d-%H%M%S)-$(printf '%s' "$REF" | tr -c 'A-Za-z0-9._-' '-' | cut -c 1-40)
mkdir -p "$RUN_DIR" || die "cannot create $RUN_DIR"
: > "$RUN_DIR/events.txt"
log "Report and logs: $RUN_DIR"

# --- 2. Restore and start -----------------------------------------------------------

stage "Restoring the snapshot \"$SNAPSHOT\" and starting the VM" "Remise à l'instantané $SNAPSHOT et démarrage de la VM"
"$VBOXMANAGE" snapshot "$VM" restore "$SNAPSHOT" < /dev/null > "$TMP/restore" 2>&1 \
    || die "VBoxManage snapshot restore failed: $(last_error "$TMP/restore")"
STARTED=1
"$VBOXMANAGE" startvm "$VM" --type gui < /dev/null > "$TMP/start" 2>&1 \
    || die "VBoxManage startvm failed: $(last_error "$TMP/start")"

# --- 3. Guest additions, session, agent -------------------------------------------------

stage "Waiting for the guest additions (guestcontrol)" "Attente des additions invité"
started=$SECONDS
until grun "$TMP/true" 20 /bin/true; do
    [ $((SECONDS - started)) -lt "$BOOT_TIMEOUT" ] || die "guestcontrol does not answer after $BOOT_TIMEOUT s: $(last_error "$TMP/true")" \
        "Are the guest additions installed and running in the snapshot? Is the password of $GUEST_USER the one of the file?"
    sleep 3
done
log "guestcontrol answers after $((SECONDS - started)) s; its first answer (/bin/true): code 0, $(raw_call "$TMP/true")"

stage "The uid and the home of $GUEST_USER in the VM" "Lecture du compte $GUEST_USER dans la VM"

# The uid and the home: "id -u" must print one line of digits, and that
# number must be the third field of the one line of "getent passwd USER".
# Up to 5 tries, 2 s apart; the output of every try of "id -u" goes to
# events.txt, escaped, whatever it is.
GUEST_UID=
GUEST_HOME=
PASSWD_LINE="^$GUEST_USER:[^:]*:([0-9]{1,10}):[0-9]{1,10}:[^:]*:(/[A-Za-z0-9._/-]{1,200}):[^:]*\$"
for attempt in 1 2 3 4 5; do
    [ "$attempt" = 1 ] || sleep 2
    id_code=0
    grun "$TMP/id" 20 /usr/bin/id -u || id_code=$?
    log "id -u, try $attempt: code $id_code, $(raw_call "$TMP/id")"
    passwd_code=0
    grun "$TMP/passwd" 20 /usr/bin/getent passwd "$GUEST_USER" || passwd_code=$?
    uid=
    entry=
    if [ "$id_code" = 0 ]; then uid=$(one_line "$TMP/id" '^[0-9]{1,10}$') || uid=; fi
    if [ "$passwd_code" = 0 ]; then entry=$(one_line "$TMP/passwd" "$PASSWD_LINE") || entry=; fi
    if [ "$id_code" != 0 ]; then
        log "  not accepted: id -u failed"
    elif [ -z "$uid" ]; then
        log "  not accepted: not one line of digits"
    elif [ -z "$entry" ]; then
        log "  not accepted: getent passwd $GUEST_USER: code $passwd_code, $(raw_call "$TMP/passwd")"
    else
        [[ $entry =~ $PASSWD_LINE ]]
        if [ "${BASH_REMATCH[1]}" = "$uid" ]; then
            GUEST_UID=$uid
            GUEST_HOME=${BASH_REMATCH[2]}
            break
        fi
        log "  not accepted: getent passwd $GUEST_USER gives the uid ${BASH_REMATCH[1]}"
    fi
done
[ -n "$GUEST_UID" ] || die "the uid of $GUEST_USER could not be read in the VM (5 tries): id -u printed $(escaped "$TMP/id"), getent passwd $(escaped "$TMP/passwd")" \
    "Accepted: \"id -u\" prints one line of digits, the uid of the line of \"getent passwd $GUEST_USER\"." \
    "The output of every try is in events.txt. Give the archive of this run to a session."
GUEST_TREE=${GUEST_TREE:-$GUEST_HOME/Arcana}
# What a program of the session needs to reach systemd --user and the session bus
GUEST_ENV=(--putenv "HOME=$GUEST_HOME" --putenv "XDG_RUNTIME_DIR=/run/user/$GUEST_UID"
    --putenv "DBUS_SESSION_BUS_ADDRESS=unix:path=/run/user/$GUEST_UID/bus")
log "uid $GUEST_UID (the same in getent passwd), home $GUEST_HOME, tree $GUEST_TREE"

grun "$TMP/sudo" 30 /usr/bin/sudo -n true || die "sudo -n true fails in the VM: $(last_error "$TMP/sudo")" \
    "In the VM, as root: visudo -f /etc/sudoers.d/zz-recette, write" \
    "  $GUEST_USER ALL=(ALL) NOPASSWD: ALL" \
    "then take a new snapshot (a VM for tests only). The name: sudo reads /etc/sudoers.d in" \
    "sorted lexical order and the last rule that matches wins; zz-recette comes after a file named after the user."

stage "Waiting for the Plasma session and its polkit agent" "Attente de la session Plasma et de sa fenêtre de mot de passe"
started=$SECONDS
until read_session; do
    [ $((SECONDS - started)) -lt "$BOOT_TIMEOUT" ] || die "no active graphical session of $GUEST_USER after $BOOT_TIMEOUT s (last answers: $SEEN_SESSION)" \
        "Is the automatic login of $GUEST_USER on, or was the snapshot taken with the session open?"
    sleep 3
done
log "session $SESSION_ID: Type=$SESSION_TYPE Active=yes"
started=$SECONDS
until grun "$TMP/agent" 20 /usr/bin/pgrep -u "$GUEST_UID" -f polkit-kde-authentication-agent-1; do
    [ $((SECONDS - started)) -lt "$BOOT_TIMEOUT" ] || die "the polkit agent of Plasma does not run after $BOOT_TIMEOUT s (pgrep -u $GUEST_UID)" \
        "Without it no password window can show (/usr/libexec/polkit-kde-authentication-agent-1)."
    sleep 3
done
log "polkit agent of Plasma: running"
GUEST_SESSION=$SESSION_ID

stage "Keeping the screen of the VM on and unlocked" "Écran de la VM gardé allumé et déverrouillé"
# At every run: the snapshot is restored each time, and stays as it is. The
# tree of the VM is still at the commit of the snapshot here, which may not
# have the helper: system programs only. Read in the sources of Plasma 6.5.5:
# kscreenlocker (settings/kscreenlockersettings.kcfg: kscreenlockerrc,
# [Daemon] Autolock, default true, Timeout 5 minutes; the method configure
# of org.kde.screensaver, object /ScreenSaver of org.freedesktop.ScreenSaver,
# calls KSldApp::configure(), which reads the file again and drops the idle
# timeout when Autolock is false); PowerDevil (PowerDevilProfileSettings.kcfg:
# powerdevilrc, [AC][Display] DimDisplayWhenIdle and TurnOffDisplayWhenIdle,
# default true: on AC, dimmed after 300 s, off after 600 s; the profile of a
# computer without a battery is AC, Core::loadProfile(); the method
# refreshStatus of org.kde.Solid.PowerManagement reads the file again and
# loads the profile again, as its settings module does after a save).
if ! read_locked_hint; then
    die_screen "the lock state of the screen of the VM (LockedHint of session $GUEST_SESSION) could not be read: $(raw_call "$TMP/locked")"
fi
if [ "$LOCKED" = yes ]; then
    STOP_REASON_FR="L'écran de la VM est déjà verrouillé juste après la remise à l'instantané (LockedHint=yes) : l'instantané a été pris écran verrouillé. Démarrer la VM, déverrouiller l'écran, refaire l'instantané, puis relancer."
    die "the screen of the VM is already locked right after the restore (LockedHint=yes, session $GUEST_SESSION): the snapshot was taken with the screen locked" \
        "Start the VM, unlock the screen, take the snapshot \"$SNAPSHOT\" again, then run this again."
fi
screen_setting kscreenlockerrc Autolock Daemon
screen_setting powerdevilrc DimDisplayWhenIdle AC Display
screen_setting powerdevilrc TurnOffDisplayWhenIdle AC Display
screen_call "$TMP/configure" org.freedesktop.ScreenSaver /ScreenSaver org.kde.screensaver configure
screen_call "$TMP/refresh" org.kde.Solid.PowerManagement /org/kde/Solid/PowerManagement org.kde.Solid.PowerManagement refreshStatus
log "screen kept on: lock off, dimming off, screen off off (kscreenlockerrc [Daemon] Autolock, powerdevilrc [AC][Display] DimDisplayWhenIdle and TurnOffDisplayWhenIdle: false, read back; configure and refreshStatus called); LockedHint: $LOCKED"

stage "Keyboard of the session" "Clavier de la session"
# LAYOUTS: "fr" or "fr,us", one line; the first layout is the one typed with
LAYOUTS='[A-Za-z0-9_-]{1,32}(,[A-Za-z0-9_-]{0,32}){0,8}'
layout=
if grun "$TMP/kxkbrc" 20 /usr/bin/kreadconfig6 --file kxkbrc --group Layout --key LayoutList; then
    if layout=$(one_line "$TMP/kxkbrc" "^$LAYOUTS\$"); then
        layout=${layout%%,*}
    else
        layout=
        # An empty key prints an empty line: nothing to say then
        if grep -q . "$TMP/kxkbrc"; then log "kreadconfig6 LayoutList: not one line of layouts: $(raw_call "$TMP/kxkbrc")"; fi
    fi
fi
if [ -z "$layout" ] && grun "$TMP/localectl" 20 /usr/bin/localectl status; then
    # A report of several lines: the one line "X11 Layout: ..." of it
    grep -E '^ *X11 Layout:' "$TMP/localectl" > "$TMP/x11-layout" || true
    if layout=$(one_line "$TMP/x11-layout" "^ *X11 Layout: *$LAYOUTS\$"); then
        layout=$(sed -E 's/^ *X11 Layout: *//; s/,.*//' <<< "$layout")
    else
        layout=
        log "localectl status: not one line \"X11 Layout\": $(escaped "$TMP/x11-layout")"
    fi
fi
layout=${layout:-unknown}
log "first keyboard layout: $layout"
# For the real keys (type_letters): where the letters are
case $layout in
    fr) KEYBOARD=fr; french_letters ;;
    us) KEYBOARD=us ;;
    *) KEYBOARD=other ;;
esac
if [ "$layout" != us ] && [ "$PASSWORD_NEUTRAL" = 0 ]; then
    die "the keyboard of the VM is \"$layout\", not \"us\", and the password holds a character that moves on it" \
        "VBoxManage types with the keys of a US keyboard: on AZERTY, a and q, z and w are swapped, m gives \",\", the digits need Shift, the punctuation moves." \
        "Give the user of the VM a password made of these letters only: b c d e f g h i j k l n o p r s t u v x y," \
        "write it in the password file, take a new snapshot, and run this again."
fi

# --- 4. The network, the commit, the build, the starting state ----------------------------

stage "Waiting for the network of the VM" "Attente du réseau de la VM"
# Restoring a snapshot taken with the VM on makes its link go down and come
# back: in the VM of Emporium, the DNS answered through IPv6
# after about 7 s, the IPv4 address and its default route came after about
# 17 s, and git fetch, sent before, failed. github.com is reached over IPv4
# only. So, until ARCANA_VM_NETWORK_TIMEOUT: one "git ls-remote" of origin
# every ARCANA_VM_NETWORK_POLL seconds; its code 0 proves that the clone
# reaches origin. Only that code is used: what it prints (git in the VM,
# from origin) goes escaped to events.txt, its first 160 bytes, one line for
# a failed try at most every 15 s. The tree is still at the commit of the
# snapshot, which may not have the helper: system programs only. git in
# English (LC_ALL=C, so that its error fits the first bytes kept), and never
# a prompt for a password (GIT_TERMINAL_PROMPT=0, git(1)).
if [ -n "$BRANCH" ]; then probe=(--heads origin "$BRANCH"); else probe=(origin HEAD); fi
started=$SECONDS
tries=0
said=
while :; do
    tries=$((tries + 1))
    net_code=0
    grun "$TMP/network" 20 /usr/bin/env LC_ALL=C GIT_TERMINAL_PROMPT=0 /usr/bin/git -C "$GUEST_TREE" ls-remote "${probe[@]}" || net_code=$?
    [ "$net_code" != 0 ] || break
    if [ -z "$said" ] || [ $((SECONDS - said)) -ge 15 ]; then
        log "network: origin not reachable yet after $((SECONDS - started)) s (try $tries): code $net_code, $(raw_call "$TMP/network")"
        said=$SECONDS
    fi
    if [ $((SECONDS - started)) -ge "$NETWORK_TIMEOUT" ]; then
        # What the VM has: IPv4 addresses, routes, DNS servers (ip is in /usr/sbin)
        grun "$TMP/ip-addr" 20 /usr/sbin/ip -4 -br addr || true
        grun "$TMP/ip-route" 20 /usr/sbin/ip -4 route || true
        grun "$TMP/resolv" 20 /bin/cat /etc/resolv.conf || true
        die "origin (GitHub) is not reachable from the VM after $((SECONDS - started)) s ($tries tries of git ls-remote; the last one: code $net_code, $(raw_call "$TMP/network")); in the VM: ip -4 -br addr: $(raw_call "$TMP/ip-addr"); ip -4 route: $(raw_call "$TMP/ip-route"); /etc/resolv.conf: $(raw_call "$TMP/resolv")" \
            "The VM needs the network to fetch $REF: an IPv4 address and a default route (github.com is reached over IPv4 only)." \
            "Check the network adapter of the VM in VirtualBox (attached to NAT, cable connected), then, in the VM, ip -4 addr and the network service." \
            "If the network only comes up late, wait longer: ARCANA_VM_NETWORK_TIMEOUT=600 bash scripts/acceptance/vm-acceptance.sh ..."
    fi
    sleep "$NETWORK_POLL"
done
log "network: GitHub reachable after $((SECONDS - started)) s (try $tries); git ls-remote: $(raw_call "$TMP/network")"

stage "Checking out $REF in the VM" "Récupération de $REF dans la VM"
grun "$TMP/status" 60 /usr/bin/git -C "$GUEST_TREE" status --porcelain --untracked-files=no || die "git status failed in $GUEST_TREE: $(last_error "$TMP/status")"
[ ! -s "$TMP/status" ] || die "the clone in the VM has changes that are not committed: $(tr '\n' ' ' < "$TMP/status" | cut -c 1-200)" \
    "This script does not throw them away: commit them, or take the snapshot again from a clean clone."
if [ -n "$BRANCH" ]; then
    fetch_origin "$TMP/fetch" "$BRANCH" || die "git fetch origin $BRANCH failed in the VM (3 tries): $(last_error "$TMP/fetch")"
    grun "$TMP/checkout" 120 /usr/bin/git -C "$GUEST_TREE" checkout --quiet --detach FETCH_HEAD || die "git checkout failed in the VM: $(last_error "$TMP/checkout")"
else
    fetch_origin "$TMP/fetch" || die "git fetch origin failed in the VM (3 tries): $(last_error "$TMP/fetch")"
    if ! grun "$TMP/checkout" 120 /usr/bin/git -C "$GUEST_TREE" checkout --quiet --detach "$COMMIT"; then
        fetch_origin "$TMP/fetch" "$COMMIT" || die "the commit $COMMIT is not on origin (git fetch failed in the VM, 3 tries): $(last_error "$TMP/fetch")" "Push it first."
        grun "$TMP/checkout" 120 /usr/bin/git -C "$GUEST_TREE" checkout --quiet --detach FETCH_HEAD || die "git checkout of $COMMIT failed in the VM: $(last_error "$TMP/checkout")"
    fi
fi
grun "$TMP/head" 30 /usr/bin/git -C "$GUEST_TREE" log -1 --format='%H %s' || die "git log failed in the VM"
TESTED=$(one_line "$TMP/head" '^[0-9a-f]{40}( .*)?$') || die "could not read the commit checked out in the VM: git log printed $(escaped "$TMP/head")"
TESTED=${TESTED:0:300}
TESTED_SHA=${TESTED%% *}
if [ -n "$COMMIT" ] && [[ $TESTED_SHA != "$COMMIT"* ]]; then
    die "the VM checked out $TESTED_SHA, not $COMMIT"
fi
log "checked out: $TESTED"
guest "$TMP/version" 30 version || die "the commit $TESTED_SHA has no scripts/acceptance/vm-acceptance-guest.sh, or it failed: $(last_error "$TMP/version")" \
    "This script only tests commits that have it."
helper_version=$(one_line "$TMP/version" '^arcana-vm-acceptance-guest [0-9]{1,4}$') \
    || die "the helper of the commit answers $(escaped "$TMP/version") to \"version\", not one line \"arcana-vm-acceptance-guest N\""
[ "$helper_version" = "arcana-vm-acceptance-guest $PROTOCOL" ] || die "the helper of the commit speaks \"$helper_version\", this script speaks protocol $PROTOCOL" \
    "Run the scripts/acceptance/vm-acceptance.sh of the same commit (git checkout $TESTED_SHA here)."
guest "$RUN_DIR/status.txt" 60 status || log "the status of the VM could not be read: $(last_error "$RUN_DIR/status.txt")"

stage "Building and installing the RPM of $TESTED_SHA in the VM" "Construction et installation du RPM"
build_started=$SECONDS
if ! guest "$RUN_DIR/install.txt" 3600 install; then
    guest "$RUN_DIR/install.log" 60 show install.log || true
    die "the RPM could not be built or installed: $(last_error "$RUN_DIR/install.txt")" "The whole log is install.log, next to the report."
fi
guest "$RUN_DIR/install.log" 60 show install.log || true
sed 's/^/  /' "$RUN_DIR/install.txt"
log "RPM built, installed and verified ($((SECONDS - build_started)) s)"

# --- 5. The scenarios --------------------------------------------------------------------

number=0
for SCENARIO in "${WANTED[@]}"; do
    number=$((number + 1))
    play_scenario "$number"
    if [ "$SCENARIO" = start-dark ]; then
        # The session in a light scheme again for the next pictures. What the helper says
        # (and the error of plasma-apply-colorscheme) goes to theme-restore.txt, archived,
        # and to events.txt, line by line
        theme_code=0
        guest "$RUN_DIR/theme-restore.txt" 120 theme restore || theme_code=$?
        if [ "$theme_code" != 0 ]; then
            log "the colour scheme of the start could not be applied again (code $theme_code); what the VM said:"
        fi
        log_lines "colour scheme after start-dark: " "$RUN_DIR/theme-restore.txt" "$RUN_DIR/theme-restore.txt.err"
    fi
done
if [ "${#PLAYED[@]}" -gt 0 ]; then
    stage "Crashes written in the journal after the checks of their scenario" "Plantages écrits après la fin de leur scénario"
    if guest "$RUN_DIR/crashes-end.txt" 180 crashes; then
        attribute_crashes "$RUN_DIR/crashes-end.txt" ""
    else
        log "the crashes of the end could not be read: $(last_error "$RUN_DIR/crashes-end.txt")"
    fi
fi
STAGE="end"
log ""
log "==> All scenarios were run"

